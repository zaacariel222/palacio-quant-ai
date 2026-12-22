"""Reconciliação de contagens, perdedoras x vencedoras e replay causal de proteção antecipada (3 regras FIXAS, sem otimização).
Uso: PALACIO_DADOS_REAIS=<pasta> python mm_analise.py [saida.json]. Sem rede; nenhuma vela >= 2026-12-16."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mm_core as C  # noqa: E402
import mm_operacoes as O  # noqa: E402

SEED, B = 20261222, 10_000
MAE_GRANDE_PCT = -1.0     # fixo, declarado antes de olhar resultados (descritivo; não é parâmetro de decisão)


def hash_regras():
    return hashlib.sha256(json.dumps(C.REGRAS, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def reconciliar(rows):
    n = len(rows)
    liq = [r["resultado_liquido"] for r in rows]
    return {"operacoes": n, "liquido_>0": sum(x > 0 for x in liq), "liquido_<0": sum(x < 0 for x in liq), "liquido_==0": sum(x == 0 for x in liq),
            "bruto_>0": sum(r["resultado_bruto"] > 0 for r in rows), "completas_com_candles_locais": sum(bool(r["completo"]) for r in rows)}


def ic_bootstrap(d, seed=SEED, b=B):
    rng = np.random.default_rng(seed)
    d = np.asarray(d, float)
    m = d[rng.integers(0, len(d), size=(b, len(d)))].sum(axis=1)
    return {"soma": round(float(d.sum()), 2), "media_por_op": round(float(d.mean()), 4), "ic95_soma": [round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)],
            "p_soma_menor_igual_0": round(float((m <= 0).mean()), 4)}


def replay(rows, jan, regra):
    ops_json = {r["id"]: r for r in rows}
    sai = []
    for r in rows:
        if not r["completo"]:
            continue
        w = jan[r["id"]]
        res = C.replay_protecao(regra, r["preco_entrada"], r["preco_equilibrio"], [v[1] for v in w], [v[4] for v in w])
        antigo = r["resultado_liquido"]
        if res is None:
            novo, cortada, rx = antigo, False, None
        else:
            j, rx = res
            novo = C.liquido(r["quantidade"], r["preco_entrada"], rx)[0]
            cortada = True
        sai.append({"id": r["id"], "res": r["resultado"], "antigo": antigo, "novo": novo, "acionada": cortada, "motivo": r["motivo_saida"]})
    d = np.array([s["novo"] - s["antigo"] for s in sai])
    W = [s for s in sai if s["res"] == "ganhadora"]
    L = [s for s in sai if s["res"] == "perdedora"]
    top = sorted(W, key=lambda s: -s["antigo"])[:10]
    cortW = [s for s in W if s["acionada"] and s["novo"] < s["antigo"] - 1e-9]
    melhL = [s for s in L if s["novo"] > s["antigo"] + 1e-9]
    out = {"regra": regra, "descricao": C.REGRAS[regra]["descricao"], "n_ops": len(sai), "acionada": sum(s["acionada"] for s in sai),
           "liquido_original": round(sum(s["antigo"] for s in sai), 2), "liquido_com_regra": round(sum(s["novo"] for s in sai), 2),
           "efeito_total": ic_bootstrap(d),
           "perdedoras": {"n": len(L), "melhoradas": len(melhL), "viraram_positivas": sum(s["novo"] > 0 for s in L), "piora": sum(s["novo"] < s["antigo"] - 1e-9 for s in L),
                          "efeito_soma": round(sum(s["novo"] - s["antigo"] for s in L), 2)},
           "vencedoras": {"n": len(W), "cortadas_com_perda_de_ganho": len(cortW), "ganho_eliminado_total": round(sum(s["antigo"] - s["novo"] for s in cortW), 2),
                          "viraram_perdedoras": sum(s["novo"] < 0 for s in W), "efeito_soma": round(sum(s["novo"] - s["antigo"] for s in W), 2)},
           "top10_vencedoras": [{"id": s["id"], "antigo": round(s["antigo"], 2), "novo": round(s["novo"], 2), "acionada": s["acionada"]} for s in top],
           "top10_ganho_antigo": round(sum(s["antigo"] for s in top), 2), "top10_ganho_novo": round(sum(s["novo"] for s in top), 2),
           "top10_cortadas": sum(s["acionada"] and s["novo"] < s["antigo"] - 1e-9 for s in top)}
    return out


def analisar(base=None):
    rows, jan, ops = O.linhas(base)
    velas = O.indexar(base)
    out = {"hash_regras_sha256": hash_regras(), "regras": C.REGRAS, "seed_bootstrap": SEED, "reamostras": B,
           "validacao_convencoes": O.validar_convencoes(ops, velas), "contagens": reconciliar(rows)}
    comp = [r for r in rows if r["completo"]]
    L = [r for r in comp if r["resultado"] == "perdedora"]
    W = [r for r in comp if r["resultado"] == "ganhadora"]
    out["incompletas"] = [{"id": r["id"], "saida": r["saida_ts"], "resultado": r["resultado"]} for r in rows if not r["completo"]]
    q = lambda x, p: round(float(np.percentile(x, p)), 3)
    out["perdedoras_vs_vencedoras"] = {
        "perdedoras_completas": len(L), "perdedoras_com_fechamento_horario_acima_custos": sum(r["tem_fechamento_acima_custos"] for r in L),
        "perdedoras_sem": sum(not r["tem_fechamento_acima_custos"] for r in L),
        "perdedoras_por_motivo_com_fechamento_acima": {m: [sum(r["tem_fechamento_acima_custos"] for r in L if r["motivo_saida"] == m), sum(1 for r in L if r["motivo_saida"] == m)] for m in sorted({r["motivo_saida"] for r in L})},
        "vencedoras_completas": len(W), "vencedoras_com_fechamento_acima_custos": sum(r["tem_fechamento_acima_custos"] for r in W),
        "vencedoras_com_MAE<=-1pct": sum(r["mae_pct"] <= MAE_GRANDE_PCT for r in W), "perdedoras_com_MAE<=-1pct": sum(r["mae_pct"] <= MAE_GRANDE_PCT for r in L),
        "vencedoras_com_MAE_pior_que_1ATR": sum(r["mae_pct"] <= -r["atr_pct_entrada"] for r in W),
        "vencedoras_MAE_pct_quantis_5_25_50_75": [q([r["mae_pct"] for r in W], p) for p in (5, 25, 50, 75)],
        "perdedoras_MAE_pct_quantis_5_25_50_75": [q([r["mae_pct"] for r in L], p) for p in (5, 25, 50, 75)],
        "perdedoras_MFE_pct_quantis_25_50_75": [q([r["mfe_pct"] for r in L], p) for p in (25, 50, 75)],
        "vencedoras_MFE_pct_quantis_25_50_75": [q([r["mfe_pct"] for r in W], p) for p in (25, 50, 75)],
        "top10_vencedoras_MAE_pct": [round(r["mae_pct"], 3) for r in sorted(W, key=lambda r: -r["resultado_liquido"])[:10]],
        "perdedoras_MFE_pct_>=_custo_de_ida_e_volta_(0,3pct)": sum(r["mfe_pct"] >= 0.3 for r in L)}
    out["replay"] = {g: replay(rows, jan, g) for g in C.REGRAS}
    out["nao_verificado"] = ["execução intrabarra e stops reais (só fechamentos/aberturas 1h)", "slippage de saída antecipada (usa o 0,05% do simulador sobre a abertura)",
                             "ordem high/low dentro da vela (MAE/MFE são extremos da vela, não executáveis)", "2 operações (428, 429) sem candles locais (base termina em 2026-12-11)"]
    return out


if __name__ == "__main__":
    res = analisar()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "mm_resultado.json"
    dest.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps({k: res[k] for k in ("contagens", "perdedoras_vs_vencedoras")}, ensure_ascii=False, indent=1))
    for g, v in res["replay"].items():
        print(g, v["acionada"], v["liquido_original"], v["liquido_com_regra"], v["efeito_total"], v["perdedoras"], v["vencedoras"], v["top10_ganho_antigo"], v["top10_ganho_novo"], v["top10_cortadas"])
