"""Central Financeira EXPERIMENTAL (Controladoria, item 8): consolida auditoria, decomposição, estresse, benchmark, economia e evidência estatística num JSON + MD.
Somente leitura e determinística. Rótulos de origem em cada bloco: REAL (candles/livros públicos, livro de IA da produção), SIMULADO (execução/custos/equity da
corretora simulada) e SINTÉTICO (nenhum dado sintético alimenta esta central; séries sintéticas existem apenas em testes unitários).
Uso: python fc_central.py   (regera research/homologacao/controladoria/central_financeira.json e docs/homologacao/CENTRAL_FINANCEIRA.md)
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
import fc_auditoria_429 as AUD  # noqa: E402
import fc_decomposicao as DEC  # noqa: E402
import fc_constantes as CT  # noqa: E402
import fc_economia as ECO  # noqa: E402
import fc_metricas as M  # noqa: E402


def _fix(s):
    try:
        return s.encode("cp1252").decode("utf-8")
    except Exception:
        return s


def estrategias_avaliadas():
    d = json.loads((RAIZ / "config/estrategias_avaliadas.json").read_text("utf-8"))
    out = []
    for e in d["estrategias"]:
        out.append({k: (_fix(v) if isinstance(v, str) else v) for k, v in e.items() if k in ("id", "nome", "veredito", "retorno_liquido_pct_historico", "queda_maxima_pct", "operacoes", "p_holm_vs_bh_equivalente", "resultado_liquido_usd", "resultado_bruto_usd", "custos_usd")})
    return {"aprovadas": d["aprovadas"], "lista": out, "origem": "config/estrategias_avaliadas.json (histórico inteiro já consultado: exploratório)"}


def serie_mensal(ops, curva):
    m = defaultdict(lambda: {"bruto": 0.0, "taxas": 0.0, "slippage": 0.0, "liquido": 0.0, "n": 0})
    for o in ops:
        k = o["saida"][:7]
        a = m[k]
        a["bruto"] += o["resultado_bruto"]; a["taxas"] += o["taxa_entrada"] + o["taxa_saida"]; a["slippage"] += o["deslize_entrada"] + o["deslize_saida"]
        a["liquido"] += o["resultado_liquido"]; a["n"] += 1
    fim_mes = {}
    for t, v in curva:
        fim_mes[t[:7]] = v
    acum = {"bruto": 0.0, "custos": 0.0, "liquido": 0.0}
    out = []
    for k in sorted(set(m) | set(fim_mes)):
        a = m.get(k, {"bruto": 0.0, "taxas": 0.0, "slippage": 0.0, "liquido": 0.0, "n": 0})
        acum["bruto"] += a["bruto"]; acum["custos"] += a["taxas"] + a["slippage"]; acum["liquido"] += a["liquido"]
        out.append({"mes": k, "operacoes_fechadas": a["n"], "liquido_mes": round(a["liquido"], 2), "bruto_acum": round(acum["bruto"], 2), "custos_acum": round(acum["custos"], 2),
                    "liquido_acum": round(acum["liquido"], 2), "patrimonio_fim_do_mes_(MTM)": round(fim_mes[k], 2) if k in fim_mes else None})
    return out


def _leitura_recuperacao(dd) -> str:
    if not isinstance(dd, dict):
        return "recuperação NÃO CALCULÁVEL: " + (dd.motivo if isinstance(dd, M.NaoCalculavel) else str(dd.get("motivo", "")))
    if dd.get("ruina"):
        return "RUINA: patrimônio ≤ 0; drawdown −100%; sem recuperação"
    return "o patrimônio recuperou o pico antes do fim da janela" if dd["recuperado"] and not dd["submerso_no_fim"] else \
        "o patrimônio NÃO recuperou o pico até o fim da janela (submerso)"


def _leitura_comparacao(sis_pct, bh: dict) -> str:
    vs_bh = "perdeu menos que" if all(sis_pct > v for v in bh.values()) else "NÃO perdeu menos que (em todos os ativos)"
    vs_caixa = "perdeu para o caixa" if sis_pct < 0 else ("empatou com o caixa" if sis_pct == 0 else "superou o caixa")
    return f"o sistema {vs_bh} comprar-e-manter, mas {vs_caixa}; 'perder menos que o mercado' não é vantagem"


def fmt(x, f: str = ".2f", pre: str = "", suf: str = "") -> str:
    """Formatação segura (B4): NÃO CALCULÁVEL (objeto ou dict serializado) vira 'NÃO CALCULÁVEL (motivo)'; nunca TypeError."""
    if isinstance(x, M.NaoCalculavel):
        return f"NÃO CALCULÁVEL ({x.motivo})"
    if isinstance(x, dict) and "status" in x:
        return f"NÃO CALCULÁVEL ({x.get('motivo', '')})"
    if x is None:
        return "—"
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    return f"{pre}{v:{f}}{suf}" if math.isfinite(v) else "NÃO CALCULÁVEL (valor não finito)"


def montar() -> dict:
    ops_json, comp = AUD.carregar()
    aud = AUD.auditar(ops_json, comp)
    dec = DEC.decompor(ops_json, comp)
    eco = ECO.gerar()
    curva = comp["lados"]["atual"]["curva_diaria"]
    eq = np.array([v for _, v in curva])
    bench_p = AQUI / "benchmark_causal.json"
    bench = json.loads(bench_p.read_text("utf-8")) if bench_p.exists() else {"status": M.NaoCalculavel("benchmark_causal.json ausente (exige PALACIO_DADOS_1D local)").como_dict()}
    n_ops = len(ops_json["operacoes"])
    custos = dec["identidade_exata"]["taxas"] * -1 + dec["identidade_exata"]["slippage"] * -1
    c = {
        "rotulo": "CENTRAL FINANCEIRA EXPERIMENTAL — SIMULAÇÃO (Binance Spot Testnet/replay); nenhum dinheiro real; não é recomendação",
        "origem_dos_dados": {
            "REAL": ["candles públicos BTCUSDT/ETHUSDT (preços e sinais)", "livro de ordens público (medição de custos, 21/12/2026)", "livro de chamadas de IA da produção (15–17/12)"],
            "SIMULADO": ["execução, taxas (0,10%/lado) e slippage (0,05%/lado) da corretora simulada", "equity/curva diária das 429 operações", "benchmarks e estratégias de baixa frequência (backtests)"],
            "SINTETICO": "nenhum dado sintético alimenta esta central (séries sintéticas só em tests/test_fc_metricas.py)",
            "janela_429": "2025-03-01 a 2026-12-15 (todo o histórico já foi consultado: exploratório); dados prospectivos (≥ 2026-12-16) NÃO usados"},
        "patrimonio": {"inicial": AUD.CAPITAL, "final": round(float(eq[-1]), 2), "retorno_liquido_pct": round(100 * (eq[-1] / AUD.CAPITAL - 1), 4), "maximo": round(float(eq.max()), 2),
                       "minimo": round(float(eq.min()), 2), "rotulo": "SIMULADO (MTM no fechamento diário 01:00 UTC)"},
        "resultado_429": {"bruto": dec["identidade_exata"]["bruto"], "taxas": dec["identidade_exata"]["taxas"], "slippage": dec["identidade_exata"]["slippage"],
                          "liquido": dec["identidade_exata"]["liquido"], "custos_acumulados": round(custos, 2), "operacoes": n_ops,
                          "auditoria": {k: aud["totais"][k]["confere"] for k in aud["totais"]} | {"recomputo_por_operacao_ok": aud["recomputo_por_operacao_ok"],
                                                                                              "curva_diaria_igual_a_capital_mais_realizado_dias": f'{aud["caixa_vs_curva_diaria"]["dias_curva_igual_a_capital_mais_realizado"]}/{aud["caixa_vs_curva_diaria"]["dias_sem_posicao_aberta"]}'}},
        "serie_mensal": serie_mensal(ops_json["operacoes"], curva),
        "risco_e_recuperacao": {"drawdown": dec["metricas_curva_diaria_(motor_unificado)"]["drawdown"], "ulcer_pct": dec["metricas_curva_diaria_(motor_unificado)"]["ulcer"],
                                "leitura": _leitura_recuperacao(dec["metricas_curva_diaria_(motor_unificado)"]["drawdown"])},
        "metricas_curva": dec["metricas_curva_diaria_(motor_unificado)"],
        "metricas_por_operacao": dec["metricas_por_operacao"],
        "estrategias_avaliadas": estrategias_avaliadas(),
        "comparacao": {"caixa_pct": 0.0, "sistema_original_pct": round(100 * (eq[-1] / AUD.CAPITAL - 1), 2), "comprar_e_manter_pct": dict(CT.COMPRAR_MANTER_PCT),
                       "leitura": _leitura_comparacao(100 * (eq[-1] / AUD.CAPITAL - 1), CT.COMPRAR_MANTER_PCT),
                       "benchmark_causal_baixa_frequencia": bench},
        "contribuicao_por_agente": {
            "429_operacoes": dec["agentes"]["contribuicao_individual"],
            "ablacao_conselho_historico_(exploratório, Holm=1,0 em todas as variantes)": json.loads((RAIZ / "docs/homologacao/dados/baixa_frequencia_agentes.json").read_text("utf-8"))["conselho_6_vozes_com_LEVELS_VISION"]["contribuicao_por_agente"],
            "rotulo": "REAL (sinais determinísticos históricos, sem IA) + SIMULADO; efeitos misturam sinal com giro/exposição; nenhum significativo"},
        "custo_por_decisao": {"execucao_por_operacao_usd": dec["frequencia"]["custo_medio_por_operacao_usd"], "execucao_por_ciclo_de_decisao_usd": round(custos / 31440, 5),
                              "ciclos_de_decisao": 31440, "IA_por_hora_reuniao_mediana_usd": 0.0010, "IA_por_hora_reuniao_media_usd": 0.0127,
                              "IA_fonte": "docs/homologacao/ECONOMIA_E_EFICIENCIA.md (livro de IA da produção, 47 horas com chamada; REAL)",
                              "IA_nas_429_operacoes": "ZERO (IA desligada no replay); benefício financeiro da IA NÃO DEMONSTRADO"},
        "evidencia_estatistica": {"bruto_por_operacao_bootstrap": dec["perderia_dinheiro_com_custo_zero"]["bootstrap_bruto_por_operacao_usd"],
                                  "psr_vs_0_curva_diaria": dec["metricas_curva_diaria_(motor_unificado)"]["psr_vs_0"],
                                  "dsr_pbo_baixa_frequencia": {"nota": "em benchmark_causal.json: DSR N=145 < 0,95 nas 3 hipóteses; PBO de família reduzida 0,33 (subestima)",
                                                               "pbo": bench.get("pbo_familia_reduzida_(lf1,lf2,lf3,sma)", "NÃO EXECUTADO")},
                                  "veredito": "SEM vantagem demonstrada; 0 estratégias aprovadas"},
        "ponto_de_equilibrio": {"custo_de_execucao": dec["estresse_de_custos"]["custo_maximo_suportavel"], "estresse": dec["estresse_de_custos"]["grade"],
                                "custo_fixo_mensal_brl_(câmbio 5,5; NÃO VERIFICADO)": {k: round(v["total"], 2) for k, v in ECO.fixos(5.5).items()},
                                "capital_vs_equilibrio_bruto_mensal_pct_(cenário_B_slippage_medido)": {str(l["capital_brl"]): l["cenarios"]["B_comprovado_IA_medida"]["equilibrio_retorno_bruto_mensal_pct"][CT.ROTULO_SLIP_1_2BPS] for l in eco["por_capital"]}},
        "limites": aud["limites"] + ["sem rota de API/painel: central apenas em arquivos (extensão somente leitura ao painel é trabalho futuro)",
                                     "custos de estresse escalam os mesmos 429 negócios (sem refazer o replay com patrimônio diferente)"],
    }
    return c


def _linha_drawdown(dd, c) -> str:
    ul = fmt(c["risco_e_recuperacao"]["ulcer_pct"])
    if not isinstance(dd, dict):
        return f"* Drawdown: {fmt(dd)}; Ulcer {ul}."
    n = c["metricas_curva"]["n_obs"]
    if dd.get("ruina"):
        return f"* **RUINA**: drawdown máximo −100,00% (equity ≤ 0 na observação {dd['indice_ruina']}); sem recuperação; Ulcer {ul}."
    return (f"* Drawdown máximo {100 * dd['max_drawdown']:.2f}%; duração submersa máxima {dd['duracao_max_submersa_obs']} dias (de {n}); "
            f"**recuperado: {'sim' if dd['recuperado'] else 'NÃO'}**; Ulcer {ul}.")


def _linha_equilibrio(ce: dict) -> str:
    base = f"* Custo de execução máximo suportável: **{ce['status']}**"
    if ce["status"] == "EXISTE":
        return base + f" (múltiplo dos custos oficiais: {fmt(ce['multiplo'], '.3f')}×)."
    return base + f". {ce.get('motivo', '')} Estimativa pontual bruto/custo = {fmt(ce.get('estimativa_pontual_bruto_sobre_custo'), '.3f')}×."


def md(c: dict) -> str:
    r, p = c["resultado_429"], c["patrimonio"]
    dd = c["risco_e_recuperacao"]["drawdown"]
    mc, mo = c["metricas_curva"], c["metricas_por_operacao"]
    br = lambda x: f"{x:.2f}".replace(".", ",")
    L = ["# Central Financeira (experimental)", "",
         f"> {c['rotulo']}. Gerada por `research/homologacao/controladoria/fc_central.py`; dados em `research/homologacao/controladoria/central_financeira.json`.", "",
         "## Origem dos dados", "",
         "* **REAL:** candles e livro públicos da Binance; livro de IA da produção (15–17/12/2026).",
         "* **SIMULADO:** execução, taxas, slippage e patrimônio da corretora simulada; backtests de baixa frequência.",
         "* **SINTÉTICO:** nenhum (séries sintéticas só em testes unitários).", "",
         "## Patrimônio e resultado (429 operações, 01/03/2025 a 15/12/2026)", "",
         "| Item | Valor (US$) | Rótulo |", "|---|---|---|",
         f"| Capital inicial | {p['inicial']:,.2f} | SIMULADO |", f"| Patrimônio final | {p['final']:,.2f} ({p['retorno_liquido_pct']:+.2f}%) | SIMULADO |",
         f"| Resultado bruto (preço de referência) | {r['bruto']:,.2f} | SIMULADO |", f"| Taxas ({br(100 * CT.TAXA_LADO)}%/lado) | {r['taxas']:,.2f} | SIMULADO |",
         f"| Slippage ({br(100 * CT.SLIP_SIMULADOR_LADO)}%/lado, premissa do simulador) | {r['slippage']:,.2f} | SIMULADO |", f"| **Líquido** | **{r['liquido']:,.2f}** | SIMULADO |",
         f"| Custos acumulados (taxas + slippage) | {r['custos_acumulados']:,.2f} | SIMULADO |", "",
         f"Auditoria: totais conferem com os registros = {all(v is True for k, v in r['auditoria'].items() if isinstance(v, bool))}; curva diária = capital + realizado em {r['auditoria']['curva_diaria_igual_a_capital_mais_realizado_dias']} dias sem posição aberta.", "",
         "## Risco e recuperação (curva diária)", "",
         _linha_drawdown(dd, c),
         f"* Sharpe {fmt(mc['sharpe'])}; Sortino {fmt(mc['sortino'])}; Calmar {fmt(mc['calmar'])}; PSR(>0) {fmt(mc['psr_vs_0'], '.3f')}. Por operação: acerto {fmt(100 * mo['taxa_acerto'] if M.calculavel(mo['taxa_acerto']) else mo['taxa_acerto'], '.1f', suf='%')}, profit factor {fmt(mo['profit_factor'], '.3f')} (bruto {fmt(mo['profit_factor_bruto'], '.3f')}), expectativa líquida US$ {fmt(mo['expectativa'])}.", "",
         "## Evolução mensal (por mês de saída)", "", "| Mês | Op. fechadas | Líquido mês | Bruto acum. | Custos acum. | Líquido acum. | Patrimônio fim do mês |", "|---|---|---|---|---|---|---|"]
    for m in c["serie_mensal"]:
        L.append(f"| {m['mes']} | {m['operacoes_fechadas']} | {m['liquido_mes']} | {m['bruto_acum']} | {m['custos_acum']} | {m['liquido_acum']} | {m['patrimonio_fim_do_mes_(MTM)']} |")
    L += ["", "## Estratégias avaliadas", "", "| Id | Veredito | Retorno líquido histórico | Queda máx. | Observação |", "|---|---|---|---|---|"]
    for e in c["estrategias_avaliadas"]["lista"]:
        L.append(f"| {e['id']} | {e['veredito']} | {e.get('retorno_liquido_pct_historico', e.get('resultado_liquido_usd', '—'))} | {e.get('queda_maxima_pct', '—')} | {e.get('nome', '')} |")
    L += ["", f"Aprovadas: {len(c['estrategias_avaliadas']['aprovadas'])}. Todas exploratórias (histórico inteiro já consultado).", "",
          "## Comparação", "", "| Alternativa | Retorno no período | Rótulo |", "|---|---|---|", "| Caixa | 0,00% | — |", f"| Sistema original | {c['comparacao']['sistema_original_pct']:+.2f}% | SIMULADO |",
          "| Comprar e manter BTC / ETH | " + " / ".join(f"{v:+.2f}%".replace("-", "−").replace(".", ",") for v in c["comparacao"]["comprar_e_manter_pct"].values()) + " | REAL |", ""]
    b = c["comparacao"]["benchmark_causal_baixa_frequencia"]
    if "estrategias" in b:
        L += ["Baixa frequência (diário 2019–2026, em amostra): diferença média diária da estratégia contra o B&H de mesma exposição média (pb/dia; IC95%):", "",
              "| Estratégia | A retrospectivo original | B retrospectivo rebalanceado | C causal (pós-aquecimento) |", "|---|---|---|---|"]
        for h, v in b["estrategias"].items():
            f = lambda k: f"{v[k]['dif_media_diaria_pb']:.2f} [{v[k]['ic95_pb'][0]:.2f}; {v[k]['ic95_pb'][1]:.2f}]"
            L.append(f"| {h.upper()} | {f('A_retrospectivo_original')} | {f('B_retrospectivo_rebalanceado')} | {f('C_causal_pos_aquecimento')} |")
        L.append("")
    L += ["## Contribuição por agente", "",
          "* Nas 429 operações: **NÃO CALCULÁVEL** (24 agentes e núcleo de 6 módulos decidiram igual em 31.440 ciclos; sem votos por agente registrados).",
          "* Ablação histórica do conselho (diário; sinais reais; efeito líquido em pontos percentuais; **nenhum significativo, Holm = 1,0**):", "",
          "| Agente | Contribuição líquida (pp) | Δ operações |", "|---|---|---|"]
    for k, v in c["contribuicao_por_agente"]["ablacao_conselho_historico_(exploratório, Holm=1,0 em todas as variantes)"].items():
        L.append(f"| {k} | {v['contribuicao_liquida_pp']:+.2f} | {v['delta_operacoes']:+d} |")
    cd = c["custo_por_decisao"]
    L += ["", "## Custo por decisão", "",
          f"* Execução: US$ {cd['execucao_por_operacao_usd']:.3f} por operação; US$ {cd['execucao_por_ciclo_de_decisao_usd']:.4f} por ciclo de decisão ({cd['ciclos_de_decisao']:,} ciclos). IA nas 429 operações: zero (desligada).",
          f"* IA em produção (REAL): mediana US$ {cd['IA_por_hora_reuniao_mediana_usd']:.4f} e média US$ {cd['IA_por_hora_reuniao_media_usd']:.4f} por hora-reunião; benefício financeiro da IA NÃO DEMONSTRADO.", "",
          "## Evidência estatística", "",
          f"* Bruto por operação: média US$ {c['evidencia_estatistica']['bruto_por_operacao_bootstrap']['media']:.3f}, IC95% [{c['evidencia_estatistica']['bruto_por_operacao_bootstrap']['ic95'][0]:.2f}; {c['evidencia_estatistica']['bruto_por_operacao_bootstrap']['ic95'][1]:.2f}] (" + ("inclui zero" if c['evidencia_estatistica']['bruto_por_operacao_bootstrap']['ic95'][0] <= 0 <= c['evidencia_estatistica']['bruto_por_operacao_bootstrap']['ic95'][1] else "NÃO inclui zero") + ").",
          "* Veredito: " + c["evidencia_estatistica"]["veredito"] + ".", "",
          "## Ponto de equilíbrio", "",
          _linha_equilibrio(c['ponto_de_equilibrio']['custo_de_execucao']), "",
          "| Múltiplo dos custos | Líquido (US$) | Retorno |", "|---|---|---|"]
    for g in c["ponto_de_equilibrio"]["estresse"]:
        L.append(f"| {g['multiplo_dos_custos_oficiais']}× | {g['liquido']:,.2f} | {g['retorno_liquido_pct']:.2f}% |")
    L += ["", "Piso de retorno BRUTO mensal para cobrir custo fixo + execução (cenário B: VPS + IA medida; slippage medido máx. 1,2 bps, OTIMISTA frente aos 5 bps do simulador; câmbio 5,5 NÃO VERIFICADO), por capital em R$: " +
          "; ".join(f"{k}: {v:.2f}%" for k, v in c["ponto_de_equilibrio"]["capital_vs_equilibrio_bruto_mensal_pct_(cenário_B_slippage_medido)"].items()) + ".", "",
          "## Limites", ""] + [f"* {x}" for x in c["limites"]]
    return "\n".join(L) + "\n"


def main():
    c = montar()
    (AQUI / "central_financeira.json").write_text(json.dumps(M.para_json(c), ensure_ascii=False, indent=1) + "\n", "utf-8")
    (RAIZ / "docs/homologacao/CENTRAL_FINANCEIRA.md").write_text(md(c), "utf-8")
    print("ok", c["resultado_429"]["liquido"])


if __name__ == "__main__":
    main()
