"""Gera research/fase06/RESULTADOS_TABELAS.md a partir dos JSON (nenhum número digitado à mão).

Uso: python research/fase06/report_fase06.py [caminho do holdout_fase06.json do frontend]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate as v  # noqa: E402


def f(x, d=1, suf=""):
    return "—" if x is None else f"{x:.{d}f}{suf}".replace(".", ",")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = json.loads((HERE / "results" / "resultados.json").read_text("utf-8"))
    ev = R["avaliacoes"]
    L = ["# Fase 06 — tabelas de resultados (geradas por report_fase06.py)", ""]
    L += [f"- Configurações avaliadas no desenvolvimento (família × parâmetro × tempo gráfico × ativo): **{R['configuracoes_avaliadas_no_desenvolvimento']}**",
          f"- Testes no holdout (uma configuração congelada por família × tempo gráfico × ativo): **{R['testes_no_holdout']}**",
          f"- Aprovadas pelos critérios C1–C7: **{', '.join(R['aprovadas']) or 'nenhuma'}**", ""]
    L += ["## Dados", "", "| Arquivo | Candles | Primeiro | Último | SHA-256 (12) | Lacunas | Faltantes | Dup. | Futuro | OHLC incoerente | Volume zero | Saltos >25%/h |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, m in R["manifesto"].items():
        i = m["integridade"]
        L.append(f"| {name} | {m['candles']} | {m['primeiro']} | {m['ultimo']} | `{m['sha256'][:12]}` | {len(i['lacunas'])} | {i['candles_faltantes']} | "
                 f"{i['duplicados']} | {i['timestamps_no_futuro']} | {i['ohlc_incoerente']} | {i['volume_zero']} | {len(i['saltos_acima_de_25pct_em_1h'])} |")
    L += ["", "## Critérios por configuração (holdout 2018-07 → 2021-12, custo normal)", "",
          "| Configuração | Parâm. | WF OOS % | WF jan.+ | Mediana Sharpe grade | Líquido % | Bruto % | Custos % cap. | Oper. | Sharpe | C&M Sharpe | DD % | C&M DD % | Elevado % | p Holm | P(perda 1a) | Veredito |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in sorted(ev, key=lambda e: (e["holdout"] is None, -(e["holdout"] or {}).get("normal", {}).get("sharpe") or 0)):
        h = e["holdout"]
        if h is None:
            continue
        c = e["criterios"]
        fails = [k.split("_")[0] for k, ok in c.items() if k != "veredito" and not ok]
        L.append(f"| {e['nome']} | {e['parametro_congelado']} | {f(e['walk_forward']['retorno_oos_pct'])} | {f(e['walk_forward']['fracao_janelas_positivas'] * 100, 0, '%')} | "
                 f"{f(e['mediana_sharpe_grade_dev'], 2)} | {f(h['normal']['retorno_liquido_pct'])} | {f(h['normal']['retorno_bruto_pct'])} | {f(h['normal']['custos_pct_do_capital'])} | "
                 f"{h['normal']['operacoes']} | {f(h['normal']['sharpe'], 2)} | {f(h['sharpe_comprar_e_manter'], 2)} | {f(h['normal']['drawdown_max_pct'])} | "
                 f"{f(h['comprar_e_manter']['drawdown_max_pct'])} | {f(h['elevado']['retorno_liquido_pct'])} | {f(h['p_holm'], 3)} | "
                 f"{f((h['monte_carlo'] or {}).get('prob_perda'), 2)} | {'APROVADA' if c['veredito'].startswith('aprovada') else 'falha ' + ','.join(fails)} |")
    # contagem de falhas por critério
    tested = [e for e in ev if e["holdout"]]
    L += ["", "## Quantas configurações passaram em cada critério", "", "| Critério | Passaram | De |", "|---|---|---|"]
    for k in ("C1_walk_forward", "C2_estabilidade_grade", "C3_holdout_significativo", "C4_sharpe_acima_comprar_e_manter",
              "C5_custo_elevado_positivo", "C6_drawdown_ate_comprar_e_manter", "C7_monte_carlo"):
        L.append(f"| {k} | {sum(1 for e in tested if e['criterios'][k])} | {len(tested)} |")
    # custos
    L += ["", "## Sensibilidade a custos no desenvolvimento (2022-01 → 2026-12, parâmetro congelado; retorno líquido %)", "",
          "| Configuração | Normal | Elevado | Extremo | Permanência mínima de 1 dia (normal) |", "|---|---|---|---|---|"]
    for e in ev:
        c = e["custos_desenvolvimento"]
        pm = c.get("permanencia_minima_1_dia")
        L.append(f"| {e['nome']} | {f(c['normal'])} | {f(c['elevado'])} | {f(c['extremo'])} | {f(pm['retorno_liquido_pct']) if pm else '—'} |")
    # agregados por família
    L += ["", "## Agregado por família no holdout (média entre ativos e tempos gráficos)", "",
          "| Família | Testes | Líquido médio % | Comprar e manter médio % | Custos médios % cap. | Oper. médias | Sharpe médio |", "|---|---|---|---|---|---|---|"]
    fam: dict[str, list] = {}
    for e in tested:
        fam.setdefault(e["familia"], []).append(e["holdout"])
    for k, hs in sorted(fam.items()):
        avg = lambda g: sum(g(h) for h in hs) / len(hs)
        L.append(f"| {k} | {len(hs)} | {f(avg(lambda h: h['normal']['retorno_liquido_pct']))} | {f(avg(lambda h: h['comprar_e_manter']['retorno_liquido_pct']))} | "
                 f"{f(avg(lambda h: h['normal']['custos_pct_do_capital']))} | {f(avg(lambda h: h['normal']['operacoes']), 0)} | {f(avg(lambda h: h['normal']['sharpe'] or 0), 2)} |")
    # frontend (agentes) no período independente
    if len(sys.argv) > 1 and Path(sys.argv[1]).exists():
        F = json.loads(Path(sys.argv[1]).read_text("utf-8"))
        L += ["", "## Sistema de agentes do site no período independente (2018-07 → 2021-12)", ""]
        allp, rows = [], []
        for sym, a in F["ativos"].items():
            for t in a["poder_preditivo_dos_agentes"]["testes"]:
                rows.append((sym, t)); allp.append(t["p_unilateral"])
        adj = v.holm(allp)
        L += ["| Ativo | Agente | Amostras | Sinal ≠ 0 | Retorno 24 h seguindo o sinal % | IC 95% | Correlação | p | p Holm |", "|---|---|---|---|---|---|---|---|---|"]
        for (sym, t), p in zip(rows, adj):
            L.append(f"| {sym} | {t['agente']} | {t['amostras']} | {f(t['fracao_sinal_nao_zero'] * 100, 0, '%')} | {f(t['retorno_24h_medio_seguindo_sinal_pct'], 3)} | "
                     f"[{f(t['ic95_pct'][0], 3)}; {f(t['ic95_pct'][1], 3)}] | {f(t['correlacao_sinal_retorno'], 3)} | {f(t['p_unilateral'], 3)} | {f(p, 3)} |")
        L += ["", "| Ativo | Pares com correlação de sinais > 0,7 |", "|---|---|"]
        for sym, a in F["ativos"].items():
            red = a["poder_preditivo_dos_agentes"]["redundantes_acima_de_0_7"]
            L.append(f"| {sym} | {', '.join(f'{p['a']}–{p['b']} ({f(p['correlacao'], 2)})' for p in red) or 'nenhum'} |")
        L += ["", "| Ativo | Variante | Operações | Líquido USDT | Bruto USDT | Taxas | Deslizamento | DD máx % | Bloqueios do risco |", "|---|---|---|---|---|---|---|---|---|"]
        for sym, a in F["ativos"].items():
            for k, x in a["variantes"].items():
                L.append(f"| {sym} | {k} | {x['operacoes']} | {f(x['resultado_liquido'], 2)} | {f(x.get('resultado_bruto'), 2)} | {f(x.get('taxas'), 2)} | "
                         f"{f(x.get('deslizamento'), 2)} | {f(x['drawdown_maximo_pct'], 2)} | {sum(x['bloqueios_do_risco'].values()) if x['bloqueios_do_risco'] else 0} |")
        L += ["", "| Ativo | Comparação com o sistema completo | Diferença média diária % | p bilateral | p Holm | Idêntica |", "|---|---|---|---|---|---|"]
        for sym, a in F["ativos"].items():
            for t in a["comparacoes_pareadas"]:
                L.append(f"| {sym} | {t['id']} | {f(t.get('diferenca_diaria_media_pct'), 4)} | {f(t.get('p_bilateral'), 3)} | {f(t.get('p_holm'), 3)} | {'sim' if t.get('identica') else 'não'} |")
        L += ["", "| Ativo | Referência | Retorno % | DD % |", "|---|---|---|---|"]
        for sym, a in F["ativos"].items():
            for k, x in a["referencias"].items():
                L.append(f"| {sym} | {k} | {f(x['retorno_total_pct'], 2)} | {f(x['drawdown_maximo_pct'], 2)} |")
    (HERE / "RESULTADOS_TABELAS.md").write_text("\n".join(L) + "\n", "utf-8")
    print("gravado", HERE / "RESULTADOS_TABELAS.md")


if __name__ == "__main__":
    main()
