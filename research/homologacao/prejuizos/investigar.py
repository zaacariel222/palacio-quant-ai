"""Investigação individual dos maiores prejuízos (EXPLORATÓRIA; ver docs/homologacao/INVESTIGACAO_PREJUIZOS.md).
Uso: PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/prejuizos/investigar.py [saida.json]
Lê as 429 operações versionadas e os candles locais (corte < 2026-12-16). Só publica agregados e IDs anonimizados."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dados_locais import H, OPERACOES, ler, ms  # noqa: E402

from palacio.homologacao import nao_operar as NO  # noqa: E402

N_PIORES = 20
SEMENTE = 20261221
SORTEIOS = 2000
FIM_TREINO_MS = ms("2026-01-01T00:00")     # entradas < isto = treino
ALFA = 0.05 / 8
STOP_PCT = 3.0


def carregar():
    d = json.loads(OPERACOES.read_text("utf-8"))
    ops = sorted(d["operacoes"], key=lambda o: (o["entrada"], o["ativo"]))
    velas = {a: ler(a) for a in ("BTCUSDT", "ETHUSDT")}
    idx = {a: {v[0]: i for i, v in enumerate(velas[a])} for a in velas}
    for k, o in enumerate(ops):
        o["id"] = f"op_{k:03d}"
        o["t_ent"], o["t_sai"] = ms(o["entrada"]), ms(o["saida"])
        o["i_ent"] = idx[o["ativo"]][o["t_ent"]]
        o["i_sai"] = idx[o["ativo"]][o["t_sai"]]
        o["nocional"] = o["preco_ref_entrada"] * o["quantidade"]
    return ops, velas


def contexto(ops, o):
    """Estado conhecido na entrada: últimas operações ENCERRADAS (saida <= T) e posições abertas no outro ativo."""
    T = o["t_ent"]
    enc = sorted((x for x in ops if x["t_sai"] <= T), key=lambda x: (x["t_sai"], x["id"]))
    ultimos = [x["resultado_liquido"] for x in enc[-5:]]
    outras = sum(1 for x in ops if x["ativo"] != o["ativo"] and x["t_ent"] < T < x["t_sai"])
    return ultimos, outras


def enriquecer(ops, velas):
    ok_preco = 0
    for o in ops:
        f = NO.features_pit(velas[o["ativo"]], ate=o["i_ent"])
        ok_preco += abs(f["close"] / o["preco_ref_entrada"] - 1) < 1e-4       # fechamento da vela anterior = preço de referência
        ultimos, outras = contexto(ops, o)
        o["f"] = f
        o["perdas_seguidas_previas"] = next((i for i, x in enumerate(reversed(ultimos)) if x >= 0), len(ultimos))
        o["flags"] = {}
        for nome in NO.CRITERIOS:
            ok, m = NO.criterio(nome, f, ultimos, outras)
            o["flags"][nome] = (not ok)
    return ok_preco


def stop_info(o, velas):
    """Diagnóstico ex post do MECANISMO do stop (não é filtro): quando o fechamento cruzou -3% e quando a saída ocorreu."""
    v = velas[o["ativo"]]
    ref = o["preco_ref_entrada"]
    nivel = ref * (1 - STOP_PCT / 100)
    primeira = next((j for j in range(o["i_ent"], o["i_sai"] + 1) if v[j][4] <= nivel), None)
    return {"bruto_pct": round(100 * o["resultado_bruto"] / o["nocional"], 2),
            "primeira_vela_abaixo_do_stop_h_apos_entrada": None if primeira is None else primeira - o["i_ent"] + 1,
            "duracao_h": o["duracao_h"]}


def efeito(ops_sel, mask):
    b = [o for o, m in zip(ops_sel, mask) if m]
    pnl = [o["resultado_liquido"] for o in b]
    return {"n_bloqueadas": len(b), "perdas_evitadas_usd": round(-sum(p for p in pnl if p < 0), 2),
            "ganhos_eliminados_usd": round(sum(p for p in pnl if p > 0), 2),
            "n_ganhadoras_bloqueadas": sum(p > 0 for p in pnl), "efeito_liquido_usd": round(-sum(pnl), 2)}


def p_permutacao(ops_sel, mask, rng):
    pnl = np.array([o["resultado_liquido"] for o in ops_sel])
    k = int(sum(mask))
    if k == 0:
        return None, None
    obs = -pnl[np.array(mask)].sum()
    sim = np.array([-pnl[rng.choice(len(pnl), k, replace=False)].sum() for _ in range(SORTEIOS)])
    return float((np.sum(sim >= obs) + 1) / (SORTEIOS + 1)), float(sim.mean())


def hipergeo_cauda(N, K, n, x):
    """P(X >= x): N operações, K marcadas, n piores sorteadas."""
    return sum(math.comb(K, i) * math.comb(N - K, n - i) for i in range(x, min(K, n) + 1)) / math.comb(N, n)


def main(saida: Path):
    ops, velas = carregar()
    ok_preco = enriquecer(ops, velas)
    assert len(ops) == 429
    pior = sorted(ops, key=lambda o: (o["resultado_liquido"], o["t_ent"]))[:N_PIORES]
    ids_piores = {o["id"] for o in pior}
    tr = [o for o in ops if o["t_ent"] < FIM_TREINO_MS]
    te = [o for o in ops if o["t_ent"] >= FIM_TREINO_MS]
    rng = np.random.default_rng(SEMENTE)
    res = {"rotulo": "EXPLORATORIA; janela ja examinada; nao confirma hipotese",
           "n_operacoes": len(ops), "n_treino": len(tr), "n_teste": len(te),
           "conferencia_preco_referencia_igual_fechamento_anterior": f"{ok_preco}/{len(ops)}",
           "liquido_total_usd": round(sum(o["resultado_liquido"] for o in ops), 2),
           "liquido_treino_usd": round(sum(o["resultado_liquido"] for o in tr), 2),
           "liquido_teste_usd": round(sum(o["resultado_liquido"] for o in te), 2),
           "criterio_piores": "20 menores resultado_liquido (US$)", "n_filtros_testados": len(NO.CRITERIOS), "alfa_bonferroni": ALFA}
    # --- as 20 piores
    soma_piores = sum(o["resultado_liquido"] for o in pior)
    tabela = []
    for o in pior:
        f = o["f"]
        tabela.append({"id": o["id"], "ativo": o["ativo"], "mes_entrada": o["entrada"][:7], "hora_utc": f["hora_utc"],
                       "motivo_saida": o["motivo_saida"][:24], "duracao_h": o["duracao_h"], "liquido_usd": round(o["resultado_liquido"], 2),
                       "custos_usd": round(o["resultado_bruto"] - o["resultado_liquido"], 2),
                       "bruto_pct": round(100 * o["resultado_bruto"] / o["nocional"], 2),
                       "adx14": None if f["adx14"] is None else round(f["adx14"], 1), "atr_pct": round(f["atr_pct"], 3),
                       "rank_vol": None if f["rank_vol"] is None else round(f["rank_vol"], 2),
                       "vol_ratio_24h": None if f["vol_ratio_24h"] is None else round(f["vol_ratio_24h"], 2),
                       "close_acima_sma50": f["close"] > f["sma50"], "ret_24h_pct": round(f["ret_24h_pct"], 2),
                       "perdas_seguidas_previas": o["perdas_seguidas_previas"], "regime_30d_producao": o["regime_30d"],
                       "filtros_acionados": [k for k, v in o["flags"].items() if v], "stop": stop_info(o, velas)})
    res["piores_20"] = tabela
    res["piores_20_resumo"] = {
        "soma_liquido_usd": round(soma_piores, 2), "pct_da_perda_total": round(100 * soma_piores / res["liquido_total_usd"], 1),
        "por_motivo_saida": {m: sum(1 for o in pior if o["motivo_saida"].startswith(m)) for m in ("stop", "alvo", "TREND")},
        "por_ativo": {a: sum(1 for o in pior if o["ativo"] == a) for a in ("BTCUSDT", "ETHUSDT")},
        "custos_pct_do_prejuizo_bruto_das_20": round(100 * sum(o["resultado_bruto"] - o["resultado_liquido"] for o in pior) / -soma_piores, 1),
        "mediana_duracao_h": float(np.median([o["duracao_h"] for o in pior]))}
    stops = [o for o in ops if o["motivo_saida"] == "stop"]
    exc = [100 * o["resultado_bruto"] / o["nocional"] for o in stops]
    res["mecanismo_stop_46"] = {"n": len(stops), "bruto_pct_mediano": round(float(np.median(exc)), 2),
                                "bruto_pct_pior": round(min(exc), 2), "n_com_perda_bruta_maior_que_4pct": sum(x < -4 for x in exc),
                                "nota": "stop configurado em 3% do custo; perdas brutas maiores indicam saida tardia/gap (checagem so no ciclo horario)"}
    # --- filtros
    filtros = {}
    for nome in NO.CRITERIOS:
        mk = lambda sel: [o["flags"][nome] for o in sel]
        n_flag_piores = sum(o["flags"][nome] for o in pior)
        K = sum(o["flags"][nome] for o in ops)
        pt, mt = p_permutacao(tr, mk(tr), rng)
        pe, me = p_permutacao(te, mk(te), rng)
        filtros[nome] = {
            "taxa_base_pct": round(100 * K / len(ops), 1), "piores20_acionados": n_flag_piores,
            "p_hipergeometrico_piores20": round(hipergeo_cauda(len(ops), K, N_PIORES, n_flag_piores), 4),
            "todas": efeito(ops, mk(ops)), "treino": {**efeito(tr, mk(tr)), "p_vs_bloqueio_aleatorio": pt, "efeito_medio_aleatorio_usd": None if mt is None else round(mt, 2)},
            "teste": {**efeito(te, mk(te)), "p_vs_bloqueio_aleatorio": pe, "efeito_medio_aleatorio_usd": None if me is None else round(me, 2)}}
        a = filtros[nome]
        a["aprovado"] = bool(a["treino"]["efeito_liquido_usd"] > 0 and a["teste"]["efeito_liquido_usd"] > 0 and pe is not None and pe < ALFA)
        a["liquido_com_filtro_todas_usd"] = round(res["liquido_total_usd"] + a["todas"]["efeito_liquido_usd"], 2)
    # conjunto (nao_operar.avaliar com os 8 critérios): DESCRITIVO, não é um 9º teste de aprovação
    mk_u = lambda sel: [any(o["flags"].values()) for o in sel]
    pt, _ = p_permutacao(tr, mk_u(tr), rng)
    pe, _ = p_permutacao(te, mk_u(te), rng)
    conj = {"todas": efeito(ops, mk_u(ops)), "treino": {**efeito(tr, mk_u(tr)), "p_vs_bloqueio_aleatorio": pt},
            "teste": {**efeito(te, mk_u(te)), "p_vs_bloqueio_aleatorio": pe},
            "piores20_acionados": sum(any(o["flags"].values()) for o in pior), "descritivo": True}
    conj["operacoes_que_restam"] = len(ops) - conj["todas"]["n_bloqueadas"]
    conj["liquido_das_que_restam_usd"] = round(res["liquido_total_usd"] + conj["todas"]["efeito_liquido_usd"], 2)
    res["conjunto_todos_os_criterios"] = conj
    res["filtros"] = filtros
    res["filtros_aprovados"] = [k for k, v in filtros.items() if v["aprovado"]]
    # --- causas agregadas (descritivo)
    pior_custo = sum(o["resultado_bruto"] - o["resultado_liquido"] for o in ops)
    res["causa_principal"] = {"custos_totais_usd": round(pior_custo, 2), "bruto_total_usd": round(sum(o["resultado_bruto"] for o in ops), 2),
                              "n_ops_bruto_positivo_mas_liquido_negativo": sum(o["resultado_bruto"] > 0 > o["resultado_liquido"] for o in ops)}
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: res[k] for k in ("conferencia_preco_referencia_igual_fechamento_anterior", "n_treino", "n_teste", "liquido_treino_usd", "liquido_teste_usd", "piores_20_resumo", "mecanismo_stop_46", "filtros_aprovados", "causa_principal")}, ensure_ascii=False, indent=1))
    for k, v in filtros.items():
        print(k, v["taxa_base_pct"], v["piores20_acionados"], v["p_hipergeometrico_piores20"], "|todas", v["todas"], "|treino", v["treino"]["efeito_liquido_usd"], v["treino"]["p_vs_bloqueio_aleatorio"], "|teste", v["teste"]["efeito_liquido_usd"], v["teste"]["p_vs_bloqueio_aleatorio"], v["aprovado"])


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / "docs/homologacao/dados/investigacao_prejuizos.json")
