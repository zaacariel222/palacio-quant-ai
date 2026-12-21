"""Decomposição do prejuízo das 429 operações históricas (só leitura de OPERACOES_24K.json; sem rede, sem IA).
Nada aqui otimiza parâmetros: são somas e razões sobre resultados já medidos.
Uso: python decomposicao.py [saida.json]
"""
import json
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
ENTRADA = RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json"


def main(saida: Path):
    d = json.loads(ENTRADA.read_text("utf-8"))
    ops, t = d["operacoes"], d["totais"]
    n = len(ops)
    bruto = sum(o["resultado_bruto"] for o in ops)
    liq = sum(o["resultado_liquido"] for o in ops)
    taxas = sum(o["taxa_entrada"] + o["taxa_saida"] for o in ops)
    desl = sum(o["deslize_entrada"] + o["deslize_saida"] for o in ops)
    nocional = [o["preco_ref_entrada"] * o["quantidade"] for o in ops]
    bruto_pct = [100 * o["resultado_bruto"] / nc for o, nc in zip(ops, nocional)]
    liq_pct = [100 * o["resultado_liquido"] / nc for o, nc in zip(ops, nocional)]
    horas_op = sum(o["duracao_h"] for o in ops)
    f = lambda s: datetime.fromisoformat(s)
    ini, fim = min(f(o["entrada"]) for o in ops), max(f(o["saida"]) for o in ops)
    horas_total = (fim - ini).total_seconds() / 3600
    exposicao = {}
    for a in ("BTCUSDT", "ETHUSDT"):
        sel = [o for o in ops if o["ativo"] == a]
        exposicao[a] = round(sum(o["duracao_h"] for o in sel) / horas_total, 4)
    res = {
        "n_operacoes": n,
        "conferencia": {"bruto_soma": round(bruto, 2), "bruto_json": t["resultado_bruto_antes_custos"],
                        "liquido_soma": round(liq, 2), "liquido_json": t["resultado_liquido"],
                        "taxas_soma": round(taxas, 2), "taxas_json": t["taxas_total"],
                        "deslizamento_soma": round(desl, 2), "deslizamento_json": t["deslizamento_total"]},
        "identidade_bruto_menos_custos": round(bruto - taxas - desl, 2),
        "custo_total": round(taxas + desl, 2),
        "custo_por_operacao_usd": round((taxas + desl) / n, 3),
        "bruto_por_operacao_usd": round(bruto / n, 3),
        "bruto_medio_pct_nocional": round(sum(bruto_pct) / n, 4),
        "liquido_medio_pct_nocional": round(sum(liq_pct) / n, 4),
        "custo_medio_pct_nocional": round(sum(bruto_pct) / n - sum(liq_pct) / n, 4),
        "custo_sobre_perda_liquida_pct": round(100 * (taxas + desl) / abs(liq), 1),
        "periodo": [ini.isoformat(), fim.isoformat()], "horas_periodo": round(horas_total),
        "horas_em_posicao_somadas": horas_op,
        "exposicao_por_ativo_fracao_do_tempo": exposicao,
        "por_motivo_saida": d["por_motivo_saida"],
        "por_duracao_h": d["por_duracao_h"],
        "por_tipo_entrada": d["por_tipo_entrada"],
        "por_regime_30d": d["por_regime_30d"],
        "meses_positivos": sum(1 for v in d["por_mes"].values() if v["liquido"] > 0), "meses": len(d["por_mes"]),
        "aviso": "Cortes por duração/regime/tipo são descritivos e pós-hoc; NÃO usar para escolher regra.",
    }
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: res[k] for k in res if not k.startswith("por_") and k != "aviso"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("RESULTADO_DECOMPOSICAO.json"))
