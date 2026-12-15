"""Fase 12.2 — módulo EXPERIMENTAL e independente de proteção patrimonial (nada aqui toca o motor oficial).

Pergunta: as 9 combinações candidatas (drawdown histórico 54,6%–76,5%) perdem menos com mecanismos de proteção,
e quanto isso custa em retorno, taxas e oportunidades perdidas?

Parâmetros PRÉ-DECLARADOS neste arquivo antes de rodar (valores de manual, nenhum ajustado nos dados; não há busca
de parâmetros, então não há dado de validação usado para ajuste). Qualquer mudança muda VERSAO e invalida a
comparação anterior em vez de sobrescrevê-la.

Mecanismos (todos causais: a exposição decidida no fechamento t usa só fechamentos ≤ t e o resultado da própria
carteira até t; nunca alavanca, exposição ∈ [0, 1]):
  vol_alvo       dimensionamento dinâmico/volatility targeting: × min(1, 2% / vol diária de 20 dias)
                 (mesmo alvo pré-declarado da família A da Fase 12)
  adverso        redução em períodos adversos: metade da exposição se a carteira perdeu > 10% nos últimos 30 dias
  perda_maxima   controle de perdas acumuladas + recuperação: drawdown da carteira > 25% → caixa por 20 dias;
                 depois volta com metade da exposição até a carteira recuperar 10% a partir do fundo; se,
                 nessa volta, perder mais 12,5% desde a reentrada, nova pausa de 20 dias
  regime         proteção contra mudança de regime: só exposto acima da média de 200 dias
  caixa_minimo   permanência em caixa: depois de sair, espera 5 dias antes de voltar (menos trocas em serra)
  conjunto       vol_alvo + adverso + perda_maxima + regime
Carteira (concentração e correlação): as 9 candidatas com peso igual; variante com teto de 40% por ativo e
corte de 25% da exposição total quando a correlação média de 60 dias entre os ativos passa de 0,8.

Custos: oficial 0,15%/lado (taxa 0,10% + derrapagem 0,05%) e adverso 0,30%/lado.
"Últimos 30%" é o fim do mesmo histórico, já visto na Fase 11: NÃO é validação inédita; serve para ver se a
proteção só funcionou no começo da série. A validação de verdade é o campeonato prospectivo.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from estatistica import bootstrap_pareado  # noqa: E402
from estrategias import _media, sma  # noqa: E402
from familias import _vol  # noqa: E402
from motor import CUSTO_ADVERSO, CUSTO_OFICIAL, DIAS_ANO, retornos_liquidos  # noqa: E402

VERSAO = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]

PARAMETROS = {"vol_alvo_diaria": 0.02, "vol_janela": 20, "adverso_janela": 30, "adverso_perda": 0.10,
              "adverso_fator": 0.5, "dd_limite": 0.25, "dd_pausa": 20, "dd_recuperacao": 0.10, "dd_fator": 0.5, "dd_limite_na_volta": 0.125,
              "regime_media": 200, "caixa_dias": 5, "teto_ativo": 0.40, "corr_janela": 60, "corr_limite": 0.8,
              "corr_corte": 0.25}

CANDIDATAS = [("BTCUSDT", "sma_12_36"), ("BTCUSDT", "sma_10_40"), ("ETHUSDT", "sma_10_40"),
              ("ETHUSDT", "sma_12_36"), ("ETHUSDT", "sma_10_30"), ("ETHUSDT", "sma_8_24"),
              ("SOLUSDT", "sma_12_36"), ("SOLUSDT", "sma_10_40"), ("SOLUSDT", "sma_10_30")]
REGRAS = {"sma_12_36": sma(12, 36), "sma_10_40": sma(10, 40), "sma_10_30": sma(10, 30), "sma_8_24": sma(8, 24)}
MECANISMOS = ("original", "vol_alvo", "adverso", "perda_maxima", "regime", "caixa_minimo", "conjunto")


def _estaticos(f: np.ndarray, base: np.ndarray, ativos: set[str]) -> np.ndarray:
    """Partes que dependem só do preço (calculáveis de uma vez, ainda causais)."""
    pos = base.astype(float).copy()
    P = PARAMETROS
    if "vol_alvo" in ativos:
        v = _vol(f, P["vol_janela"])
        tam = np.where(np.isnan(v) | (v <= 0), 0.0, np.minimum(1.0, P["vol_alvo_diaria"] / np.where(v > 0, v, 1)))
        pos = pos * np.round(tam, 2)
    if "regime" in ativos:
        m = _media(f, P["regime_media"])
        pos = np.where(np.isnan(m), 0.0, pos * (f > m))
    if "caixa_minimo" in ativos:
        out, espera = pos.copy(), 0
        for t in range(1, len(pos)):
            if base[t - 1] > 0 and base[t] == 0:
                espera = P["caixa_dias"]
            if espera > 0:
                out[t] = 0.0
                espera -= 1
        pos = out
    return pos


def posicoes(f: np.ndarray, base: np.ndarray, mecanismo: str, custo: float = CUSTO_OFICIAL) -> np.ndarray:
    """Exposição final p[t] (decidida no fechamento t). Os mecanismos de carteira percorrem o caminho dia a dia."""
    ativos = {"vol_alvo", "adverso", "perda_maxima", "regime"} if mecanismo == "conjunto" else {mecanismo}
    p0 = _estaticos(np.asarray(f, float), np.asarray(base, float), ativos)
    if not ativos & {"adverso", "perda_maxima"}:
        return p0
    P = PARAMETROS
    r = np.concatenate([[0.0], f[1:] / f[:-1] - 1.0])
    pos = np.zeros(len(f))
    curva = [1.0]                                   # patrimônio no fechamento t (antes de decidir p[t])
    pico, fundo, pausa, recuperando, reentrada = 1.0, 1.0, 0, False, 1.0
    for t in range(len(f)):
        if t > 0:
            g = pos[t - 1] * r[t] - abs(pos[t - 1] - (pos[t - 2] if t > 1 else 0.0)) * custo
            curva.append(curva[-1] * (1 + g))
        eq = curva[-1]
        alvo = p0[t]
        if "adverso" in ativos and t >= P["adverso_janela"]:
            if eq / curva[t - P["adverso_janela"]] - 1 < -P["adverso_perda"]:
                alvo *= P["adverso_fator"]
        if "perda_maxima" in ativos:
            pico = max(pico, eq)
            if pausa > 0:
                pausa -= 1
                alvo = 0.0
                fundo = min(fundo, eq)
                if pausa == 0:
                    recuperando, reentrada = True, eq
            elif not recuperando and eq / pico - 1 < -P["dd_limite"]:
                pausa, fundo = P["dd_pausa"], eq
                alvo = 0.0
            elif recuperando and eq / reentrada - 1 < -P["dd_limite_na_volta"]:
                pausa, fundo, recuperando = P["dd_pausa"], eq, False
                alvo = 0.0
            elif recuperando:
                fundo = min(fundo, eq)
                if eq / fundo - 1 >= P["dd_recuperacao"]:
                    recuperando, pico = False, eq          # recuperado: novo pico de referência
                else:
                    alvo *= P["dd_fator"]
        pos[t] = round(alvo, 4)
    return pos


def avaliar(f: np.ndarray, pos: np.ndarray, ref_pos: np.ndarray | None = None, custo: float = CUSTO_OFICIAL) -> dict:
    g = retornos_liquidos(f, pos, custo)
    curva = np.cumprod(1 + g)
    pico = np.maximum.accumulate(np.concatenate([[1.0], curva]))
    dd = np.concatenate([[1.0], curva]) / pico - 1
    abaixo, maior = 0, 0
    for x in dd:
        abaixo = abaixo + 1 if x < 0 else 0
        maior = max(maior, abaixo)
    sd = g.std(ddof=1) if len(g) > 1 else 0
    neg = g[g < 0]
    dn = np.sqrt(np.sum(neg ** 2) / len(g)) if len(neg) else 0
    troca = np.abs(np.diff(np.concatenate([[0.0], pos])))[:-1]
    anos = len(g) / DIAS_ANO
    total = float(curva[-1] - 1)
    out = {"retorno_total": total, "cagr": float((1 + total) ** (1 / anos) - 1) if total > -1 else -1.0,
           "drawdown_max": float(dd.min()), "dias_maximos_abaixo_do_pico": int(maior),
           "sharpe": float(g.mean() / sd * np.sqrt(DIAS_ANO)) if sd > 0 else 0.0,
           "sortino": float(g.mean() / dn * np.sqrt(DIAS_ANO)) if dn > 0 else None,
           "exposicao_media": float(pos[:-1].mean()), "custos": float(troca.sum() * custo),
           "trocas": int(np.count_nonzero(troca)), "retorno_por_drawdown": float(total / -dd.min()) if dd.min() < 0 else None}
    if ref_pos is not None:
        r = f[1:] / f[:-1] - 1
        falta = np.maximum(ref_pos[:-1] - pos[:-1], 0)
        out["oportunidade_perdida"] = float(np.sum(falta * np.maximum(r, 0)))   # alta que deixou de capturar
        out["perda_evitada"] = float(np.sum(falta * np.maximum(-r, 0)))         # queda que deixou de sofrer
    return out


def comparar(f: np.ndarray, regra: str, sementes: int = 2000) -> dict:
    f = np.asarray(f, float)
    base = REGRAS[regra](f)
    corte = int(len(f) * 0.7)
    g_orig = retornos_liquidos(f, base)
    res = {}
    for mec in MECANISMOS:
        pos = posicoes(f, base, mec)
        g = retornos_liquidos(f, pos)
        boot = np.array(bootstrap_pareado(g, g_orig, 0, sementes, 12_2)) if mec != "original" else None
        res[mec] = {"completo": avaliar(f, pos, base), "adverso": avaliar(f, pos, base, CUSTO_ADVERSO),
                    "ultimos_30pct": avaliar(f[corte:], pos[corte:], base[corte:]),
                    "vs_original": None if boot is None else {
                        "prob_sharpe_maior": float(np.mean(boot[:, 1] > 0)),
                        "dif_sharpe_ic90": [float(np.quantile(boot[:, 1], 0.05)), float(np.quantile(boot[:, 1], 0.95))]}}
    return res


def carteira(precos: dict[str, np.ndarray], mecanismo: str, limitar: bool) -> dict:
    """Peso igual nas 9 candidatas (alinhadas pelo fim; SOL começa em 2020). Com `limitar`: teto por ativo e
    corte por correlação alta. Os pesos usam só informação até t."""
    n = min(len(v) for v in precos.values())
    P = PARAMETROS
    exp = {}
    for ativo, regra in CANDIDATAS:
        f = precos[ativo][-n:]
        exp[(ativo, regra)] = posicoes(f, REGRAS[regra](f), mecanismo) / len(CANDIDATAS)
    por_ativo = {a: sum(v for (x, _), v in exp.items() if x == a) for a in {a for a, _ in CANDIDATAS}}
    if limitar:
        rets = {a: np.concatenate([[0.0], precos[a][-n:][1:] / precos[a][-n:][:-1] - 1]) for a in por_ativo}
        fator = np.ones(n)
        nomes = sorted(rets)
        for t in range(P["corr_janela"], n):
            janela = np.array([rets[a][t - P["corr_janela"] + 1:t + 1] for a in nomes])
            c = np.corrcoef(janela)
            media = (c.sum() - len(nomes)) / (len(nomes) ** 2 - len(nomes))
            if media > P["corr_limite"]:
                fator[t] = 1 - P["corr_corte"]
        por_ativo = {a: np.minimum(v, P["teto_ativo"]) * fator for a, v in por_ativo.items()}
    g = np.zeros(n - 1)
    custos = 0.0
    for a, w in por_ativo.items():
        f = precos[a][-n:]
        g += retornos_liquidos(f, w)
        custos += float(np.abs(np.diff(np.concatenate([[0.0], w])))[:-1].sum() * CUSTO_OFICIAL)
    curva = np.cumprod(1 + g)
    pico = np.maximum.accumulate(np.concatenate([[1.0], curva]))
    sd = g.std(ddof=1)
    return {"retorno_total": float(curva[-1] - 1), "drawdown_max": float((np.concatenate([[1.0], curva]) / pico - 1).min()),
            "sharpe": float(g.mean() / sd * np.sqrt(DIAS_ANO)) if sd > 0 else 0.0, "custos": custos,
            "exposicao_media": float(sum(por_ativo.values())[:-1].mean()), "dias": int(n - 1)}


def rodar(retrato: Path, sementes: int = 2000) -> dict:
    from dados import carregar
    precos = {a: carregar(retrato, a)[0] for a in {a for a, _ in CANDIDATAS}}
    individual = {f"{a}:{r}": comparar(precos[a], r, sementes) for a, r in CANDIDATAS}
    cart = {f"{m}{'+concentracao_correlacao' if lim else ''}": carteira(precos, m, lim)
            for m in ("original", "conjunto") for lim in (False, True)}
    return {"versao": VERSAO, "parametros": PARAMETROS, "custo_oficial": CUSTO_OFICIAL, "custo_adverso": CUSTO_ADVERSO,
            "individual": individual, "carteira": cart}


def markdown(r: dict) -> str:
    L = [f"# Proteção patrimonial — experimento (versão `{r['versao']}`)", "",
         "Parâmetros pré-declarados, nenhum ajustado. Custo oficial 0,15%/lado. “Últimos 30%” não é teste inédito.", "",
         "## Por candidata (histórico completo)", "",
         "| Candidata | Mecanismo | Retorno | Drawdown | Dias abaixo do pico | Sharpe | Sortino | Exposição | Custos "
         "| Oport. perdida | Perda evitada | Retorno c/ custo adverso | Últimos 30% (DD) | P(Sharpe > original) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for nome, mecs in r["individual"].items():
        for mec, x in mecs.items():
            c, u, v = x["completo"], x["ultimos_30pct"], x["vs_original"]
            L.append(f"| {nome} | {mec} | {c['retorno_total']:+.0%} | {c['drawdown_max']:.1%} | {c['dias_maximos_abaixo_do_pico']} | "
                     f"{c['sharpe']:.2f} | {'—' if c['sortino'] is None else format(c['sortino'], '.2f')} | {c['exposicao_media']:.0%} | "
                     f"{c['custos']:.1%} | {c['oportunidade_perdida']:.0%} | {c['perda_evitada']:.0%} | "
                     f"{x['adverso']['retorno_total']:+.0%} | {u['retorno_total']:+.0%} ({u['drawdown_max']:.0%}) | "
                     f"{'—' if v is None else format(v['prob_sharpe_maior'], '.2f')} |")
    L += ["", "## Resumo: mediana das 9 candidatas por mecanismo", "",
          "| Mecanismo | Drawdown mediano | Pior drawdown | Sharpe mediano | Retorno mediano | Custos medianos | Candidatas com DD < 40% |",
          "|---|---|---|---|---|---|---|"]
    for mec in MECANISMOS:
        cs = [m[mec]["completo"] for m in r["individual"].values()]
        L.append(f"| {mec} | {np.median([c['drawdown_max'] for c in cs]):.1%} | {min(c['drawdown_max'] for c in cs):.1%} | "
                 f"{np.median([c['sharpe'] for c in cs]):.2f} | {np.median([c['retorno_total'] for c in cs]):+.0%} | "
                 f"{np.median([c['custos'] for c in cs]):.1%} | {sum(c['drawdown_max'] > -0.40 for c in cs)}/9 |")
    L += ["", "## Carteira com as 9 candidatas (peso igual, desde o início de SOL)", "",
          "| Variante | Retorno | Drawdown | Sharpe | Exposição | Custos |", "|---|---|---|---|---|---|"]
    for k, c in r["carteira"].items():
        L.append(f"| {k} | {c['retorno_total']:+.0%} | {c['drawdown_max']:.1%} | {c['sharpe']:.2f} | {c['exposicao_media']:.0%} | {c['custos']:.1%} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrato", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--sementes", type=int, default=2000)
    a = ap.parse_args(argv)
    r = rodar(a.retrato, a.sementes)
    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / f"protecao-{VERSAO}.json").write_text(json.dumps(r, indent=1))
    (a.saida / f"protecao-{VERSAO}.md").write_text(markdown(r), encoding="utf-8")
    print(a.saida / f"protecao-{VERSAO}.md")


if __name__ == "__main__":
    main()
