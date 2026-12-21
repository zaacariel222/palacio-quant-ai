"""Inteligência para NÃO operar (EXPERIMENTAL, INERTE, só simulação).

Critérios objetivos para permanecer em caixa. Funções puras: nada de rede, IA, relógio, arquivo ou estado global.
Cada critério devolve `(operar: bool, motivos: list[str])`. Os limiares são FIXOS e foram declarados antes dos testes
(docs/homologacao/INVESTIGACAO_PREJUIZOS.md); nenhum foi ajustado em dados.

Ponto no tempo: `features_pit(velas, ate=k)` só usa `velas[:k]` (velas já fechadas, a última é a da hora anterior à entrada).
Nada aqui está ligado ao pipeline oficial: `LIGADO = False`; só testes e pesquisa importam este módulo.
Resultado das investigações: ver docs/homologacao/NAO_OPERAR.md (nenhum filtro está aprovado como vantagem demonstrada).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from palacio.custos import CUSTO_IDA_E_VOLTA
from palacio.quant.indicators import adx

LIGADO = False                      # inerte: o pipeline oficial não importa este módulo
H = 3_600_000
CUSTO_IDA_VOLTA_PCT = CUSTO_IDA_E_VOLTA * 100      # 0,30%
JANELA_PERCENTIL = 720              # 30 dias de velas de 1 h
MINIMO_VELAS = 60


@dataclass(frozen=True)
class Limiares:
    adx_min: float = 20.0                       # F1
    margem_custo: float = 3.0                   # F2: movimento esperado >= margem x custo ida e volta
    horizonte_h: int = 24                       # F2
    rank_vol_max: float = 0.80                  # F3
    vol_ratio_min: float = 0.8                  # F5
    horas_bloqueadas: tuple = (0, 1, 2, 3, 4, 5)  # F6 (UTC)
    n_perdas_seguidas: int = 3                  # F7
    max_outras_posicoes: int = 0                # F8


PADRAO = Limiares()


# ---------------------------------------------------------------- características (ponto no tempo)
def features_pit(velas, ate: int | None = None) -> dict:
    """velas = [(t_ms, abertura, máxima, mínima, fechamento, volume)] em ordem. Usa APENAS velas[:ate].
    `ate` = índice da primeira vela que ainda NÃO é conhecida (a que abre na hora da entrada)."""
    v = velas[:ate] if ate is not None else velas
    n = len(v)
    out = {"n_velas": n}
    if n < MINIMO_VELAS:
        return out
    w = v[-(JANELA_PERCENTIL + 40):]
    t = np.array([x[0] for x in w], dtype=float)
    h = np.array([x[2] for x in w], dtype=float)
    l = np.array([x[3] for x in w], dtype=float)
    c = np.array([x[4] for x in w], dtype=float)
    vol = np.array([x[5] for x in w], dtype=float)
    tr = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    cs = np.concatenate([[0.0], np.cumsum(tr)])
    atr = (cs[14:] - cs[:-14]) / 14                          # ATR(14) simples, alinhada a c[14:]
    atr_pct = 100 * atr / c[14:]
    atual = float(atr_pct[-1])
    out["atr_pct"] = atual
    ant = atr_pct[-(JANELA_PERCENTIL + 1):-1]
    out["rank_vol"] = float((ant <= atual).mean()) if len(ant) >= JANELA_PERCENTIL // 2 else None
    out["close"] = float(c[-1])
    out["sma20"] = float(c[-20:].mean())
    out["sma50"] = float(c[-50:].mean())
    out["ret_24h_pct"] = float(100 * (c[-1] / c[-25] - 1)) if len(c) > 25 else None
    mov = c[-61:]
    cam = float(np.abs(np.diff(mov)).sum()) if len(mov) == 61 else 0.0
    out["eficiencia_60"] = float(abs(mov[-1] - mov[0]) / cam) if cam else None
    r = np.diff(c[-25:]) / c[-25:-1]
    out["dispersao_24h_pct"] = float(100 * r.std(ddof=1)) if len(r) == 24 else None
    out["adx14"] = adx(list(h[-150:]), list(l[-150:]), list(c[-150:]))
    base = vol[:-24]
    if len(base) >= JANELA_PERCENTIL // 2:
        m24 = float(base[-JANELA_PERCENTIL:].mean() * 24)
        out["vol_ratio_24h"] = float(vol[-24:].sum() / m24) if m24 > 0 else None
    else:
        out["vol_ratio_24h"] = None
    out["hora_utc"] = int(((t[-1] + H) // H) % 24)           # hora da vela seguinte = hora da entrada
    out["movimento_esperado_pct"] = atual * math.sqrt(PADRAO.horizonte_h)
    return out


# ---------------------------------------------------------------- critérios (cada um: operar?, motivos)
def _sem(f, *chaves):
    faltam = [k for k in chaves if f.get(k) is None]
    return (False, [f"dados insuficientes: {', '.join(faltam)}"]) if faltam else None


def lateral(f: dict, lim: Limiares = PADRAO):
    """F1: mercado lateral (ADX baixo): seguir tendência paga custo sem receber prêmio."""
    if (x := _sem(f, "adx14")):
        return x
    return (True, []) if f["adx14"] >= lim.adx_min else (False, [f"lateral: ADX {f['adx14']:.1f} < {lim.adx_min}"])


def custo_maior_que_ganho(ganho_esperado_pct: float, custo_ida_volta_pct: float = CUSTO_IDA_VOLTA_PCT, margem: float = 1.0):
    """Genérico: ganho esperado precisa superar `margem` x custo."""
    ok = ganho_esperado_pct >= margem * custo_ida_volta_pct
    return (True, []) if ok else (False, [f"custo: ganho esperado {ganho_esperado_pct:.3f}% < {margem}x custo {custo_ida_volta_pct:.2f}%"])


def sem_vantagem(f: dict, lim: Limiares = PADRAO):
    """F2: movimento esperado (ATR% x raiz do horizonte) abaixo de margem x custo de ida e volta."""
    if (x := _sem(f, "atr_pct")):
        return x
    mov = f["atr_pct"] * math.sqrt(lim.horizonte_h)
    return custo_maior_que_ganho(mov, CUSTO_IDA_VOLTA_PCT, lim.margem_custo)


def incerteza(f: dict, lim: Limiares = PADRAO):
    """F3: volatilidade no topo da própria distribuição de 30 dias (incerteza excessiva)."""
    if (x := _sem(f, "rank_vol")):
        return x
    return (True, []) if f["rank_vol"] < lim.rank_vol_max else (False, [f"incerteza: volatilidade no percentil {f['rank_vol']:.2f} >= {lim.rank_vol_max}"])


def sem_confirmacao(f: dict, lim: Limiares = PADRAO):
    """F4: tendência curta sem confirmação da média de 50 velas."""
    if (x := _sem(f, "close", "sma50")):
        return x
    return (True, []) if f["close"] > f["sma50"] else (False, ["sem confirmação: fechamento <= SMA50"])


def liquidez(f: dict, lim: Limiares = PADRAO):
    """F5: volume das últimas 24 h abaixo de vol_ratio_min x o habitual."""
    if (x := _sem(f, "vol_ratio_24h")):
        return x
    return (True, []) if f["vol_ratio_24h"] >= lim.vol_ratio_min else (False, [f"liquidez: volume 24h {f['vol_ratio_24h']:.2f}x o habitual"])


def horario(f: dict, lim: Limiares = PADRAO):
    """F6: horas UTC declaradas de baixa liquidez."""
    if (x := _sem(f, "hora_utc")):
        return x
    return (False, [f"horário: {f['hora_utc']}h UTC bloqueada"]) if f["hora_utc"] in lim.horas_bloqueadas else (True, [])


def sequencia_improdutiva(ultimos_liquidos: list, lim: Limiares = PADRAO):
    """F7: as n últimas operações ENCERRADAS antes da entrada foram todas perdas líquidas."""
    u = list(ultimos_liquidos)[-lim.n_perdas_seguidas:]
    if len(u) == lim.n_perdas_seguidas and all(x < 0 for x in u):
        return False, [f"sequência improdutiva: {lim.n_perdas_seguidas} perdas seguidas"]
    return True, []


def exposicao(outras_posicoes_abertas: int, lim: Limiares = PADRAO):
    """F8: já há posição aberta em outro ativo (BTC e ETH são altamente correlacionados)."""
    if outras_posicoes_abertas > lim.max_outras_posicoes:
        return False, [f"exposição: {outras_posicoes_abertas} posição(ões) aberta(s) em outro ativo"]
    return True, []


CRITERIOS = ("F1_lateral", "F2_sem_vantagem", "F3_incerteza", "F4_sem_confirmacao", "F5_liquidez",
             "F6_horario", "F7_sequencia", "F8_exposicao")


def criterio(nome: str, f: dict, ultimos_liquidos=(), outras_posicoes: int = 0, lim: Limiares = PADRAO):
    if nome == "F1_lateral":
        return lateral(f, lim)
    if nome == "F2_sem_vantagem":
        return sem_vantagem(f, lim)
    if nome == "F3_incerteza":
        return incerteza(f, lim)
    if nome == "F4_sem_confirmacao":
        return sem_confirmacao(f, lim)
    if nome == "F5_liquidez":
        return liquidez(f, lim)
    if nome == "F6_horario":
        return horario(f, lim)
    if nome == "F7_sequencia":
        return sequencia_improdutiva(ultimos_liquidos, lim)
    if nome == "F8_exposicao":
        return exposicao(outras_posicoes, lim)
    raise KeyError(nome)


def avaliar(f: dict, ultimos_liquidos=(), outras_posicoes: int = 0, criterios=CRITERIOS, lim: Limiares = PADRAO):
    """Função pura: (operar, motivos). Basta UM critério reprovar para ficar em caixa."""
    motivos: list[str] = []
    for nome in criterios:
        ok, m = criterio(nome, f, ultimos_liquidos, outras_posicoes, lim)
        if not ok:
            motivos += m
    return (not motivos), motivos


def decidir(f: dict, **kw):
    """Porta de entrada inerte: com LIGADO = False sempre libera (não altera nada)."""
    if not LIGADO:
        return True, ["nao_operar desligado (inerte)"]
    return avaliar(f, **kw)
