"""Uso: python -I an_rodar.py <pasta_zips> <OPERACOES_24K.json> <saida_dir>  (gera an_base.csv e an_resultados.json)"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an_core as N


def main(zips, ops_json, saida):
    velas = N.C.carregar_zips(zips)
    ops = json.load(open(ops_json, encoding="utf-8"))["operacoes"]
    rows = N.construir_base(ops, velas)
    os.makedirs(saida, exist_ok=True)
    N.salvar_base(rows, os.path.join(saida, "an_base.csv"))
    return calcular(N.ler_base(os.path.join(saida, "an_base.csv")), saida)


def calcular(rows, saida):
    W = [r for r in rows if r["liq"] > 0]
    res = {"rotulo": "EXPLORATORIO (429 operacoes ja examinadas repetidamente; nao e validacao)",
           "totais": {"n": len(rows), "liquido": round(sum(r["liq"] for r in rows), 2), "bruto": round(sum(r["bruto"] for r in rows), 2),
                      "lucro_vencedoras": round(sum(r["liq"] for r in W), 2), "n_venc": len(W)},
           "concentracao_vencedoras": {"gini": N.gini([r["liq"] for r in W]), "hhi": N.hhi([r["liq"] for r in W]), "n_efetivo": 1 / N.hhi([r["liq"] for r in W])},
           "afirmacoes": N.afirmacoes(rows), "topk": {}, "anatomia": {}}
    for k in (10, 20, 30):
        res["topk"][str(k)] = N.topk_stats(rows, k)
        res["anatomia"][str(k)] = N.anatomia(rows, k)
    res["bootstrap_semanal"] = N.bootstrap_blocos(rows)
    json.dump(res, open(os.path.join(saida, "an_resultados.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--da-base":  # sem zips: usa an_base.csv ja gerado
        d = os.path.dirname(os.path.abspath(__file__))
        calcular(N.ler_base(os.path.join(d, "an_base.csv")), sys.argv[2])
    else:
        main(*sys.argv[1:4])
