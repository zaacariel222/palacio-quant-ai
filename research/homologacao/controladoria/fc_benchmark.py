"""Auditoria do benchmark "comprar-e-manter de exposição equivalente" (Controladoria, item 7).

PERGUNTA: o B&H equivalente de baixa_frequencia (bf_analise.py: `E.bh(..., pesos=(exposicao_media(r[h])/2,)*2)`) usa a exposição MÉDIA DE TODO O
PERÍODO da estratégia. Essa média só é conhecida depois de observar o período inteiro: é um benchmark RETROSPECTIVO (serve para decompor o desempenho
depois do fato), não uma alternativa que um investidor pudesse executar em t. Aqui:
  (A) retrospectivo original (sem rebalanceamento)            = o do pré-registro, reproduzido;
  (B) retrospectivo com fração constante REBALANCEADA         = isola o efeito de "não rebalancear" (a fração realizada deriva até ~90%);
  (C) CAUSAL: fração em t = média da exposição da estratégia até t-1 (conhecida), rebalanceada com custo; sem exposição nos primeiros MIN_OBS dias.
Reutiliza simulador/sinais de research/homologacao/baixa_frequencia (importados, não copiados). Dados: PALACIO_DADOS_1D (diários, locais, fora do git;
o leitor existente descarta tudo após 2026-12-14). Sem rede, sem IA, sem custo. Exploratório: histórico inteiro já foi consultado.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
BF = RAIZ / "research/homologacao/baixa_frequencia"
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(BF))
import bf_analise as AN  # noqa: E402
import bf_estatistica as ES  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as BM  # noqa: E402
import fc_metricas as M  # noqa: E402

_s = importlib.util.spec_from_file_location("bf_dados_fc", BF / "dados.py")
DD = importlib.util.module_from_spec(_s)
sys.modules["bf_dados_fc"] = DD
_s.loader.exec_module(DD)

MIN_OBS_EXPO = 30


def fracao_causal(expo_dia: np.ndarray, min_obs: int = MIN_OBS_EXPO) -> np.ndarray:
    """w[d] (d = 0..n-1) = média de expo_dia[1..d-1] (só dias já fechados antes de d); 0 até haver `min_obs` observações. Nunca usa expo_dia[d..]."""
    n = len(expo_dia)
    w = np.zeros(n)
    cs = np.concatenate([[0.0], np.cumsum(expo_dia)])
    for d in range(1, n):
        k = d - 1                                  # observações expo_dia[1..d-1]
        if k >= min_obs:
            w[d] = (cs[d] - cs[1]) / k
    return w


def bh_rebalanceado(C: np.ndarray, w: np.ndarray, lado: float) -> dict:
    """Carteira BTC/ETH 50/50 dentro da fração w[d] (restante em caixa), rebalanceada todo dia para w[d]; custo = lado × giro (|alvo - peso derivado|).
    Retorno do dia d (d>=1) = fechamento d / fechamento d-1; w[d] tem de ser conhecida no fechamento de d-1."""
    n, k = C.shape
    eq, pesos = 1.0, np.zeros(k)
    ret = np.zeros(n - 1)
    custo_total = 0.0
    expo = np.zeros(n)
    for d in range(1, n):
        alvo = np.full(k, w[d] / k)
        giro = float(np.abs(alvo - pesos).sum())
        c = lado * giro
        custo_total += eq * c
        eq0 = eq
        eq *= (1 - c)
        rj = C[d] / C[d - 1] - 1
        g = float((alvo * rj).sum())
        eq *= (1 + g)
        pesos = alvo * (1 + rj) / (1 + g) if (1 + g) > 0 else np.zeros(k)
        ret[d - 1] = eq / eq0 - 1
        expo[d] = pesos.sum()
    return {"ret": ret, "equity_final_rel": eq, "custo_rel": custo_total, "expo_media": float(expo[1:].mean())}


def comparar(forca: np.ndarray, ref: np.ndarray, idx) -> dict:
    d = forca - ref
    a = ES.resumo_ic(ES.boot_media(d, idx), d.mean())
    sh_f, sh_r = M.sharpe(forca, 365), M.sharpe(ref, 365)
    return {"dif_media_diaria_pb": 1e4 * a["observado"], "ic95_pb": [1e4 * a["ic95"][0], 1e4 * a["ic95"][1]], "p_unilateral": a["p_unilateral"],
            "sharpe_estrategia": sh_f, "sharpe_referencia": sh_r,
            "retorno_composto_pct_estrategia": 100 * float(np.prod(1 + forca) - 1), "retorno_composto_pct_referencia": 100 * float(np.prod(1 + ref) - 1)}


def executar(pasta: Path | None = None) -> dict:
    dados = DD.carregar(pasta)
    t, O, C = AN.montar(dados)
    alvos = AN.alvos_completos(dados)
    lado = BM.CENARIOS["oficial"]
    n = len(t)
    anos = np.array([x.year for x in AN._datas(t[1:])])
    idx = ES.indices_bootstrap(n - 1, 2000)           # 2.000 reamostragens (o pré-registro usa 5.000; aqui é auditoria, mesma semente)
    out = {"natureza": "EXPLORATÓRIO (histórico inteiro já consultado); SIMULAÇÃO com candles diários reais locais; não é resultado prospectivo",
           "janela": [DD._data(int(t[0])), DD._data(int(t[-1]))], "n_dias": int(n), "custo_por_lado": lado, "min_obs_exposicao_causal": MIN_OBS_EXPO, "estrategias": {}}
    familia = {}
    for h in AN.HIPOTESES:
        res = AN.rodar(h, alvos, O, C, lado)
        rs = AN.retornos(res)
        familia[h] = rs
        expo = res["exposicao_dia"]
        f_full = AN.exposicao_media(res)
        A = AN.retornos(E.bh(O, C, AN.CAPITAL, lado, pesos=(f_full / 2,) * 2))                       # (A) original retrospectivo
        B = bh_rebalanceado(C, np.full(n, f_full), lado)                                                # (B) retrospectivo rebalanceado
        w = fracao_causal(expo)
        Cc = bh_rebalanceado(C, w, lado)                                                                # (C) causal
        # (C) só vale a partir de quando há fração conhecida: compara estratégia e referência na mesma janela pós-aquecimento
        ini = MIN_OBS_EXPO + 1                                                                         # dias de retorno d >= ini+1 (d=k+1)
        posw = slice(ini, None)
        idx2 = ES.indices_bootstrap(len(rs[posw]), 2000)
        out["estrategias"][h] = {
            "fracao_media_periodo_inteiro_(so_conhecida_ao_final)": f_full,
            "exposicao_realizada_media_B&H_original_(deriva)": AN.exposicao_media({"exposicao_dia": E.bh(O, C, AN.CAPITAL, lado, pesos=(f_full / 2,) * 2)["exposicao_dia"]}),
            "fracao_causal_final": float(w[-1]), "fracao_causal_min_max_pos_aquecimento": [float(w[ini:].min()), float(w[ini:].max())],
            "A_retrospectivo_original": comparar(rs, A, idx),
            "B_retrospectivo_rebalanceado": comparar(rs, B["ret"], idx),
            "C_causal_rebalanceado_janela_completa": comparar(rs, Cc["ret"], idx),
            "C_causal_pos_aquecimento": comparar(rs[posw], Cc["ret"][posw], idx2),
            "exposicao_media_realizada_B": B["expo_media"], "exposicao_media_realizada_C": Cc["expo_media"],
            "exposicao_media_realizada_estrategia": f_full,
            "C_dif_media_diaria_pb_por_ano": {int(a): {"n_dias": int((anos[posw] == a).sum()), "dif_pb": 1e4 * float((rs[posw] - Cc["ret"][posw])[anos[posw] == a].mean())}
                                                              for a in np.unique(anos[posw])},
            "custo_rebalanceamento_C_pct_do_capital_inicial_acumulado": 100 * Cc["custo_rel"],
            "retorno_liquido_estrategia_pct_(reprodução)": 100 * (res["equity"][-1] / AN.CAPITAL - 1),
            "estatistica_motor_unificado": {"sharpe_anual": M.sharpe(rs, 365), "sortino_anual": M.sortino(rs, 365), "psr_vs_0": M.psr(rs),
                                             "dsr_N145": M.dsr(rs, 145), "dsr_N300": M.dsr(rs, 300), "drawdown": M.drawdown(res["equity"]),
                                             "calmar": M.calmar(res["equity"], 365), "ulcer": M.ulcer_index(res["equity"])}}
    familia["sma"] = AN.retornos(AN.rodar("sma", alvos, O, C, lado))
    out["pbo_familia_reduzida_(lf1,lf2,lf3,sma)"] = {"resultado": M.pbo_cscv(np.stack(list(familia.values()), 1), n_blocos=16),
                                                    "aviso": "família de só 4 configurações (de ~145 testes do pré-registro): o PBO real é provavelmente MAIOR; serve para auditoria do método, não para aprovar"}
    return out


def main():
    out = executar()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "benchmark_causal.json"
    dest.write_text(json.dumps(M.para_json(out), ensure_ascii=False, indent=1) + "\n", "utf-8")
    for h, v in out["estrategias"].items():
        print(h, "f=%.3f" % v["fracao_media_periodo_inteiro_(so_conhecida_ao_final)"], "ret=%.0f%%" % v["retorno_liquido_estrategia_pct_(reprodução)"])
        for k in ("A_retrospectivo_original", "B_retrospectivo_rebalanceado", "C_causal_pos_aquecimento"):
            c = v[k]
            print("  ", k, "dif=%.2f pb/dia IC[%.2f;%.2f] p=%.3f | ret ref=%.0f%% sh %.2f vs %.2f" % (c["dif_media_diaria_pb"], *c["ic95_pb"], c["p_unilateral"], c["retorno_composto_pct_referencia"],
                                                                                                    c["sharpe_estrategia"] if M.calculavel(c["sharpe_estrategia"]) else float('nan'), c["sharpe_referencia"] if M.calculavel(c["sharpe_referencia"]) else float('nan')))


if __name__ == "__main__":
    main()
