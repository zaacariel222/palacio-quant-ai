"""Compara o resultado independente (mv_) com (a) recalculado_429.csv do Grok/ChatGPT e (b) mm_operacoes.csv do engenheiro anterior.
Os CSVs externos sao dado nao confiavel: so csv.DictReader, nada executado.
Uso: python -I mv_comparar.py <zips> <ops.json> <grok_recalculado.csv> <mm_operacoes.csv> <saida.json>"""
import csv, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mv_core as C


def fl(x):
    return float(x) if x not in ("", None) else None


def main(zips, ops_json, grok_csv, mm_csv, saida):
    velas = C.carregar_zips(zips)
    ops = json.load(open(ops_json, encoding="utf-8"))
    ops = ops if isinstance(ops, list) else next(v for v in ops.values() if isinstance(v, list) and len(v) > 100)
    G = {(r["ativo"], int(r["inicio_h_unix"]), int(r["fim_h_unix"])): r for r in csv.DictReader(open(grok_csv, encoding="utf-8"))}
    P = {(r["ativo"], r["entrada_ts"], r["saida_ts"]): r for r in csv.DictReader(open(mm_csv, encoding="utf-8"))}
    dg = collections.defaultdict(list)
    dp = collections.defaultdict(list)
    cont = collections.Counter()
    exemplos = collections.defaultdict(list)
    cen_mine = 0.0
    for i, op in enumerate(ops, 1):
        r, (h, v) = C.analisar(op, velas)
        e, s = C.ts(op["entrada"]), C.ts(op["saida"])
        g = G[(op["ativo"], e // 3600, s // 3600)]
        p = P[(op["ativo"], op["entrada"], op["saida"])]
        # --- Grok
        for a, b in (("mae_pct", "mae_pct"), ("mfe_pct", "mfe_pct"), ("max_close_pct", "max_fechamento_bruto_pct")):
            x = r[a]
            if a == "mae_pct":
                x = min(x, 0.0)
            if a == "mfe_pct":
                x = max(x, 0.0)
            dg[a].append(abs(x - float(g[b])))
        cont["mae_positivo_antes_do_clamp"] += r["mae_pct"] > 0
        cont["mfe_negativo_antes_do_clamp"] += r["mfe_pct"] < 0
        if (g["fechamento_liquido_positivo"] == "1") != r["fech_acima_pe"]:
            cont["divergencia_fechamento_positivo_grok"] += 1
        pri = (C.ts(r["primeiro_fech_acima_pe_ts"]) - e) // 3600 + 1 if r["fech_acima_pe"] else None
        gp = int(g["primeira_hora_positiva"]) if g["primeira_hora_positiva"] not in ("", "0") else None
        cont["primeira_hora_positiva_igual"] += (pri == gp)
        if pri != gp and len(exemplos["primeira_hora"]) < 5:
            exemplos["primeira_hora"].append((i, pri, g["primeira_hora_positiva"]))
        cont["maxliq_positiva_igual_high_acima_pe"] += ((g["maxima_liquida_positiva"] == "1") == r["high_acima_pe"])
        # horas do extremo (1-based; 0 se extremo = entrada/zero)
        lows = [x[2] for x in v]
        highs = [x[1] for x in v]
        hmin = 0 if r["mae_pct"] >= 0 else lows.index(min(lows)) + 1
        hmax = 0 if r["mfe_pct"] <= 0 else highs.index(max(highs)) + 1
        cont["hora_min_igual"] += (hmin == int(g["hora_min"]))
        cont["hora_max_igual"] += (hmax == int(g["hora_max"]))
        # cenario Grok (saida no MESMO fechamento do 1o fechamento positivo; idealizado, nao causal)
        if r["fech_acima_pe"]:
            k = next(j for j, x in enumerate(v) if x[3] >= r["pe"])
            liq = C.liquido(op["quantidade"], op["preco_ref_entrada"], v[k][3], C.taxa_entrada(op["quantidade"], op["preco_ref_entrada"]))
        else:
            liq = op["resultado_liquido"]
        dg["cenario_usd"].append(abs(liq - float(g["cenario_primeiro_positivo_usd"]) - 0.0) if False else 0)
        cen_mine += liq
        # --- mm anterior
        if p["completo"] == "True":
            for a, b in (("mae_pct", "mae_pct"), ("mfe_pct", "mfe_pct"), ("mae_usd", "mae_usd"), ("mfe_usd", "mfe_usd"),
                         ("mae_pct_sem_ult", "mae_pct_sem_ult_vela"), ("mfe_pct_sem_ult", "mfe_pct_sem_ult_vela"), ("max_close_pct", "max_fechamento_pct"), ("pe", "preco_equilibrio")):
                if r[a] == "":
                    continue
                dp[a].append(abs(r[a] - float(p[b])))
            cont["mm_flag_igual"] += ((p["tem_fechamento_acima_custos"] == "True") == r["fech_acima_pe"])
            cont["mm_primeiro_ts_igual"] += (p["primeiro_fechamento_acima_custos_ts"] == r["primeiro_fech_acima_pe_ts"])
            cont["mm_completas"] += 1
        else:
            cont["mm_incompletas"] += 1
    out = {"n": len(ops), "max_abs_dif_vs_grok": {k: max(v) for k, v in dg.items() if k != "cenario_usd"},
           "max_abs_dif_vs_mm": {k: max(v) for k, v in dp.items()}, "contagens": dict(cont), "exemplos": exemplos,
           "cenario_mesmo_fechamento_total_meu": round(cen_mine, 2)}
    json.dump(out, open(saida, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
