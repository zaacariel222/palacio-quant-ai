"""Anatomia das vencedoras e conferencia de afirmacoes (modulo an_). EXPLORATORIO: as 429 operacoes ja foram examinadas
repetidamente; toda descoberta aqui e exploratoria e nao e validacao. Simulacao apenas. Reusa mv_core/mv_analise (mesmo repo) para velas e regras R1/R2/R3
(mv_regras.json, sem alteracao). Nao executa verificar_429.py do gestor."""
import csv, datetime as dt, os, random, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
MV = os.path.join(AQUI, "..", "mae_mfe_vision")
sys.path.insert(0, MV)
import mv_core as C  # noqa: E402
import mv_analise as A  # noqa: E402

CAMPOS = ["id", "ativo", "entrada", "saida", "motivo", "liq", "bruto", "ref", "pe", "n_velas", "low_pct", "high_pct", "high_hora", "mae_ate_mfe_pct",
          "max_close_pct", "min_close_pct", "fech_acima_pe", "fech_abaixo_pe_apos_cobrir", "fech_abaixo_pe_qualquer", "max_high_ge_pe", "max_high_gt_pe",
          "R1_disp", "R1_efeito", "R2_disp", "R2_efeito", "R3_disp", "R3_efeito"]


def construir_base(ops, velas):
    """Linhas por operacao a partir de velas 1h. Precisao cheia (repr)."""
    rows = []
    for i, op in enumerate(ops, 1):
        r, jv = C.analisar(op, velas)
        assert r["completo"]
        h, v = jv
        ref, pe = op["preco_ref_entrada"], r["pe"]
        lows, highs, closes = [x[2] for x in v], [x[1] for x in v], [x[3] for x in v]
        ih = highs.index(max(highs))
        cobriu = [k for k, c in enumerate(closes) if c >= pe]
        # fechamento < equilibrio depois de ter coberto (excluindo a ultima vela, que e a saida)
        abaixo_apos = bool(cobriu) and any(c < pe for c in closes[cobriu[0] + 1:-1])
        row = {"id": i, "ativo": op["ativo"], "entrada": op["entrada"], "saida": op["saida"], "motivo": op["motivo_saida"],
               "liq": op["resultado_liquido"], "bruto": op["resultado_bruto"], "ref": ref, "pe": pe, "n_velas": len(v),
               "low_pct": min(lows) / ref - 1, "high_pct": max(highs) / ref - 1, "high_hora": ih + 1,
               "mae_ate_mfe_pct": min(lows[: ih + 1]) / ref - 1, "max_close_pct": max(closes) / ref - 1, "min_close_pct": min(closes) / ref - 1,
               "fech_acima_pe": int(bool(cobriu)), "fech_abaixo_pe_apos_cobrir": int(abaixo_apos),
               "fech_abaixo_pe_qualquer": int(any(c < pe for c in closes[:-1])),
               "max_high_ge_pe": int(max(highs) >= pe), "max_high_gt_pe": int(max(highs) > pe)}
        for reg in ("R1", "R2", "R3"):
            nl, disp, _ = A.replay(op, h, v, reg)
            row[reg + "_disp"] = int(disp)
            row[reg + "_efeito"] = nl - op["resultado_liquido"]
        rows.append(row)
    return rows


def salvar_base(rows, caminho):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (repr(r[k]) if isinstance(r[k], float) else r[k]) for k in CAMPOS})


def ler_base(caminho):
    out = []
    with open(caminho, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            q = {}
            for k, v in r.items():
                if k in ("ativo", "entrada", "saida", "motivo"):
                    q[k] = v
                elif k in ("id", "n_velas", "high_hora") or k.endswith("_disp") or k.startswith(("fech_", "max_high")):
                    q[k] = int(v)
                else:
                    q[k] = float(v)
            out.append(q)
    return out


# ---------------------------------------------------------------- afirmacoes
def afirmacoes(rows):
    W = [r for r in rows if r["liq"] > 0]
    L = [r for r in rows if r["liq"] < 0]
    n = lambda g, f: sum(1 for r in g if f(r))  # noqa: E731
    out = {"n": len(rows), "venc": len(W), "perd": len(L), "zero": len(rows) - len(W) - len(L)}
    # (a) excursao adversa em vencedoras: varias definicoes
    out["a_adversa"] = {
        "low_lt_entrada_estrito (MAE<0, janela [entrada,saida))": [n(W, lambda r: r["low_pct"] < 0), n(L, lambda r: r["low_pct"] < 0)],
        "low_le_entrada (MAE<=0)": [n(W, lambda r: r["low_pct"] <= 0), n(L, lambda r: r["low_pct"] <= 0)],
        "MAE<=-0,01%": [n(W, lambda r: r["low_pct"] <= -1e-4), n(L, lambda r: r["low_pct"] <= -1e-4)],
        "MAE<=-1%": [n(W, lambda r: r["low_pct"] <= -0.01), n(L, lambda r: r["low_pct"] <= -0.01)],
        "algum_fechamento_horario_abaixo_da_entrada": [n(W, lambda r: r["min_close_pct"] < 0), n(L, lambda r: r["min_close_pct"] < 0)],
    }
    # (b) maxima acima da entrada
    out["b_maxima"] = {
        "high_gt_entrada_estrito": [n(W, lambda r: r["high_pct"] > 0), n(L, lambda r: r["high_pct"] > 0)],
        "high_ge_entrada": [n(W, lambda r: r["high_pct"] >= 0), n(L, lambda r: r["high_pct"] >= 0)],
        "algum_fechamento_acima_da_entrada": [n(W, lambda r: r["max_close_pct"] > 0), n(L, lambda r: r["max_close_pct"] > 0)],
    }
    # (c) 69 / 61 / 168
    c168 = [r for r in L if r["fech_acima_pe"]]
    c61 = [r for r in L if r["max_high_ge_pe"] and not r["fech_acima_pe"]]
    c69 = [r for r in L if not r["max_high_ge_pe"]]
    out["c_divisao"] = {"nunca_high_ge_pe": len(c69), "high_ge_pe_sem_fechamento": len(c61), "fechamento_ge_pe": len(c168),
                        "com_high_gt_pe_estrito": [n(L, lambda r: not r["max_high_gt_pe"]), n(L, lambda r: r["max_high_gt_pe"] and not r["fech_acima_pe"])],
                        "de_69_com_high_gt_entrada": n(c69, lambda r: r["high_pct"] > 0), "de_69_com_high_eq_entrada": n(c69, lambda r: r["high_pct"] == 0)}
    for nome, g in (("168", c168), ("61", c61), ("69", c69)):
        out["c_divisao"]["motivos_" + nome] = {m: n(g, lambda r, m=m: r["motivo"] == m) for m in sorted({r["motivo"] for r in rows})}
        out["c_divisao"]["liquido_" + nome] = round(sum(r["liq"] for r in g), 2)
    return out


# ---------------------------------------------------------------- concentracao
def gini(xs):
    xs = sorted(xs)
    n, s = len(xs), sum(xs)
    if n == 0 or s == 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs)) / (n * s)


def hhi(xs):
    s = sum(xs)
    return sum((x / s) ** 2 for x in xs) if s else 0.0


def topk_stats(rows, k):
    W = sorted([r for r in rows if r["liq"] > 0], key=lambda r: -r["liq"])
    top = W[:k]
    lucro_w = sum(r["liq"] for r in W)
    tot_liq = sum(r["liq"] for r in rows)
    tot_bruto = sum(r["bruto"] for r in rows)
    s = sum(r["liq"] for r in top)
    sb = sum(r["bruto"] for r in top)
    return {"k": k, "lucro_topk": round(s, 2), "parcela_do_lucro_das_vencedoras": s / lucro_w, "parcela_de_referencia_uniforme": k / len(W),
            "liquido_total_sem_topk": round(tot_liq - s, 2), "bruto_total_sem_topk": round(tot_bruto - sb, 2),
            "razao_lucro_topk_sobre_liquido_total": s / tot_liq, "razao_lucro_topk_sobre_bruto_total": s / tot_bruto,
            "lucro_vencedoras_sem_topk": round(lucro_w - s, 2), "ids": [r["id"] for r in top]}


def semana(entrada):
    d = dt.datetime.strptime(entrada, "%Y-%m-%dT%H:%M").date()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def bootstrap_blocos(rows, ks=(10, 20, 30), reps=10000, seed=20261222, chave=semana):
    """Bootstrap por bloco temporal (semana ISO da entrada): reamostra blocos inteiros com reposicao. Estatisticas por replica."""
    blocos = {}
    for r in rows:
        blocos.setdefault(chave(r["entrada"]), []).append((r["liq"], r["bruto"]))
    B = list(blocos.values())
    rng = random.Random(seed)
    res = {k: {"share": [], "liq_sem_topk": []} for k in ks}
    tots = []
    for _ in range(reps):
        amostra = []
        for _ in range(len(B)):
            amostra += B[rng.randrange(len(B))]
        liq = [a for a, _ in amostra]
        pos = sorted((x for x in liq if x > 0), reverse=True)
        lw, tot = sum(pos), sum(liq)
        tots.append(tot)
        for k in ks:
            s = sum(pos[:k])
            res[k]["share"].append(s / lw if lw else 0.0)
            res[k]["liq_sem_topk"].append(tot - s)
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]  # noqa: E731
    out = {"n_blocos": len(B), "reps": reps, "seed": seed, "liquido_total_ic95": [round(q(tots, .025), 1), round(q(tots, .975), 1)]}
    for k in ks:
        sh, ls = res[k]["share"], res[k]["liq_sem_topk"]
        out[f"top{k}"] = {"share_ic95": [round(q(sh, .025), 4), round(q(sh, .975), 4)], "liquido_sem_topk_ic95": [round(q(ls, .025), 1), round(q(ls, .975), 1)],
                          "p_liquido_total_gt0": sum(1 for t in tots if t > 0) / reps}
    return out


def mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def anatomia(rows, k):
    W = sorted([r for r in rows if r["liq"] > 0], key=lambda r: -r["liq"])[:k]
    d = {"k": k}
    d["mae_pct_mediana"] = round(100 * mediana([r["low_pct"] for r in W]), 3)
    d["mae_pct_pior"] = round(100 * min(r["low_pct"] for r in W), 3)
    d["mae_antes_do_mfe_mediana_pct"] = round(100 * mediana([r["mae_ate_mfe_pct"] for r in W]), 3)
    d["mae_antes_do_mfe_pior_pct"] = round(100 * min(r["mae_ate_mfe_pct"] for r in W), 3)
    d["mfe_pct_mediana"] = round(100 * mediana([r["high_pct"] for r in W]), 3)
    d["hora_do_mfe_mediana"] = mediana([r["high_hora"] for r in W])
    d["duracao_h_mediana"] = mediana([r["n_velas"] for r in W])
    d["mfe_na_ultima_vela"] = sum(1 for r in W if r["high_hora"] == r["n_velas"])
    d["motivos"] = {m: sum(1 for r in W if r["motivo"] == m) for m in sorted({r["motivo"] for r in W})}
    for reg in ("R1", "R2", "R3"):
        d[reg + "_acionadas"] = sum(r[reg + "_disp"] for r in W)
        d[reg + "_perda_de_ganho"] = round(sum(r[reg + "_efeito"] for r in W), 2)
    d["fechou_abaixo_pe_apos_cobrir"] = sum(r["fech_abaixo_pe_apos_cobrir"] for r in W)
    d["fechou_abaixo_pe_em_qualquer_hora"] = sum(r["fech_abaixo_pe_qualquer"] for r in W)
    d["por_ativo"] = {a: sum(1 for r in W if r["ativo"] == a) for a in sorted({r["ativo"] for r in rows})}
    d["semanas_distintas"] = len({semana(r["entrada"]) for r in W})
    return d
