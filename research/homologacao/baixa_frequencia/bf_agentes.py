"""Ablação de agentes (missão 7). Só usa sinais históricos que REALMENTE existem (cache determinístico de campeonato/sinais.py,
sem IA). ORACLE e MAGNUS dependem de IA paga e NÃO têm sinal histórico: aqui há só o contrato de exportação e a ferramenta
(testada com sinais sintéticos rotulados SINTÉTICO). Nunca inventa sinais."""
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import bf_estatistica as ES
import bf_estrategias as E

VOZES_COM_SINAL = ("TREND", "VOLUME", "EINSTEIN", "NEURAL")
VOZES_EXTRAS_COM_SINAL = ("LEVELS", "VISION")
SEM_SINAL_HISTORICO = ("ORACLE", "MAGNUS")
SEM_EVIDENCIA = ("CHRONOS", "MULTIVERSE", "ATLAS", "SENTINEL", "GUARDIAN", "CAPITAL", "SHIELD")   # sem sinal direcional próprio (ver sinais.py)
T_CRIT = 1.96
H = 3_600_000
DIA = 86_400_000
I0_HORA = 1415                                        # índice horário de 2025-03-01 00:00 UTC no cache de sinais (primeiro sinal não nulo)
T0_SINAIS_MS = int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)
N_HORAS_CACHE = 17135                                 # termina em 2026-12-15 23:00 UTC (corte antigo); só usamos até o corte atual


def contrato_exportacao() -> dict:
    """JSON Schema do arquivo que ORACLE/MAGNUS deveriam exportar (um registro por decisão histórica REAL, causal, gravada na hora)."""
    return {"$schema": "http://json-schema.org/draft-07/schema#", "title": "VotoHistoricoDeAgente", "type": "object",
            "required": ["agente", "ativo", "t_decisao_ms", "voto"], "additionalProperties": False,
            "properties": {"agente": {"type": "string", "enum": list(SEM_SINAL_HISTORICO)},
                           "ativo": {"type": "string", "enum": ["BTCUSDT", "ETHUSDT"]},
                           "t_decisao_ms": {"type": "integer", "description": "instante (UTC, ms) do FECHAMENTO diário em que o voto foi emitido; o voto só pode usar dados anteriores a ele"},
                           "voto": {"type": "integer", "enum": [0, 1, 2], "description": "0 abstém, 1 BUY, 2 WAIT"},
                           "confianca": {"type": "number", "minimum": 0, "maximum": 1},
                           "gravado_em_ms": {"type": "integer", "description": "quando o registro foi gravado; deve ser <= t_decisao_ms + 1 dia (prova de que não é retrospectivo)"}}}


def validar_exportacao(reg: dict) -> None:
    s = contrato_exportacao()
    falta = [k for k in s["required"] if k not in reg]
    if falta:
        raise ValueError(f"campos ausentes: {falta}")
    extra = set(reg) - set(s["properties"])
    if extra:
        raise ValueError(f"campos fora do contrato: {sorted(extra)}")
    if reg["voto"] not in s["properties"]["voto"]["enum"] or isinstance(reg["voto"], bool):
        raise ValueError("voto inválido")
    if reg["ativo"] not in s["properties"]["ativo"]["enum"]:
        raise ValueError("ativo inválido")
    if not isinstance(reg["t_decisao_ms"], int):
        raise ValueError("t_decisao_ms deve ser inteiro")


def codigos(s: dict) -> dict:
    """Mesma tradução de campeonato/competidores.codigos: 0 abstém, 1 BUY, 2 WAIT (a partir do relatório determinístico REAL do agente)."""
    c = {"TREND": np.where(s["trend"] == 1, 1, 2), "VOLUME": np.where(s["vol_obj"] > 0, 2, 0),
         "LEVELS": np.where(s["lev"] == 1, 1, np.where(s["lev"] == -1, 2, 0)),
         "VISION": np.where(s["vis"] == 1, 1, np.where(s["vis"] == -1, 2, 0)),
         "EINSTEIN": np.where(s["ein_t"] > T_CRIT, 1, np.where(s["ein_t"] < -T_CRIT, 2, 0)),
         "NEURAL": np.where(s["neu_edge"] > 0, np.where(s["neu_p"] > 0.5, 1, 2), 0)}
    return {k: v.astype(np.int8) for k, v in c.items()}


def carregar_sinais_reais(agentes, pasta=None, n_dias: int | None = None) -> dict:
    """Votos DIÁRIOS (fechamento 00:00 UTC) a partir do cache horário real. {ativo: {agente: int8[n_dias]}} a partir de 2025-03-01.
    n_dias: nº de dias de decisão (o último dia sem abertura seguinte fica com voto 0)."""
    for a in agentes:
        if a in SEM_SINAL_HISTORICO:
            raise ValueError(f"{a} depende de IA paga e não tem sinal histórico; não inventar (use o contrato de exportação)")
        if a not in VOZES_COM_SINAL + VOZES_EXTRAS_COM_SINAL:
            raise ValueError(f"{a}: sem evidência histórica disponível")
    pasta = Path(pasta or os.environ.get("PALACIO_CACHE_SINAIS", ""))
    saida = {}
    for ativo in ("BTCUSDT", "ETHUSDT"):
        z = np.load(pasta / f"sinais_{ativo}.npz")
        s = {k: z[k] for k in z.files}
        assert len(s["trend"]) == N_HORAS_CACHE, "cache de sinais com tamanho inesperado"
        cod = codigos(s)
        total_dias = (N_HORAS_CACHE - I0_HORA) // 24
        nd = total_dias if n_dias is None else n_dias
        idx = I0_HORA + 24 * np.arange(nd) + 23              # vela horária das 23:00 = fechamento do dia
        assert idx.max() < N_HORAS_CACHE
        saida[ativo] = {a: cod[a][idx] for a in agentes}
    return saida


def regra_conselho(cod: np.ndarray):
    """Regra de coletivo.conselho.deliberar para origens distintas: o mais votado precisa ter >= 2 votos e ser estritamente maior."""
    nb, nw = (cod == 1).sum(0), (cod == 2).sum(0)
    return (nb >= 2) & (nb > nw), (nw >= 2) & (nw > nb)


def estado(ent, sai):
    """Posição desejada no fechamento do dia: entra no sinal de entrada, sai no de saída, senão mantém."""
    pos, out = 0.0, np.zeros(len(ent))
    for d in range(len(ent)):
        if ent[d]:
            pos = 1.0
        elif sai[d]:
            pos = 0.0
        out[d] = pos
    return out


def _alvos(votos_ativo: dict, vozes: tuple, modo: str):
    cod = np.stack([votos_ativo[v] for v in vozes])
    if modo == "solo":
        ent, sai = cod[0] == 1, cod[0] == 2
    else:
        ent, sai = regra_conselho(cod)
    return estado(ent, sai)


def _rodar(votos, ohlc, vozes, modo, capital, lado):
    ativos = list(votos)
    O = np.stack([ohlc[a][0] for a in ativos], 1)
    C = np.stack([ohlc[a][1] for a in ativos], 1)
    A = np.stack([_alvos(votos[a], vozes, modo) for a in ativos], 1)
    return E.bolsos(O, C, A, capital, lado), O, C


def _controle(res, O, C, capital, lado, n_controle, rng):
    """Retornos finais (%) de controles aleatórios com o MESMO nº de entradas e o MESMO tempo em posição, por bolso."""
    n, k = O.shape
    par = []
    for j, b in enumerate(res["bolsos"]):
        m = int((b["exposicao_dia"][1:] > 1e-9).sum())
        kk = len(b["ops"])
        par.append((kk, m))
    if not all(E.viavel(n, kk, m) for kk, m in par):
        return None
    out = np.zeros(n_controle)
    for i in range(n_controle):
        tot = 0.0
        for j, (kk, m) in enumerate(par):
            tot += E.valor_controle_bolso(O[:, j], C[:, j], kk, m, 1.0, capital / k, lado, rng)
        out[i] = 100 * (tot / capital - 1)
    return out


def ablacao(votos: dict, ohlc: dict, capital: float, lado: float, sintetico: bool, n_controle: int = 1000, semente: int = 20261221,
            vozes: tuple | None = None, B_boot: int = ES.B) -> dict:
    """votos: {ativo: {agente: int8[n]}} (0/1/2); ohlc: {ativo: (abertura[n], fecho[n])} alinhados por dia de decisão.
    Compara conselho completo, sem cada agente (leave-one-out) e cada agente sozinho, com o MESMO motor e custos, e com controle
    aleatório de mesmo giro. `contribuicao_*` = completo - sem_X (positivo: X ajuda). Bruto (custo 0) separa efeito de sinal de efeito de giro."""
    ativos = list(votos)
    vozes = tuple(vozes or votos[ativos[0]].keys())
    rng = np.random.default_rng(semente)
    variantes = {"completo": (vozes, "conselho")}
    for v in vozes:
        variantes[f"sem_{v}"] = (tuple(x for x in vozes if x != v), "conselho")
    for v in vozes:
        variantes[f"solo_{v}"] = ((v,), "solo")
    out, rets = {}, {}
    for nome, (vz, modo) in variantes.items():
        if modo == "conselho" and len(vz) < 2:
            out[nome] = {"nota": "menos de 2 vozes: o conselho não decide"}
            continue
        res, O, C = _rodar(votos, ohlc, vz, modo, capital, lado)
        bruto, _, _ = _rodar(votos, ohlc, vz, modo, capital, 0.0)
        ret = 100 * (res["equity"][-1] / capital - 1)
        ctrl = _controle(res, O, C, capital, lado, n_controle, rng)
        rets[nome] = res["equity"][1:] / res["equity"][:-1] - 1
        out[nome] = {"retorno_pct": round(float(ret), 4), "retorno_bruto_pct": round(float(100 * (bruto["equity"][-1] / capital - 1)), 4),
                     "operacoes": len(res["ops"]), "custos_usd": round(res["custo_total"], 2),
                     "exposicao_media_pct": round(float(100 * res["exposicao_dia"][1:].mean()), 2),
                     "queda_maxima_pct": round(float(100 * (res["equity"] / np.maximum.accumulate(res["equity"]) - 1).min()), 2),
                     "controle_media_pct": None if ctrl is None else round(float(ctrl.mean()), 4),
                     "percentil_controle_mesmo_giro": None if ctrl is None else round(float((ctrl < ret).mean()), 4)}
    # inferência descritiva vs caixa (bootstrap estacionário), com Holm sobre TODAS as variantes desta chamada (família não pré-registrada: exploratória)
    nomes = [k for k in out if k in rets and out[k]["operacoes"] > 0]
    if nomes:
        idx = ES.indices_bootstrap(len(next(iter(rets.values()))), B_boot)
        ps = []
        for k in nomes:
            ic = ES.resumo_ic(ES.boot_media(rets[k], idx), rets[k].mean())
            out[k]["ic95_retorno_medio_diario_vs_caixa"] = [round(x, 6) for x in ic["ic95"]]
            out[k]["p_unilateral_vs_caixa"] = round(ic["p_unilateral"], 5)
            ps.append(ic["p_unilateral"])
        for k, q in zip(nomes, ES.holm(ps)):
            out[k]["p_holm_familia_da_ablacao"] = round(q, 5)
    comp = out["completo"]
    contrib = {}
    for v in vozes:
        s = out.get(f"sem_{v}", {})
        if "retorno_pct" not in s:
            continue
        liq, brt = comp["retorno_pct"] - s["retorno_pct"], comp["retorno_bruto_pct"] - s["retorno_bruto_pct"]
        contrib[v] = {"contribuicao_liquida_pp": round(liq, 4), "contribuicao_bruta_pp": round(brt, 4),
                      "delta_operacoes": comp["operacoes"] - s["operacoes"],
                      "leitura": ("melhora o líquido e o bruto (efeito de sinal)" if liq > 0 and brt > 0 else
                                  "melhora só o líquido: efeito de menos giro/custo, não de sinal" if liq > 0 else
                                  "não melhora o líquido")}
    return {"rotulo": "SINTÉTICO" if sintetico else "REAL: sinais determinísticos históricos (sem IA); exploratório",
            "vozes": list(vozes), "n_variantes_na_familia": len(nomes), "conselhos": out, "contribuicao_por_agente": contrib}
