"""Avaliador prospectivo: lê SOMENTE o arquivo append-only de candles (cadeia verificada) e calcula as estratégias congeladas.
Marcos de 30/60/90 dias de SIMULAÇÃO (após 30 dias de aquecimento dos sinais, todos dentro do arquivo). Antes do período:
'dados insuficientes' e nenhuma métrica. Nada aqui é evidência estatística suficiente; aprovação só no confirmatório (>= 365 dias)."""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

AQUI = Path(__file__).resolve().parent
for sub in ("baixa_frequencia", "rentabilidade_m5", "prospectivo"):
    sys.path.insert(0, str(AQUI.parent / sub))
import bf_analise as AN  # noqa: E402
import bf_estatistica as ES  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402
import m5_estrategias as S  # noqa: E402
import pr_coletor as CO  # noqa: E402
import pr_spec as SP  # noqa: E402

AQUECIMENTO = 30
PONTOS = (30, 60, 90)
CONFIRMATORIO_DIAS = 365
SEMENTE = 20261222
ALFA_FAMILIA = 0.05
HOLM = 6
LIMITE_QUEDA_PCT = -30.0
ESTRATEGIAS = ("H-LF1", "H-LF2", "H-LF3", "M5-2", "M5-3")
ADVERTENCIA = ("Este ponto de acompanhamento NÃO é evidência estatística suficiente: com poucas semanas de dados o poder de qualquer teste é muito baixo "
               "(ver `poder_aproximado_sharpe_1`). Serve para monitorar falhas e reprovar cedo, não para aprovar.")
_N = NormalDist()


def poder(sharpe_anual: float, dias: int, alfa: float) -> float:
    """Poder do teste unilateral de Sharpe > 0 com retornos diários i.i.d. normais (premissas no protocolo): 1 - Phi(z_(1-alfa) - S*sqrt(T))."""
    return float(1 - _N.cdf(_N.inv_cdf(1 - alfa) - sharpe_anual * math.sqrt(dias / 365)))


def sharpe_minimo_detectavel(dias: int, alfa: float, poder_alvo: float = 0.8) -> float:
    return float((_N.inv_cdf(1 - alfa) + _N.inv_cdf(poder_alvo)) / math.sqrt(dias / 365))


def carregar(caminho) -> dict:
    recs = CO._ler(caminho)
    CO._estado(recs)                                           # levanta ErroCadeia se adulterado
    por = {s: sorted((r for r in recs if r["symbol"] == s), key=lambda r: r["open_time"]) for s in CO.SIMBOLOS}
    n = min(len(v) for v in por.values())
    d = {}
    for s, v in por.items():
        v = v[:n]
        d[s] = {k: np.array([r[c] for r in v], float) for k, c in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}
        d[s]["t"] = np.array([r["open_time"] for r in v], np.int64)
    assert n == 0 or np.array_equal(d["BTCUSDT"]["t"], d["ETHUSDT"]["t"])
    return d


def _fatia(d, n):
    return {s: {k: v[:n] for k, v in x.items()} for s, x in d.items()}


def _alvos(d):
    cb, ce, vb, ve, t = d["BTCUSDT"]["c"], d["ETHUSDT"]["c"], d["BTCUSDT"]["v"], d["ETHUSDT"]["v"], d["BTCUSDT"]["t"]
    a = AQUECIMENTO
    return {"H-LF1": np.stack([E.alvo_lf1(cb), E.alvo_lf1(ce)], 1)[a:], "H-LF2": np.stack([E.alvo_lf2(cb), E.alvo_lf2(ce)], 1)[a:],
            "H-LF3": E.alvo_lf3(E.escolha_lf3(t, cb, ce))[a:], "M5-2": np.stack([S.alvo_m52(cb, vb), S.alvo_m52(ce, ve)], 1)[a:],
            "M5-3": np.stack([S.alvo_m53(cb), S.alvo_m53(ce)], 1)[a:]}


def _rodar(nome, alvos, O, C, lado):
    if nome == "H-LF3":
        return M.simular(O, C, alvos[nome], AN.CAPITAL, lado)
    return E.bolsos(O, C, alvos[nome], AN.CAPITAL, lado, banda=E.BANDA_LF2 if nome == "H-LF2" else None)


def _ponto(d, k, n_controle, B):
    sub = _fatia(d, AQUECIMENTO + k + 1)
    t = sub["BTCUSDT"]["t"][AQUECIMENTO:]
    O = np.stack([sub[s]["o"][AQUECIMENTO:] for s in CO.SIMBOLOS], 1)
    C = np.stack([sub[s]["c"][AQUECIMENTO:] for s in CO.SIMBOLOS], 1)
    alvos = _alvos(sub)
    n = len(t)
    assert n == k + 1
    res = {c: {nome: _rodar(nome, alvos, O, C, lado) for nome in ESTRATEGIAS} for c, lado in M.CENARIOS.items() if c in ("oficial", "estresse")}
    of = res["oficial"]
    bench = {"caixa": E.caixa(n, AN.CAPITAL), "bh_50_50": E.bh(O, C, AN.CAPITAL, M.CENARIOS["oficial"])}
    idx = ES.indices_bootstrap(n - 1, B, seed=SEMENTE)
    rng = np.random.default_rng(SEMENTE)
    out = {}
    for nome in ESTRATEGIAS:
        eq_b = E.bh(O, C, AN.CAPITAL, M.CENARIOS["oficial"], pesos=(AN.exposicao_media(of[nome]) / 2,) * 2)
        rs, rb = AN.retornos(of[nome]), AN.retornos(eq_b)
        m = AN.metricas(of[nome], t, "oficial")
        ic_b = ES.resumo_ic(ES.boot_media(rs - rb, idx), (rs - rb).mean())
        ic_c = ES.resumo_ic(ES.boot_media(rs, idx), rs.mean())
        try:
            c = AN.controle_giro("lf3" if nome == "H-LF3" else nome, of[nome], {"lf3": alvos["H-LF3"]}, O, C, M.CENARIOS["oficial"], n_controle, rng)
        except (AssertionError, ValueError):
            c = None
        ctrl = None if c is None else {"percentil_da_estrategia": float((c < m["retorno_liquido_pct"]).mean()), "n": n_controle}
        precoce = k >= 60 and ic_c["ic95"][1] < 0
        out[nome] = {"retorno_liquido_pct": m["retorno_liquido_pct"], "retorno_estresse_pct": 100 * (res["estresse"][nome]["equity"][-1] / AN.CAPITAL - 1),
                     "queda_maxima_pct": m["queda_maxima_pct"], "operacoes": m["operacoes"], "custos_totais_usd": m["custos_totais_usd"], "exposicao_media_pct": m["exposicao_media_pct"],
                     "retorno_bh_exposicao_equivalente_pct": 100 * (eq_b["equity"][-1] / AN.CAPITAL - 1),
                     "ic95_dif_retorno_diario_vs_bh_equiv": ic_b["ic95"], "ic95_retorno_diario_vs_caixa": ic_c["ic95"], "controle_aleatorio_giro": ctrl,
                     "alerta_risco_queda_acima_de_30pct": bool(m["queda_maxima_pct"] < LIMITE_QUEDA_PCT),
                     "poder_aproximado_sharpe_1": poder(1.0, k, ALFA_FAMILIA / HOLM),
                     "veredito": "SINAL DE REPROVAÇÃO PRECOCE" if precoce else "INCONCLUSIVO (ponto de acompanhamento; amostra insuficiente)"}
    return {"estado": "calculado", "dias_de_simulacao": k, "janela": [str(AN._datas(t[:1])[0].date()), str(AN._datas(t[-1:])[0].date())], "advertencia": ADVERTENCIA,
            "estrategias": out,
            "benchmarks": {nome: {"retorno_liquido_pct": AN.metricas(r, t, "oficial")["retorno_liquido_pct"], "queda_maxima_pct": AN.metricas(r, t, "oficial")["queda_maxima_pct"]} for nome, r in bench.items()},
            "custos": "oficial: taxa 0,10% (observada, tabela pública) + slippage 0,05% (estimado) por lado; estresse: 0,15% + 0,20%"}


def avaliar(caminho, agora_ms=None, n_controle=1000, B=ES.B) -> dict:
    SP.verificar_congelamento()          # recusa se o protocolo ou o código congelado mudou
    d = carregar(caminho)
    n = len(d["BTCUSDT"]["t"])
    disp = max(0, n - AQUECIMENTO - 1)
    pontos = {}
    for k in PONTOS:
        if disp < k:
            pontos[str(k)] = {"estado": "dados insuficientes", "dias_de_simulacao_exigidos": k, "dias_de_simulacao_disponiveis": disp, "candles_exigidos": AQUECIMENTO + k + 1,
                              "advertencia": ADVERTENCIA}
        else:
            pontos[str(k)] = _ponto(d, k, n_controle, B)
    conf = {"estado": "não atingido" if disp < CONFIRMATORIO_DIAS else "elegível (aplicar os critérios confirmatórios do protocolo; cálculo não automatizado nesta versão)",
            "dias_minimos": CONFIRMATORIO_DIAS, "dias_de_simulacao_disponiveis": disp}
    return {"arquivo_candles_por_simbolo": n, "dias_de_simulacao_disponiveis": disp, "aquecimento_dias": AQUECIMENTO, "pontos": pontos, "confirmatorio": conf,
            "m5_4": "NÃO AVALIADO: exige coleta de funding, fora do coletor prospectivo inicial (o protocolo congela só estratégias com candles)."}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--arquivo", required=True)
    a = ap.parse_args(argv)
    print(json.dumps(avaliar(a.arquivo), ensure_ascii=False, indent=1, sort_keys=True, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
