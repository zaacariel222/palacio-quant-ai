"""Resumo da auditoria do backend: decomposição de custos, categorias de prejuízo e intervalos de confiança.

Uso: python research/analyze_backend.py research/results/backend_dev_validacao.json
"""
import json
import random
import sys
from pathlib import Path


def bootstrap_mean(xs, runs=5000, seed=20261213):
    if len(xs) < 2:
        return None
    rnd = random.Random(seed)
    means = sorted(sum(rnd.choice(xs) for _ in xs) / len(xs) for _ in range(runs))
    return [means[int(0.025 * runs)], means[int(0.975 * runs)]]


def category(t):
    if t["liquido"] > 0:
        return "lucro"
    if "abertura" in t["motivo_saida"]:
        return "6. Falha de gestão de risco (abriu além do stop)"
    if t["bruto"] >= 0:
        return "5. Custos operacionais (bruto não negativo, líquido negativo)"
    return "7/8. Movimento contrário do mercado"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    out = {}
    for seg, assets in data["segmentos"].items():
        for symbol, row in assets.items():
            trades = row["regras"]["operacoes"]
            gross = sum(t["bruto"] for t in trades)
            fees = sum(t["taxas"] for t in trades)
            net = sum(t["liquido"] for t in trades)
            cats = {}
            for t in trades:
                c = cats.setdefault(category(t), {"operacoes": 0, "resultado_liquido": 0.0})
                c["operacoes"] += 1
                c["resultado_liquido"] += t["liquido"]
            gross_pct = [t["bruto"] / t["valor"] * 100 for t in trades]
            net_pct = [t["liquido_pct"] for t in trades]
            worst = min(trades, key=lambda t: t["liquido"]) if trades else None
            out[f"{seg} {symbol}"] = {
                "operacoes": len(trades), "bruto": gross, "taxas": fees, "deslizamento": gross - fees - net,
                "liquido": net, "custos_sobre_prejuizo_pct": (fees + gross - fees - net) / -net * 100 if net < 0 else None,
                "media_bruta_pct_por_operacao": sum(gross_pct) / len(gross_pct) if trades else None,
                "ic95_media_bruta_pct": bootstrap_mean(gross_pct),
                "media_liquida_pct_por_operacao": sum(net_pct) / len(net_pct) if trades else None,
                "ic95_media_liquida_pct": bootstrap_mean(net_pct),
                "categorias": cats, "pior_operacao": worst,
            }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
