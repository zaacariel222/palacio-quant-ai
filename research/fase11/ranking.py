"""Fase 12.1 — ranking completo do laboratório (estratégias antigas e novas), somente leitura.

Lê o retrato congelado e os resultados já gravados (laboratorio.db); NÃO grava lotes nem experimentos e não
entra na versão do código dos checkpoints. Métricas a 100% do capital com custo oficial 0,15%/lado:
  - rentabilidade líquida, CAGR, drawdown, exposição, custo total (soma de |Δposição| × custo), trocas;
  - operações = trechos contínuos comprados; acerto, profit factor e expectativa por operação;
  - Sharpe e Sortino anualizados (365);
  - "últimos 30%": o trecho final do MESMO histórico. NÃO é teste inédito (o histórico inteiro já foi
    examinado na Fase 11); serve só para ver se o resultado se concentra no começo da série;
  - significância: p de Holm e P(Sharpe > comprar e manter) dos experimentos (Monte Carlo 10 000 e bootstrap
    10 000), com a família de Holm de cada fase.
Uso: python ranking.py --retrato /retrato --dados /dados  (escreve dados/relatorios/ranking-DIA.md e .json)
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from dados import SIMBOLOS, carregar  # noqa: E402
from estrategias import CANDIDATAS  # noqa: E402
from familias import FAMILIA_A, FAMILIA_B, FAMILIAS  # noqa: E402
from motor import CUSTO_OFICIAL, DIAS_ANO, metricas, retornos_liquidos  # noqa: E402


def operacoes(g: np.ndarray, pos: np.ndarray) -> list[float]:
    """Retorno líquido de cada trecho contínuo com posição > 0 (inclui o custo de entrada e saída)."""
    out, atual, dentro = [], 1.0, False
    for t in range(len(g)):
        if pos[t] > 0 or (dentro and t > 0 and pos[t - 1] > 0):
            dentro = True
            atual *= 1 + g[t]
        if dentro and pos[t] == 0:
            out.append(atual - 1)
            atual, dentro = 1.0, False
    if dentro:
        out.append(atual - 1)
    return out


def completo(fech: np.ndarray, pos: np.ndarray, custo: float = CUSTO_OFICIAL) -> dict:
    g = retornos_liquidos(fech, pos, custo)
    m = metricas(g, pos).dict()
    ops = operacoes(g, pos)
    ganhos, perdas = [x for x in ops if x > 0], [-x for x in ops if x < 0]
    neg = g[g < 0]
    dn = float(np.sqrt(np.sum(neg ** 2) / len(g))) if len(g) and len(neg) else 0.0
    troca = np.abs(np.diff(np.concatenate([[0.0], pos])))[:-1]
    return {**m, "custo_total": float(troca.sum() * custo), "operacoes": len(ops),
            "taxa_de_acerto": len(ganhos) / len(ops) if ops else None,
            "profit_factor": (sum(ganhos) / sum(perdas)) if perdas else None,
            "expectativa_por_operacao": float(np.mean(ops)) if ops else None,
            "sortino": float(g.mean() / dn * np.sqrt(DIAS_ANO)) if dn > 0 else None}


def significancia(dados: Path, retrato: Path) -> dict:
    """Vereditos já gravados pelo laboratório (relatório JSON mais recente)."""
    rel = sorted((dados / "relatorios").glob("20*.json"))
    if not rel:
        return {}
    d = json.loads(rel[-1].read_text())
    out = {k: {**v, "familia": "Fase 11"} for k, v in (d.get("vereditos") or {}).items()}
    for fam, v in (d.get("familias_fase12") or {}).items():
        out.update({k: {**x, "familia": f"Fase 12 {fam}"} for k, x in v.items()})
    return out


def ranking(retrato: Path, dados: Path) -> dict:
    sig = significancia(dados, retrato)
    todas = {**CANDIDATAS, **FAMILIAS}
    linhas = []
    for s in SIMBOLOS:
        fech, datas, _ = carregar(retrato, s)
        corte = int(len(fech) * 0.7)
        bh = completo(fech, np.ones(len(fech)))
        bh_fim = completo(fech[corte:], np.ones(len(fech) - corte))
        for nome, f in todas.items():
            pos = f(fech)
            m = completo(fech, pos)
            fim = completo(fech[corte:], pos[corte:])
            linhas.append({"ativo": s, "estrategia": nome, "periodo": f"{datas[0]}→{datas[-1]}",
                           "grupo": ("referência" if nome in ("caixa", "comprar_manter") else
                                     "Fase 11" if nome in CANDIDATAS else
                                     "Fase 12 A" if nome in FAMILIA_A else "Fase 12 B"),
                           **m, "vs_comprar_manter": m["retorno_total"] - bh["retorno_total"],
                           "ultimos_30pct": {"desde": datas[corte], "retorno_total": fim["retorno_total"],
                                             "sharpe": fim["sharpe"], "drawdown_max": fim["drawdown_max"],
                                             "comprar_manter": bh_fim["retorno_total"]},
                           "significancia": sig.get(f"{s}:{nome}")})
    return {"gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "custo_lado": CUSTO_OFICIAL,
            "linhas": linhas}


def _p(v, casas=1):
    return "—" if v is None else f"{v:+.{casas}%}"


def _f(v, fmt):
    return "—" if v is None else format(v, fmt)


def markdown(r: dict) -> str:
    out = [f"# Ranking completo do laboratório — {r['gerado_em'][:10]}", "",
           "100% do capital, custo 0,15%/lado. Ordenado por Sharpe dentro de cada ativo. “Últimos 30%” é o fim do",
           "mesmo histórico (não é teste inédito). Resultados negativos e inconclusivos estão todos aqui.", ""]
    for s in SIMBOLOS:
        ls = sorted((l for l in r["linhas"] if l["ativo"] == s), key=lambda l: l["sharpe"], reverse=True)
        out += [f"## {s} ({ls[0]['periodo']})", "",
                "| # | Estratégia | Grupo | Retorno líq. | vs comprar e manter | CAGR | Drawdown | Exposição | Custos | Ops "
                "| Acerto | Profit F. | Sharpe | Sortino | Últimos 30% (B&H) | p Holm | P(Sharpe>B&H) | Veredito |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for i, l in enumerate(ls, 1):
            sg = l["significancia"] or {}
            fim = l["ultimos_30pct"]
            veredito = sg.get("veredito", "referência" if l["grupo"] == "referência" else "—")
            out.append(" | ".join([
                f"| {i}", l["estrategia"], l["grupo"], _p(l["retorno_total"]), _p(l["vs_comprar_manter"]), _p(l["cagr"]),
                f"{l['drawdown_max']:.1%}", f"{l['exposicao']:.0%}", f"{l['custo_total']:.1%}", str(l["operacoes"]),
                _f(l["taxa_de_acerto"], ".0%"), _f(l["profit_factor"], ".2f"), f"{l['sharpe']:.2f}", _f(l["sortino"], ".2f"),
                f"{_p(fim['retorno_total'])} ({_p(fim['comprar_manter'])})", _f(sg.get("p_holm"), ".4f"),
                _f(sg.get("prob_sharpe_maior_que_comprar_manter"), ".2f"), f"{veredito} |"]))
        out.append("")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrato", type=Path, required=True)
    ap.add_argument("--dados", type=Path, required=True)
    a = ap.parse_args(argv)
    r = ranking(a.retrato, a.dados)
    destino = a.dados / "relatorios"
    dia = r["gerado_em"][:10]
    (destino / f"ranking-{dia}.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    (destino / f"ranking-{dia}.md").write_text(markdown(r), encoding="utf-8")
    print(destino / f"ranking-{dia}.md")


if __name__ == "__main__":
    main()
