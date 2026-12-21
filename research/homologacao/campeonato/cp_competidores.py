"""Construção dos competidores a partir dos sinais. Tudo determinístico; nada é ajustado em dados."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cp_motor import Sinal  # noqa: E402

from palacio.coletivo.conselho import deliberar  # noqa: E402
from palacio.coletivo.replay import REGRAS  # noqa: E402
from palacio.homologacao import nao_operar as NO  # noqa: E402

VOZES = ("TREND", "VOLUME", "LEVELS", "VISION", "EINSTEIN", "NEURAL")
# origem declarada de cada voz (famílias de cálculo distintas; TODAS usam as mesmas velas: independência real é limitada)
ORIGEM = {"TREND": "calc_tendencia", "VOLUME": "calc_volume", "LEVELS": "calc_niveis", "VISION": "calc_candles",
          "EINSTEIN": "calc_estatistica", "NEURAL": "calc_modelo"}
T_CRIT = 1.96
SEMENTES_ALEATORIO = tuple(range(1, 21))
P_ENTRADA, P_SAIDA = 0.02, 1 / 24


def codigos(s: dict) -> dict:
    """Voto de cada agente por hora: 0 abstém, 1 BUY, 2 WAIT (derivado do relatório REAL do agente)."""
    n = len(s["trend"])
    c = {}
    c["TREND"] = np.where(s["trend"] == 1, 1, 2)
    c["VOLUME"] = np.where(s["vol_obj"] > 0, 2, 0)
    c["LEVELS"] = np.where(s["lev"] == 1, 1, np.where(s["lev"] == -1, 2, 0))
    c["VISION"] = np.where(s["vis"] == 1, 1, np.where(s["vis"] == -1, 2, 0))
    c["EINSTEIN"] = np.where(s["ein_t"] > T_CRIT, 1, np.where(s["ein_t"] < -T_CRIT, 2, 0))
    c["NEURAL"] = np.where(s["neu_edge"] > 0, np.where(s["neu_p"] > 0.5, 1, 2), 0)
    return {k: v.astype(np.int8) for k, v in c.items()}


def _json_voz(codigo: int) -> str:
    if codigo == 0:
        return json.dumps({"resposta": None, "abstencao": True, "lista": [], "ids": [], "confianca": 0.5, "justificativa": "sem informação"})
    return json.dumps({"resposta": "BUY" if codigo == 1 else "WAIT", "abstencao": False, "lista": [], "ids": ["e1"], "confianca": 0.5,
                       "justificativa": "regra determinística do agente"})


_MEMO: dict = {}


def conselho_real(votos: tuple) -> str:
    """`votos` = códigos na ordem de VOZES. Chama coletivo.conselho.deliberar (SIMULADO, sem IA). Devolve a postura."""
    if votos not in _MEMO:
        analises = {a: {"resposta": _json_voz(c), "origem": ORIGEM[a]} for a, c in zip(VOZES, votos)}
        _MEMO[votos] = deliberar(analises, {"e1"})["postura"]
    return _MEMO[votos]


def regra_vetorial(cod: np.ndarray):
    """Mesma regra de `deliberar` para origens distintas: o voto mais frequente precisa ter >= 2 e ser estritamente maior. cod: (k, n)."""
    nb, nw = (cod == 1).sum(0), (cod == 2).sum(0)
    return (nb >= 2) & (nb > nw), (nw >= 2) & (nw > nb)


def conselho_sinais(cod: dict):
    mat = np.stack([cod[a] for a in VOZES])                    # (6, n)
    n = mat.shape[1]
    ent, sai = np.zeros(n, bool), np.zeros(n, bool)
    chaves = {}
    for j in range(n):
        k = tuple(int(x) for x in mat[:, j])
        chaves.setdefault(k, []).append(j)
    for k, js in chaves.items():
        p = conselho_real(k)
        if p == "APOIAR BUY":
            ent[js] = True
        elif p == "APOIAR WAIT":
            sai[js] = True
    return ent, sai


def sinais_originais(s: dict, cod: dict) -> dict:
    t, c = s["trend"], cod
    neu_ok = (s["neu_edge"] > 0) & (s["neu_p"] > 0.5)
    return {
        "orig_TREND": (t == 1, t == -1),
        "nucleo_deterministico": ((t == 1) & (s["trend_obj"] == 0) & (s["vol_obj"] == 0), t == -1),
        "orig_LEVELS": (s["lev"] == 1, s["lev"] == -1),
        "orig_VISION": (s["vis"] == 1, s["vis"] == -1),
        "orig_EINSTEIN": (s["ein_t"] > T_CRIT, s["ein_t"] <= 0),
        "orig_NEURAL": (neu_ok, ~neu_ok),
        "conselho_mega_brain": conselho_sinais(c)}


def referencias(velas: list, i_ini: int, seed_sorteio: int | None = None) -> dict:
    """caixa, comprar e manter, SMA 20/50 e Donchian 20/10 (funções reais de palacio.coletivo.replay) e controle aleatório."""
    n = len(velas)
    z = np.zeros(n, bool)
    sma, don = REGRAS["sma_20_50"], REGRAS["donchian_20_10"]
    e1, s1, e2, s2 = z.copy(), z.copy(), z.copy(), z.copy()
    for i in range(i_ini, n - 1):
        v = velas[max(0, i - 250): i + 1]
        e1[i], s1[i] = bool(sma(v, False)), not sma(v, True)
        e2[i], s2[i] = bool(don(v, False)), not don(v, True)
    bh = z.copy()
    bh[i_ini] = True
    return {"caixa": (z.copy(), z.copy()), "comprar_manter": (bh, z.copy()), "sma_20_50": (e1, s1), "donchian_20_10": (e2, s2)}


def aleatorio(n: int, i_ini: int, semente: int, ativo_idx: int):
    rng = np.random.default_rng([semente, ativo_idx])
    ent = rng.random(n) < P_ENTRADA
    sai = rng.random(n) < P_SAIDA
    ent[:i_ini] = False
    return ent, sai


def com_nao_operar(velas_ativo: list, ent, sai, criterios=NO.CRITERIOS) -> Sinal:
    def veto(a, i, estado):
        f = NO.features_pit(velas_ativo, ate=i + 1)         # só velas[: i+1]; a entrada ocorre na abertura de i+1
        return NO.avaliar(f, estado["ultimos_liquidos"], estado["outras_posicoes"], criterios)
    return Sinal(ent, sai, veto)


def shapley_exato(n: int, valor) -> list:
    """Shapley exato e determinístico de n jogadores; `valor(S: tuple ordenada)` = valor da coalizão (valor(()) deve ser 0)."""
    import math
    out = []
    for j in range(n):
        tot = 0.0
        for k in range(n):
            for S in itertools.combinations([x for x in range(n) if x != j], k):
                w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
                tot += w * (valor(tuple(sorted(S + (j,)))) - valor(S))
        out.append(tot)
    return out
