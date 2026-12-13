"""Fase 06.2 — ranking consolidado (item 08): todas as estratégias e modelos avaliados, com as mesmas colunas.

Três blocos, cada um com seu período (não são comparáveis entre blocos; dentro do bloco, mesmo capital, período,
premissas de custo e execução):
  A. Fase 06 — 145 configurações no período 2018-07 → 2021-12 (holdout de uso único), custo normal.
  B. Sistema de agentes do site — mesmo período, replay com o código real (patrimônio 10.000 USDT, posição até 10%).
  C. Fase 06.2 — modelos de ML e controles, walk-forward 2024-01 → 2026-12 (exploratório).
Capital inicial 10.000 em todos. Uso: python research/fase062/ranking.py <holdout_fase06.json do site>
Saídas: results/ranking.json e RANKING.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAP = 10_000.0


def calmar(net_pct, days, dd_pct):
    if not dd_pct or days <= 0 or net_pct <= -100:
        return None
    cagr = (1 + net_pct / 100) ** (365 / days) - 1
    return cagr / (dd_pct / 100)


def row(bloco, modelo, estrategia, ativo, periodo, m, bench_pct, sig, status):
    net = m["retorno_liquido_pct"]
    return {"bloco": bloco, "modelo": modelo, "estrategia": estrategia, "ativo": ativo, "periodo": periodo, "capital_inicial": CAP,
            "capital_final": CAP * (1 + net / 100), "retorno_bruto_pct": m.get("retorno_bruto_pct"), "retorno_liquido_pct": net,
            "custos_pct_do_capital": m.get("custos_pct_do_capital"), "drawdown_pct": m.get("drawdown_max_pct"), "sharpe": m.get("sharpe"),
            "sortino": m.get("sortino"), "calmar": m.get("calmar", calmar(net, m.get("dias", 0), m.get("drawdown_max_pct"))),
            "expectativa_pct_por_operacao": m.get("expectativa_pct"), "operacoes": m.get("operacoes"), "exposicao_pct": m.get("exposicao_pct"),
            "contra_benchmark_pp": net - bench_pct if bench_pct is not None else None, "p_holm": sig, "status": status}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    R = json.loads((HERE.parent / "fase06" / "results" / "resultados.json").read_text("utf-8"))
    for a in R["avaliacoes"]:
        h = a["holdout"]
        fam, tf = a["familia"], a["tf"]
        rows.append(row("A", "regra determinística", f"{fam} {a['parametro_congelado']} {tf}", a["ativo"], f"{h['inicio'][:7]} → 2021-12",
                        h["normal"], h["comprar_e_manter"]["retorno_liquido_pct"], h.get("p_holm"), a["criterios"]["veredito"]))
    H = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    for sym, a in H["ativos"].items():
        v_ = a["variantes"]["completo"]
        bh10 = a["referencias"]["comprar_e_manter_10pct"]["retorno_total_pct"]
        m = {"retorno_liquido_pct": v_["retorno_total_pct"], "retorno_bruto_pct": v_["resultado_bruto"] / CAP * 100,
             "custos_pct_do_capital": (v_["taxas"] + v_["deslizamento"]) / CAP * 100, "drawdown_max_pct": v_["drawdown_maximo_pct"],
             "sharpe": v_["sharpe_diario_anualizado"], "sortino": v_["sortino_diario_anualizado"], "dias": 1280,
             "expectativa_pct": v_["expectativa_por_operacao_pct"], "operacoes": v_["operacoes"], "exposicao_pct": v_["exposicao_pct"]}
        rows.append(row("B", "24 agentes (site)", "sistema completo, posição ≤ 10%", sym, "2018-07 → 2021-12", m, bh10,
                        None, "rejeitado (prejuízo; IC95 do retorno inclui zero)"))
    M = json.loads((HERE / "results" / "ml_lab.json").read_text("utf-8"))
    for sym, a in M["ativos"].items():
        bh = a["comprar_e_manter"]["retorno_liquido_pct"]
        ps = {t["candidato"]: t["p_holm"] for t in a["testes"]}
        for n, m in a["metricas"].items():
            if "retorno_liquido_mediano_pct" in m:
                rows.append(row("C", "controle", "aleatório, mesma exposição dos modelos (mediana de 200)", sym, "2024-01 → 2026-12",
                                {"retorno_liquido_pct": m["retorno_liquido_mediano_pct"]}, bh, None, "controle"))
                continue
            kind = "controle" if n in ("regra_simples_20_50", "sempre_comprado", "caixa") else "aprendizado de máquina"
            status = "controle" if kind == "controle" else ("rejeitado" if ps.get(n, 1) >= 0.05 else "candidato à observação prospectiva")
            rows.append(row("C", n if kind != "controle" else "controle", n if kind == "controle" else "P(alta) > 0,5 → comprado; diário",
                            sym, "2024-01 → 2026-12", m, bh, ps.get(n), status))
    approved = [r for r in rows if r["status"] not in ("controle",) and not str(r["status"]).startswith("rejeit")]
    out = {"linhas": rows, "aprovadas": approved}
    (HERE / "results" / "ranking.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")

    def f(x, d=1):
        return "—" if x is None else f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    head = ("| # | Modelo | Estratégia | Ativo | Capital final | Bruto % | Líquido % | Custos % | DD % | Sharpe | Sortino | Calmar | "
            "Expect. %/op | Oper. | Exposição % | vs benchmark (pp) | p Holm | Status |\n|" + "---|" * 18)
    lines = ["# Ranking consolidado — Fases 06 e 06.2", "",
             "Capital inicial de 10.000 em todas as linhas. Cada bloco tem um período e um benchmark próprios e só é comparável dentro do bloco.",
             "Benchmark: comprar e manter 100% (blocos A e C) e comprar e manter 10% (bloco B, mesma escala de posição).", "",
             f"**Aprovadas: {len(approved)}.**", ""]
    for bloco, title in (("A", "A. Fase 06 — 145 configurações, 2018-07 → 2021-12 (holdout de uso único), ordenadas por Sharpe"),
                         ("B", "B. Sistema de agentes do site, 2018-07 → 2021-12"),
                         ("C", "C. Fase 06.2 — ML e controles, walk-forward 2024-01 → 2026-12 (exploratório), ordenados por retorno líquido")):
        rs = [r for r in rows if r["bloco"] == bloco]
        rs.sort(key=lambda r: -(r["sharpe"] if bloco == "A" and r["sharpe"] is not None else r["retorno_liquido_pct"] if bloco != "A" else -9))
        lines += ["", f"## {title}", "", head]
        for i, r in enumerate(rs, 1):
            lines.append(f"| {i} | {r['modelo']} | {r['estrategia']} | {r['ativo'].replace('USDT', '')} | {f(r['capital_final'], 0)} | {f(r['retorno_bruto_pct'])} | "
                         f"{f(r['retorno_liquido_pct'])} | {f(r['custos_pct_do_capital'])} | {f(r['drawdown_pct'])} | {f(r['sharpe'], 2)} | {f(r['sortino'], 2)} | "
                         f"{f(r['calmar'], 2)} | {f(r['expectativa_pct_por_operacao'], 2)} | {r['operacoes'] if r['operacoes'] is not None else '—'} | "
                         f"{f(r['exposicao_pct'])} | {f(r['contra_benchmark_pp'])} | {f(r['p_holm'], 3)} | {r['status']} |")
    (HERE / "RANKING.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("linhas", len(rows), "aprovadas", len(approved))


if __name__ == "__main__":
    main()
