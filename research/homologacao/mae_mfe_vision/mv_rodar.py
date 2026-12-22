"""Roda a reproducao independente. Uso: python -I mv_rodar.py <pasta_zips> <operacoes.json> <saida_dir>"""
import csv, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mv_core as C

CAMPOS = ["id", "ativo", "entrada_ts", "saida_ts", "n_velas", "velas_faltando", "completo", "mae_pct", "mfe_pct", "mae_usd", "mfe_usd",
          "mae_pct_sem_ult", "mfe_pct_sem_ult", "max_close_pct", "pe", "fech_acima_pe", "primeiro_fech_acima_pe_ts", "fech_acima_pe_estrito",
          "fech_acima_pe_sem_ult", "high_acima_pe", "fech_acima_entrada", "liq_registrado", "liq_recomputado"]


def fmt(x):
    return f"{x:.6f}" if isinstance(x, float) else x


def main(zips, ops_json, saida):
    velas = C.carregar_zips(zips)
    ops = json.load(open(ops_json, encoding="utf-8"))
    ops = ops if isinstance(ops, list) else next(v for v in ops.values() if isinstance(v, list) and len(v) > 100)
    os.makedirs(saida, exist_ok=True)
    linhas = []
    for i, op in enumerate(ops, 1):
        r, _ = C.analisar(op, velas)
        r["id"] = i
        linhas.append(r)
    p = os.path.join(saida, "mv_resultado.csv")
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in linhas:
            w.writerow({k: fmt(r.get(k, "")) for k in CAMPOS})
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(p, h, len(linhas))
    return h


if __name__ == "__main__":
    main(*sys.argv[1:4])
