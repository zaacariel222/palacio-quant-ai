"""Laboratório de competição entre arquiteturas, versão corrigida (Fase 24-M).

Parte do `architecture_lab.py` publicado pelo Grok (branch grok/phase12-advanced-research, sem merge) e corrige as
limitações apontadas pelo gestor:

| Limitação do original                       | Correção aqui                                                          |
|---------------------------------------------|------------------------------------------------------------------------|
| trunca séries de tamanhos diferentes        | `alinhar` junta por (timestamp, ativo) e RELATA o que descartou         |
| sem alinhamento temporal explícito          | defasagem de posição por timestamp (não por índice); lacunas = posição 0|
| soma simples dos retornos                   | patrimônio composto: E[t] = E[t-1] · (1 + r[t])                        |
| Sharpe anualizado com √365 fixo             | períodos/ano medidos pela frequência observada das datas                |
| equivalência só pelo retorno final          | `equivalencia`: mesmas decisões E mesmas curvas                         |
| drawdown sobre soma acumulada               | drawdown sobre o patrimônio (E / pico − 1)                              |
| custo só na mudança líquida                 | custo proporcional ao giro |Δposição| (entrada, saída, inversão)        |
| sem causalidade                             | `verificar_causalidade` (truncamento) + defasagem obrigatória           |
| sem intervalo de confiança                  | bootstrap em blocos sobre os retornos por período                       |

Mantém do original: status EVALUATED/INCONCLUSIVO, "não inventar vencedor", classificação dos agentes.
"""
from __future__ import annotations

import math
import statistics as st
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

from palacio.mega_brain import pesquisa as P

ANO_MS = 365.25 * 86_400_000
MIN_OBS = 30


class DadosInvalidos(ValueError):
    pass


# ---------------------------------------------------------------- dados

def validar(linhas: Iterable[tuple[int, str, float]], nome: str = "serie") -> dict[tuple[int, str], float]:
    """Linhas (timestamp_ms, ativo, valor) -> dicionário. Duplicado ou não finito é erro, nunca é 'resolvido'."""
    out: dict[tuple[int, str], float] = {}
    for ts, ativo, v in linhas:
        if (ts, ativo) in out:
            raise DadosInvalidos(f"{nome}: chave duplicada ({ts}, {ativo})")
        if v is None or not math.isfinite(v):
            raise DadosInvalidos(f"{nome}: valor ausente ou não finito em ({ts}, {ativo})")
        out[(ts, ativo)] = float(v)
    return out


def alinhar(**series: dict[tuple[int, str], float]) -> tuple[list[tuple[int, str]], dict]:
    """Interseção por (timestamp, ativo). O relatório mostra quanto de cada série ficou de fora."""
    if not series:
        raise DadosInvalidos("nenhuma série")
    chaves = set.intersection(*(set(s) for s in series.values()))
    uniao = set.union(*(set(s) for s in series.values()))
    grade = sorted(chaves, key=lambda k: (k[1], k[0]))
    rel = {"chaves_comuns": len(grade), "chaves_na_uniao": len(uniao),
           "cobertura": round(len(grade) / len(uniao), 4) if uniao else 0.0,
           "descartadas_por_serie": {n: len(s) - len(chaves) for n, s in series.items()}}
    return grade, rel


def passo_ms(timestamps: Sequence[int]) -> int | None:
    ts = sorted(set(timestamps))
    if len(ts) < 3:
        return None
    return int(st.median(b - a for a, b in zip(ts, ts[1:])))


def periodos_por_ano(timestamps: Sequence[int]) -> float | None:
    p = passo_ms(timestamps)
    return ANO_MS / p if p else None


# ---------------------------------------------------------------- métricas

@dataclass
class Resultado:
    nome: str
    status: str                     # EVALUATED | INCONCLUSIVO
    observacoes: int = 0
    retorno_total: float | None = None      # composto, fração
    queda_maxima: float | None = None       # sobre patrimônio, fração negativa
    sharpe: float | None = None             # anualizado pela frequência observada
    periodos_ano: float | None = None
    operacoes: int | None = None            # nº de períodos com mudança de posição
    custos_fracao: float | None = None      # soma das frações de patrimônio pagas em custo
    media_periodo: float | None = None
    ic_media_periodo: tuple[float, float] | None = None
    ic_inclui_zero: bool | None = None
    notas: list[str] = field(default_factory=list)
    curva: list[float] = field(default_factory=list, repr=False)
    datas: list[int] = field(default_factory=list, repr=False)


def _metricas(nome: str, datas: list[int], retornos: list[float], custos: list[float], mudancas: list[int],
              notas: list[str], min_obs: int) -> Resultado:
    n = len(retornos)
    if n < min_obs:
        return Resultado(nome, "INCONCLUSIVO", n, notas=[*notas, f"dados insuficientes ({n} < {min_obs} períodos)"])
    if any(r <= -1 for r in retornos):
        raise DadosInvalidos(f"{nome}: retorno por período <= -100% (patrimônio negativo)")
    eq, pico, dd = [1.0], 1.0, 0.0
    for r in retornos:
        eq.append(eq[-1] * (1 + r))
        pico = max(pico, eq[-1])
        dd = min(dd, eq[-1] / pico - 1)
    ppa = periodos_por_ano(datas)
    sd = st.stdev(retornos) if n > 1 else 0.0
    sharpe = (st.mean(retornos) / sd * math.sqrt(ppa)) if sd > 0 and ppa else None
    ic = P.media_ic_blocos(retornos, reps=2000)
    lo, hi = ic["ic"]
    return Resultado(nome, "EVALUATED", n, retorno_total=eq[-1] - 1, queda_maxima=dd, sharpe=sharpe, periodos_ano=ppa,
                     operacoes=sum(mudancas), custos_fracao=sum(custos), media_periodo=st.mean(retornos),
                     ic_media_periodo=(lo, hi), ic_inclui_zero=lo <= 0 <= hi, notas=notas, curva=eq, datas=datas)


def avaliar_sinais(nome: str, posicoes: dict[tuple[int, str], float], retornos: dict[tuple[int, str], float],
                   custo_lado: float = 0.0015, min_obs: int = MIN_OBS) -> Resultado:
    """posicoes[(t, ativo)] = posição desejada decidida com informação até o FECHAMENTO de t (−1..1);
    retornos[(t, ativo)] = retorno do período que TERMINA em t. A posição de t só rende o período seguinte.

    Peso por ativo = posição / nº de ativos (nunca alavancado). Custo = custo_lado · Σ|Δpeso|.
    """
    grade, rel = alinhar(posicoes=posicoes, retornos=retornos)
    notas = [f"cobertura {rel['cobertura']:.1%} ({rel['chaves_comuns']} de {rel['chaves_na_uniao']} chaves)"]
    if not grade:
        return Resultado(nome, "INCONCLUSIVO", notas=[*notas, "sem interseção temporal"])
    ativos = sorted({a for _, a in grade})
    ts_all = sorted({t for t, _ in grade})
    passo = passo_ms(ts_all)
    if passo is None:
        return Resultado(nome, "INCONCLUSIVO", len(ts_all), notas=[*notas, "menos de 3 datas"])
    if any(abs(p) > 1 + 1e-9 for p in posicoes.values()):
        raise DadosInvalidos(f"{nome}: posição fora de [-1, 1] (alavancagem não permitida)")
    n_at = len(ativos)
    ant_w = {a: 0.0 for a in ativos}
    rets, custos, mudancas, datas = [], [], [], []
    lacunas = 0
    for t in ts_all[1:]:
        bruto, giro = 0.0, 0.0
        for a in ativos:
            if (t, a) not in retornos:
                continue
            ant = t - passo
            w = posicoes.get((ant, a))
            if w is None:           # lacuna: sem informação confiável, fica fora do mercado
                w, lacunas = 0.0, lacunas + 1
            w /= n_at
            bruto += w * retornos[(t, a)]
            giro += abs(w - ant_w[a])
            ant_w[a] = w
        custo = giro * custo_lado
        rets.append(bruto - custo)
        custos.append(custo)
        mudancas.append(1 if giro > 1e-12 else 0)
        datas.append(t)
    if lacunas:
        notas.append(f"{lacunas} posição(ões) em lacuna tratadas como fora do mercado")
    return _metricas(nome, datas, rets, custos, mudancas, notas, min_obs)


def avaliar_curva(nome: str, datas: Sequence[int], patrimonio: Sequence[float], min_obs: int = MIN_OBS) -> Resultado:
    """Arquitetura que já traz seu patrimônio (custos embutidos pela corretora simulada)."""
    if len(datas) != len(patrimonio):
        raise DadosInvalidos(f"{nome}: datas e patrimônio com tamanhos diferentes")
    if len(set(datas)) != len(datas) or list(datas) != sorted(datas):
        raise DadosInvalidos(f"{nome}: datas duplicadas ou fora de ordem")
    if any((not math.isfinite(v)) or v <= 0 for v in patrimonio):
        raise DadosInvalidos(f"{nome}: patrimônio não finito ou <= 0")
    rets = [b / a - 1 for a, b in zip(patrimonio, patrimonio[1:])]
    mud = [1 if abs(r) > 0 else 0 for r in rets]
    r = _metricas(nome, list(datas[1:]), rets, [0.0] * len(rets), mud, ["custos já embutidos no patrimônio simulado"],
                  min_obs)
    r.operacoes = None      # a curva não diz quantas operações houve
    return r


# ---------------------------------------------------------------- comparação

def comparar_decisoes(a: dict[tuple[int, str], float], b: dict[tuple[int, str], float]) -> dict:
    grade, rel = alinhar(a=a, b=b)
    if not grade:
        return {"comparaveis": 0, "concordancia": None, "kappa": None, "divergencias": [], **rel}
    iguais = [k for k in grade if abs(a[k] - b[k]) < 1e-9]
    pa = sum(a[k] != 0 for k in grade) / len(grade)
    pb = sum(b[k] != 0 for k in grade) / len(grade)
    po = len(iguais) / len(grade)
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    div = [k for k in grade if abs(a[k] - b[k]) >= 1e-9]
    return {"comparaveis": len(grade), "concordancia": po, "kappa": kappa, "n_divergencias": len(div),
            "primeiras_divergencias": div[:5], **rel}


def comparar_curvas(a: Resultado, b: Resultado) -> dict:
    da, db = dict(zip(a.datas, a.curva[1:])), dict(zip(b.datas, b.curva[1:]))
    comuns = sorted(set(da) & set(db))
    if len(comuns) < 3:
        return {"comparaveis": len(comuns), "diferenca_relativa_max": None, "correlacao_retornos": None}
    dif = max(abs(da[t] / db[t] - 1) for t in comuns)
    ra = [da[y] / da[x] - 1 for x, y in zip(comuns, comuns[1:])]
    rb = [db[y] / db[x] - 1 for x, y in zip(comuns, comuns[1:])]
    ma, mb = st.mean(ra), st.mean(rb)
    den = math.sqrt(sum((i - ma) ** 2 for i in ra) * sum((j - mb) ** 2 for j in rb))
    corr = sum((i - ma) * (j - mb) for i, j in zip(ra, rb)) / den if den else None
    return {"comparaveis": len(comuns), "diferenca_relativa_max": dif, "correlacao_retornos": corr}


def equivalencia(dec: dict, curvas: dict, tol_curva: float = 1e-6) -> bool:
    """Equivalentes só se TODAS as decisões coincidem E as curvas coincidem (retorno final igual não basta)."""
    return (dec.get("comparaveis", 0) > 0 and dec.get("n_divergencias", 1) == 0
            and curvas.get("diferenca_relativa_max") is not None and curvas["diferenca_relativa_max"] <= tol_curva)


def verificar_causalidade(gerador: Callable[[list[float]], list[float]], precos: list[float],
                          pontos: Iterable[int]) -> dict:
    """Teste de truncamento: o sinal em k calculado só com precos[:k+1] tem de ser igual ao sinal em k calculado com
    a série inteira. Se diferir, o gerador usa informação futura."""
    cheio = gerador(precos)
    violacoes = []
    for k in pontos:
        if k < 0 or k >= len(precos):
            continue
        parcial = gerador(precos[:k + 1])
        if not parcial or abs(parcial[-1] - cheio[k]) > 1e-9:
            violacoes.append(k)
    return {"causal": not violacoes, "violacoes": violacoes[:10]}


def sma_posicao(janela: int = 100) -> Callable[[list[float]], list[float]]:
    """Referência E: comprado (1) quando o fechamento está acima da média simples de `janela`; senão fora (0)."""
    def g(precos: list[float]) -> list[float]:
        out = []
        for i in range(len(precos)):
            if i + 1 < janela:
                out.append(0.0)
            else:
                m = sum(precos[i + 1 - janela:i + 1]) / janela
                out.append(1.0 if precos[i] > m else 0.0)
        return out
    return g


def competicao(resultados: list[Resultado], fora_da_amostra: bool = False) -> dict:
    """Não inventa vencedor. Caixa (retorno 0) é a referência: perder para o caixa reprova."""
    avaliados = [r for r in resultados if r.status == "EVALUATED"]
    inconclusivos = [r.nome for r in resultados if r.status != "EVALUATED"]
    if not avaliados:
        return {"status": "INCONCLUSIVO", "vencedor": None, "inconclusivos": inconclusivos,
                "motivo": "nenhuma arquitetura com dados suficientes"}
    batem_caixa = [r for r in avaliados if r.retorno_total and r.retorno_total > 0]
    if not batem_caixa:
        return {"status": "TODAS REPROVADAS", "vencedor": None, "inconclusivos": inconclusivos,
                "motivo": "nenhuma arquitetura superou o caixa (retorno líquido composto > 0)",
                "ranking": [r.nome for r in sorted(avaliados, key=lambda r: -(r.retorno_total or 0))]}
    com_prova = [r for r in batem_caixa if r.ic_media_periodo and r.ic_media_periodo[0] > 0]
    if not com_prova or not fora_da_amostra:
        return {"status": "REQUER VALIDAÇÃO FORA DA AMOSTRA", "vencedor": None, "inconclusivos": inconclusivos,
                "candidatas": [r.nome for r in batem_caixa], "com_ic_acima_de_zero": [r.nome for r in com_prova]}
    return {"status": "CANDIDATA VALIDADA", "vencedor": max(com_prova, key=lambda r: r.retorno_total).nome,
            "inconclusivos": inconclusivos}
