"""Analise 168 / perdedoras x vencedoras / replay causal. Uso: python -I mv_analise.py <zips> <ops.json> <saida_dir>"""
import hashlib, json, os, random, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mv_core as C

AQUI = os.path.dirname(os.path.abspath(__file__))


def quantis(xs, qs=(5, 25, 50, 75)):
    xs = sorted(xs)
    out = []
    for q in qs:
        k = (len(xs) - 1) * q / 100
        i = int(k)
        j = min(i + 1, len(xs) - 1)
        out.append(round(xs[i] + (xs[j] - xs[i]) * (k - i), 3))
    return out


def replay(op, h, v, regra):
    """devolve (liquido_regra, disparou, indice_t)"""
    ref_e, q = op["preco_ref_entrada"], op["quantidade"]
    pe = C.preco_equilibrio(ref_e)
    fee_in = C.taxa_entrada(q, ref_e)
    armado = False
    for t in range(len(v) - 1):  # t+1 precisa existir dentro da posicao
        c = v[t][3]
        gatilho = False
        if regra == "R3":
            gatilho = c >= pe
        elif armado and c < pe:
            gatilho = True
        if not armado:
            if regra == "R1" and c >= pe:
                armado = True
            if regra == "R2" and c >= ref_e * 1.01:
                armado = True
        if gatilho:
            px = v[t + 1][0]
            return C.liquido(q, ref_e, px, fee_in), True, t
    return op["resultado_liquido"], False, None


def main(zips, ops_json, saida):
    regras_hash = hashlib.sha256(open(os.path.join(AQUI, "mv_regras.json"), "rb").read()).hexdigest()
    velas = C.carregar_zips(zips)
    ops = json.load(open(ops_json, encoding="utf-8"))
    ops = ops if isinstance(ops, list) else next(v for v in ops.values() if isinstance(v, list) and len(v) > 100)
    D = []
    for i, op in enumerate(ops, 1):
        r, jv = C.analisar(op, velas)
        r["id"] = i
        D.append((op, r, jv))
    assert all(r["completo"] for _, r, _ in D)
    liq = [op["resultado_liquido"] for op, _, _ in D]
    ganha = [x > 0 for x in liq]
    out = {"regras_sha256": regras_hash, "n": len(D), "venc": sum(ganha), "perd": sum(1 for x in liq if x < 0), "liquido_total": round(sum(liq), 4)}
    out["max_dif_liquido_recomputado"] = max(abs(r["liq_registrado"] - r["liq_recomputado"]) for _, r, _ in D)
    # conferencias de definicao
    out["entrada_igual_abertura_1a_vela"] = sum(1 for op, r, _ in D if abs(r["abertura_1a_vela"] - op["preco_ref_entrada"]) < 0.0051)
    out["saida_igual_close_ultima_vela"] = sum(1 for op, r, _ in D if abs(r["close_ult_vela"] - op["preco_ref_saida"]) < 0.0051)
    out["saida_TREND_total"] = sum(1 for op, _, _ in D if op["motivo_saida"] != "alvo" and op["motivo_saida"] != "stop")
    out["motivos"] = {m: sum(1 for op, _, _ in D if op["motivo_saida"] == m) for m in sorted({op["motivo_saida"] for op, _, _ in D})}
    # 167/168
    L = [(op, r) for op, r, _ in D if op["resultado_liquido"] < 0]
    W = [(op, r) for op, r, _ in D if op["resultado_liquido"] > 0]
    var = {}
    for k in ("fech_acima_pe", "fech_acima_pe_estrito", "fech_acima_pe_sem_ult", "high_acima_pe", "fech_acima_entrada"):
        var[k] = {"perdedoras": sum(r[k] for _, r in L), "vencedoras": sum(r[k] for _, r in W)}
    out["variantes_168"] = var
    base = [(op, r) for op, r in L if r["fech_acima_pe"]]
    out["perdedoras_com_fech_acima_pe"] = len(base)
    out["perdedoras_com_fech_acima_pe_por_motivo"] = {m: sum(1 for op, _ in base if op["motivo_saida"] == m) for m in sorted({op["motivo_saida"] for op, _ in base})}
    out["perdedoras_incl_ops_428_429"] = [(op["entrada"], op["resultado_liquido"], r["fech_acima_pe"]) for op, r in L if op["entrada"] >= "2026-12-12"]
    out["perdedoras_com_fech_acima_pe_soma_liquido"] = round(sum(op["resultado_liquido"] for op, _ in base), 2)
    out["perdedoras_soma_liquido"] = round(sum(op["resultado_liquido"] for op, _ in L), 2)
    out["vencedoras_soma_liquido"] = round(sum(op["resultado_liquido"] for op, _ in W), 2)
    # MAE comparativo
    out["mae_quantis_5_25_50_75"] = {"venc": quantis([r["mae_pct"] for _, r in W]), "perd": quantis([r["mae_pct"] for _, r in L])}
    out["mae_le_menos1pct"] = {"venc": sum(r["mae_pct"] <= -1 for _, r in W), "perd": sum(r["mae_pct"] <= -1 for _, r in L)}
    out["mfe_mediana"] = {"venc": round(st.median([r["mfe_pct"] for _, r in W]), 3), "perd": round(st.median([r["mfe_pct"] for _, r in L]), 3)}
    out["perd_mfe_ge_0_3"] = sum(r["mfe_pct"] >= 0.3 for _, r in L)
    top = sorted(W, key=lambda x: -x[0]["resultado_liquido"])[:10]
    out["top10_venc_mae"] = [round(r["mae_pct"], 2) for _, r in top]
    # replay
    rng = random.Random(20261222)
    out["replay"] = {}
    for regra in ("R1", "R2", "R3"):
        efe = []
        for op, r, (h, v) in D:
            nl, disp, t = replay(op, h, v, regra)
            efe.append((nl - op["resultado_liquido"], disp, op["resultado_liquido"]))
        tot = sum(e for e, _, _ in efe)
        n = len(efe)
        bs = sorted(sum(efe[rng.randrange(n)][0] for _ in range(n)) for _ in range(10000))
        disp = [(e, o) for e, d, o in efe if d]
        pw = [(e, o) for e, o in disp if o < 0]
        vw = [(e, o) for e, o in disp if o > 0]
        topidx = {id(x) for x in top}
        top_cortadas = 0
        top_antes = top_depois = 0
        for (op, r, (h, v)) in D:
            pass
        ids_top = {r["id"] for _, r in top}
        for (op, r, (h, v)), (e, d, o) in zip(D, efe):
            if r["id"] in ids_top:
                top_antes += o
                top_depois += o + e
                top_cortadas += 1 if d else 0
        out["replay"][regra] = {
            "acionada": len(disp), "efeito_total": round(tot, 2), "ic95": [round(bs[249], 1), round(bs[9749], 1)],
            "p_soma_le_0": round(sum(1 for b in bs if b <= 0) / 10000, 3),
            "perd_melhoradas": sum(1 for e, _ in pw if e > 0), "perd_pioradas": sum(1 for e, _ in pw if e < 0), "ganho_perd": round(sum(e for e, _ in pw), 1),
            "venc_cortadas": sum(1 for e, _ in vw if e < 0), "venc_perda_de_ganho": round(sum(e for e, _ in vw), 1),
            "venc_acionadas": len(vw), "top10_antes": round(top_antes, 1), "top10_depois": round(top_depois, 1), "top10_acionadas": top_cortadas,
            "efeito_total_sem_ops_428_429": round(sum(e for (op, r, _), (e, _, _) in zip(D, efe) if op["entrada"] < "2026-12-12"), 2),
        }
    json.dump(out, open(os.path.join(saida, "mv_analise.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
