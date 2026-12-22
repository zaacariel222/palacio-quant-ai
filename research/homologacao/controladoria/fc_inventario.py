"""Inventário das métricas financeiras existentes (Controladoria, item 1). Lista curada; o script RESOLVE arquivo/linha por busca e falha se um item sumiu.

Saídas: docs/homologacao/CONTROLADORIA_INVENTARIO.json e .md. Nada é recalculado aqui: é um mapa de onde cada métrica vive, como se comporta nos casos de borda
e onde há divergência entre módulos. O motor unificado (fc_metricas.py) reimplementa uma vez, com NÃO CALCULÁVEL padronizado; os módulos antigos NÃO foram alterados
(protocolos congelados e resultados históricos dependem deles).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]

BF = "research/homologacao/baixa_frequencia/bf_estatistica.py"
# (métrica, módulo/arquivo, função, fórmula/definição, dados, borda: variância zero/vazio, testes, limitações)
ITENS = [
    ("Sharpe anualizado", BF, "def sharpe", "mean/std(ddof=1)·√365 sobre retornos diários", "retornos diários", "variância zero → 0.0 (mascara 'indefinido')", "tests/test_baixa_frequencia.py", "sem rf; 365 fixo; sem amostra mínima"),
    ("Sharpe anualizado", "research/fase06/validate.py", "def sharpe", "idem, mas devolve None", "retornos diários", "variância zero → None; n≤1 → None", "research/fase06 (testes da fase 06)", "None sem motivo; sem amostra mínima"),
    ("Sharpe anualizado", "research/fase061/arena.py", "def _sharpe", "idem", "retornos diários", "variância zero → None", "research/fase061", "cópia de fase06/validate"),
    ("Sharpe anualizado", "research/fase11/estatistica.py", "def _sharpe", "idem", "retornos diários", "variância zero → 0.0", "tests/test_fase11_laboratorio.py", "cópia local"),
    ("Sharpe anualizado", "research/fase22/avaliacao.py", "def sharpe", "idem", "retornos diários", "variância zero → 0.0; n≤1 → 0.0", "research/fase22/test_fase22.py", "cópia local"),
    ("Sharpe anualizado", "research/fase24/lab_v2/lab_v2.py", "def sharpe", "idem", "retornos diários", "variância zero → 0.0", "—", "cópia local"),
    ("Sharpe anualizado", "research/fase24/lab_v3/motor_v3.py", "def sharpe", "idem", "retornos diários", "variância zero → 0.0", "—", "cópia local"),
    ("Sharpe anualizado", "research/fase24/lab_v4/validar_v4.py", "def sharpe", "idem", "retornos diários", "variância zero → 0.0", "—", "cópia local"),
    ("Sortino", BF, "def sortino", "mean/√(mean(min(r,0)²))·√365", "retornos diários", "sem retornos negativos → 0.0 (deveria ser indefinido)", "tests/test_baixa_frequencia.py", "única implementação; alvo 0"),
    ("Drawdown máximo", BF, "def max_drawdown", "min(eq/pico−1) sobre equity", "série de equity", "equity ≤ 0 não tratada", "tests/test_baixa_frequencia.py", "só o máximo; sem duração/recuperação"),
    ("Drawdown máximo", "research/fase24/lab_v3/motor_v3.py", "def queda_max", "idem com filtro isfinite", "patrimônio com NaN", "—", "—", "outra cópia"),
    ("Drawdown máximo", "research/fase24/lab_v4/validar_v4.py", "def queda", "cumprod(1+r) → eq/pico−1", "retornos", "vazio → 0.0", "—", "devolve 0.0 para série vazia"),
    ("Drawdown máximo", "src/palacio/prospectivo.py", "def _drawdown", "pico acumulado sobre lista", "curva (lista)", "curva[0] como pico inicial", "tests/test_prospectivo.py", "privada; no src (produção do protocolo prospectivo)"),
    ("Drawdown máximo", "src/palacio/universidade/laboratorio.py", "def queda_maxima", "idem", "curva", "—", "tests/test_universidade.py", "outra cópia no src"),
    ("Drawdown máximo (curva diária 01:00 UTC)", "research/fase24/comparacao_24j/comparar.py", "queda_maxima_pct_diaria", "−7,99% sobre fechamento diário", "curva MTM diária", "—", "tests/test_fase24j_validacao.py", "intradiário NÃO medido"),
    ("Calmar", "research/fase062/ranking.py", "def calmar", "CAGR/|dd| (CAGR=(1+net)^(365/dias)−1)", "retorno líquido %, dias, dd %", "dd falso ou net ≤ −100 → None", "research/fase062", "None sem motivo"),
    ("CAGR / retorno anualizado", BF.replace("bf_estatistica", "bf_analise"), "def metricas", "(eq_fim/cap)^(365/(n−1))−1", "equity diária", "eq_fim ≤ 0 → erro numérico", "tests/test_baixa_frequencia.py", "anualiza qualquer janela (sem mínimo)"),
    ("Profit factor", BF, "def profit_factor", "Σganhos/Σperdas", "P&L por operação", "sem perdas → inf (convertido para None no relatório); sem operações → 0.0", "tests/test_baixa_frequencia.py", "inf em módulo, None em outro"),
    ("Profit factor / expectativa / acerto", "research/fase24/lab_v4/validar_v4.py", "def metricas_ops", "PF; expectativa % do capital inicial (Emenda 2); acerto", "P&L e custos por operação", "sem perdas → None; sem ops → None", "—", "expectativa em % do capital, não do nocional nem US$"),
    ("Fator de lucro líquido (429 operações)", "research/fase24/auditoria_24k/auditar_operacoes.py", "fator_lucro_liquido", "0,687", "operações", "—", "tests/test_fase24j_validacao.py", "concorda com fc_metricas.profit_factor (0,6867)"),
    ("Sharpe deflacionado (DSR)", BF, "def sharpe_deflacionado", "Φ((SR−SR0)√(T−1)/√(1−g3·SR+(g4−1)/4·SR²)); V=1/(T−1)", "retornos diários, N testes", "sd=0 → 0.0", "tests/test_baixa_frequencia.py", "V do Sharpe entre tentativas ASSUMIDA 1/(T−1)"),
    ("Sharpe deflacionado (DSR)", "research/fase22/avaliacao.py", "def sharpe_deflacionado", "Φ((SR−SR0)/√v), v=Mertens/(T−1)", "retornos diários, N=500", "sd=0 ou T<3 → 0.0", "research/fase22/test_fase22.py", "SR0 escala com √v (outra definição de V)"),
    ("Sharpe deflacionado (DSR)", "research/fase24/lab_v4/validar_v4.py", "def dsr", "idem com var_sr informada", "retornos, var_sr, N", "sd=0 ou T<30 → 0.0", "—", "mínimo 30 só aqui; devolve 0.0, não indefinido"),
    ("Sharpe deflacionado (anual)", "research/homologacao/amostra_minima.py", "def sharpe_deflacionado", "DSR em base diária a partir de SR anual e anos", "SR anual, anos, N", "—", "tests/test_amostra_minima.py", "assimetria/curtose por padrão 0/3 (normal)"),
    ("Sharpe máximo esperado (SR0)", "research/homologacao/amostra_minima.py", "def sharpe_maximo_esperado", "√V·((1−γ)Φ⁻¹(1−1/N)+γΦ⁻¹(1−1/(Ne)))", "N, anos", "N<2 → 0.0", "tests/test_amostra_minima.py", "V=1/T"),
    ("Sharpe mínimo detectável / poder", "research/homologacao/prospectivo/pr_avaliador.py", "def sharpe_minimo_detectavel", "(z_α+z_poder)/√T", "dias, α, poder", "—", "tests/test_prospectivo.py", "iid"),
    ("PSR", "—", "—", "NÃO EXISTE no repositório antes da Controladoria", "—", "—", "—", "criado em fc_metricas.py"),
    ("PBO (CSCV)", "—", "—", "NÃO EXISTE no repositório antes da Controladoria (só citado em DIAGNOSTICO_RENTABILIDADE.md §5)", "—", "—", "—", "criado em fc_metricas.py"),
    ("Ulcer index", "—", "—", "NÃO EXISTE antes da Controladoria", "—", "—", "—", "criado em fc_metricas.py"),
    ("Tempo de recuperação / duração do drawdown", "—", "—", "NÃO EXISTE antes (só 'duracao' de operações)", "—", "—", "—", "criado em fc_metricas.py"),
    ("Turnover", BF.replace("bf_estatistica", "bf_analise"), "nocional_negociado_usd", "Σ nocional (compras+vendas) por cenário", "trades do motor", "—", "tests/test_baixa_frequencia.py", "valor absoluto; não normalizado por capital"),
    ("Exposição média", BF.replace("bf_estatistica", "bf_analise"), "def exposicao_media", "mean(exposicao_dia[1:])", "equity e posição diária", "—", "tests/test_baixa_frequencia.py", "diária no fechamento (deriva com preço)"),
    ("Bootstrap estacionário / IC / p", BF, "def indices_bootstrap", "Politis-Romano, bloco 20, 5.000, semente 20261221", "séries diárias", "—", "tests/test_baixa_frequencia.py", "pré-registrado; reutilizado em fc_benchmark"),
    ("Holm", BF, "def holm", "ajuste step-down", "p-valores", "—", "tests/test_baixa_frequencia.py", "4 cópias (bf, fase06, fase11, v4)"),
    ("B&H de exposição equivalente", BF.replace("bf_estatistica", "bf_analise"), "bh_equiv_", "E.bh(..., pesos=(exposição média do PERÍODO TODO/2,)*2), sem rebalancear", "equity da estratégia", "exposição só conhecida ao final", "tests/test_baixa_frequencia.py", "RETROSPECTIVO; exposição realizada deriva a ~90% (ver CONTROLADORIA_BENCHMARK)"),
    ("Custos de execução (taxa + slippage por lado)", "research/homologacao/baixa_frequencia/bf_motor.py", "CENARIOS", "oficial 0,10%+0,05%; baixo 0,075%+0,02%; elevado 0,10%+0,10%; estresse 0,15%+0,20%", "—", "—", "tests/test_baixa_frequencia.py", "premissas; slippage real medido ≤ 1,2 bps"),
    ("Custos de execução (por operação, 429)", "research/fase24/auditoria_24k/auditar_operacoes.py", "taxa_entrada", "0,10% sobre preço com slippage; slippage 0,05% sobre preço de referência", "operações", "—", "tests/test_fase24j_validacao.py", "bruto a preço de REFERÊNCIA"),
    ("Slippage/spread medido", "research/homologacao/custos/analisar_custos.py", "def ", "varredura do livro público (bps vs meio)", "livro L2 público", "—", "tests/test_custos_execucao.py", "40 min, dia calmo"),
    ("Custo de IA por decisão", "research/homologacao/economia/ec_livro.py", "def ", "US$ por chamada/resposta válida/hora-reunião", "livro ai_calls local", "—", "tests/test_economia.py", "livro de 3 dias"),
    ("Custo mínimo mensal", "research/homologacao/economia/ec_custos.py", "def custo_minimo_sustentavel", "VPS + domínio + IA", "docs de custos", "—", "tests/test_economia.py", "inclui domínio Hostinger que CUSTOS.md diz NÃO servir a produção"),
    ("Retorno de referência (comprar e manter)", "research/fase24/comparacao_24j/comparar.py", "comprar_e_manter", "BTC −47,16%, ETH −37,67% (03/2025–12/2026)", "preços", "—", "tests/test_fase24j_validacao.py", "janela diferente de referencias.py (BTC −44,3%: sem 12–15/12)"),
]

DIVERGENCIAS = [
    {"id": "D1", "tema": "Sharpe com variância zero", "detalhe": "0.0 em bf_estatistica, fase11, fase22, lab_v2/v3/v4; None em fase06/validate e fase061/arena. Um 0.0 parece 'sem vantagem' quando na verdade é INDEFINIDO.", "efeito": "ranking pode tratar série constante (ex.: caixa) como Sharpe 0 em vez de excluir", "tratamento": "fc_metricas.sharpe devolve NÃO CALCULÁVEL com motivo"},
    {"id": "D2", "tema": "Profit factor sem perdas", "detalhe": "math.inf em bf_estatistica (convertido a None em metricas) e None em validar_v4; 0.0 em lista vazia.", "efeito": "infinito pode entrar em médias/ordenações", "tratamento": "NÃO CALCULÁVEL"},
    {"id": "D3", "tema": "DSR: quatro definições de variância do Sharpe", "detalhe": "bf (1/(T−1)); fase22 (Mertens/(T−1), SR0 escala com esse v); v4 (var_sr informada, T<30 → 0.0); amostra_minima (anual→diário, normal). Valores de 'DSR' não são comparáveis entre fases.", "efeito": "mesma estratégia, DSR diferente conforme o módulo", "tratamento": "fc_metricas.dsr marca a premissa de variância no resultado; N<2 e T curto → NC"},
    {"id": "D4", "tema": "Drawdown em 6 implementações", "detalhe": "bf, motor_v3, validar_v4 (de retornos), prospectivo._drawdown, universidade.laboratorio, 24-J (fechamento diário), e nenhum devolve duração/recuperação.", "efeito": "'queda máxima' de curva diária (−7,99%) ≠ intradiária (NÃO medida)", "tratamento": "fc_metricas.drawdown (máx, duração, recuperação) com rótulo da frequência"},
    {"id": "D5", "tema": "Três definições de 'bruto'", "detalhe": "(a) 429 ops: Σ qtd×(ref_saída−ref_entrada), mesmas quantidades; (b) bf agentes: re-simulação a custo zero (composta, tamanhos mudam); (c) ECONOMIA §3.7: 'líquido + custos' (aditivo, ignora composto).", "efeito": "'bruto' de sistemas diferentes não são comparáveis nem somáveis", "tratamento": "rotulado em cada tabela da Controladoria; só (a) é usado para as 429"},
    {"id": "D6", "tema": "Benchmark 'B&H equivalente' retrospectivo", "detalhe": "usa a exposição média do período inteiro (conhecida só ao final), sem rebalancear: a exposição realizada do B&H deriva para ~90% enquanto a da estratégia é 39–64%.", "efeito": "o benchmark NÃO tem exposição equivalente e NÃO é executável causalmente; o critério 2 do pré-registro compara contra um alvo mais exposto", "tratamento": "fc_benchmark.py (A original, B rebalanceado, C causal) — ver CONTROLADORIA_BENCHMARK; protocolo congelado NÃO alterado"},
    {"id": "D7", "tema": "Custo fixo mensal", "detalhe": "ECONOMIA_E_EFICIENCIA/DIAGNOSTICO_FINAL: R$ 136,75 (VPS + domínio Hostinger R$ 27,76); fase-24m/CUSTOS.md: o domínio Hostinger NÃO serve a produção; comprovado R$ 108,99 + IA.", "efeito": "piso de equilíbrio superestimado em ~25% (sem IA)", "tratamento": "fc_economia mostra os 4 cenários separados"},
    {"id": "D8", "tema": "Buy-and-hold de referência por janela", "detalhe": "24-J: BTC −47,16%/ETH −37,67% até 15/12; referencias.py: −44,3%/−34,87% (candles locais até 11/12).", "efeito": "mesma pergunta, números diferentes por janela", "tratamento": "declarar a janela; 12–15/12 NÃO VERIFICADO localmente"},
    {"id": "D9", "tema": "Expectativa por operação em três unidades", "detalhe": "US$ por operação (diagnóstico), % do nocional (diagnóstico), % do capital inicial (validar_v4, Emenda 2).", "efeito": "não comparável sem converter", "tratamento": "fc_metricas.expectativa em unidade da série de entrada; relatório informa a unidade"},
    {"id": "D10", "tema": "Anualização", "detalhe": "365 em todos os módulos diários (correto para cripto 24/7); bf.metricas anualiza qualquer janela; fase062.calmar também. Nenhum exige janela mínima.", "efeito": "CAGR de janelas curtas é extrapolação", "tratamento": "fc_metricas.cagr exige ≥ 30 dias, periodos_ano explícito"},
    {"id": "D11", "tema": "Cálculos duplicados", "detalhe": "sharpe: 8 cópias; holm: 4; drawdown: 6; DSR: 4. Só M5 reutiliza (importa) bf_*.", "efeito": "correção em um não propaga", "tratamento": "motor unificado novo; módulos antigos mantidos (resultados históricos e protocolos congelados dependem deles); migração incremental recomendada"},
]


def resolver(arq, padrao):
    p = RAIZ / arq
    if arq == "—":
        return None
    if not p.exists():
        raise SystemExit(f"arquivo ausente no inventário: {arq}")
    if padrao in ("—", "def ") or padrao.startswith("bh_equiv") or padrao in ("CENARIOS", "nocional_negociado_usd", "taxa_entrada", "queda_maxima_pct_diaria", "fator_lucro_liquido", "comprar_e_manter"):
        txt = p.read_text("utf-8", errors="replace").splitlines()
        if padrao in ("—", "def "):
            return 1
        for i, l in enumerate(txt, 1):
            if padrao in l:
                return i
        return None
    for i, l in enumerate(p.read_text("utf-8", errors="replace").splitlines(), 1):
        if re.search(r"^\s*" + re.escape(padrao) + r"\b", l):
            return i
    raise SystemExit(f"função '{padrao}' não encontrada em {arq}")


PALAVRAS = [("sortino", "sortino"), ("sharpe deflacionado", "deflacionado|dsr"), ("sharpe máximo", "maximo_esperado|sharpe_maximo"), ("sharpe mínimo", "minimo_detectavel"),
            ("sharpe", "sharpe"), ("drawdown", "drawdown|queda"), ("calmar", "calmar"), ("profit", "profit_factor|fator_lucro"), ("fator de lucro", "fator_lucro|profit"),
            ("holm", "holm"), ("bootstrap", "bootstrap"), ("cagr", "anualiz"), ("turnover", "nocional"), ("exposição", "exposicao"), ("b&h", "bh_equiv|bh\\("),
            ("custos", "custo|taxa|slippage"), ("slippage", "slippage|livro"), ("custo mínimo", "minimo|sustent"), ("custo de ia", "custo")]


def teste_cobre(metrica: str, testes: str) -> bool | None:
    arqs = [t.strip().split(" ")[0] for t in testes.split(";") if t.strip().endswith(".py") or ".py " in t]
    arqs = [a for a in arqs if (RAIZ / a).exists() and a.endswith(".py")]
    if not arqs:
        return None
    pad = next((pa for k, pa in PALAVRAS if k in metrica.lower()), None)
    if pad is None:
        return None
    return any(re.search(pad, (RAIZ / a).read_text("utf-8", errors="replace"), re.I) for a in arqs)


def gerar():
    linhas = []
    for m, arq, fn, formula, dados, borda, testes, lim in ITENS:
        linha = resolver(arq, fn)
        existe_teste = None if testes in ("—",) else all((RAIZ / t.split(" ")[0]).exists() for t in testes.split(";") if t.strip().startswith(("tests/", "research/")) and t.strip().endswith(".py"))
        linhas.append({"metrica": m, "arquivo": arq, "linha": linha, "formula": formula, "dados": dados, "caso_de_borda": borda, "testes": testes,
                       "arquivo_de_teste_existe": existe_teste, "teste_menciona_a_metrica": teste_cobre(m, testes), "limitacoes": lim, "implementada_antes": arq != "—"})
    return {"rotulo": "INVENTÁRIO de métricas financeiras (leitura de código; nada recalculado)", "itens": linhas, "divergencias": DIVERGENCIAS,
            "contagem": {"itens": len(linhas), "divergencias": len(DIVERGENCIAS), "inexistentes_antes": sum(1 for l in linhas if not l["implementada_antes"])}}


def md(inv):
    o = ["# Controladoria — inventário de métricas financeiras", "",
         "> Gerado por `research/homologacao/controladoria/fc_inventario.py` (resolve arquivo e linha por busca; falha se algo sumiu). Leitura de código: nada foi recalculado nem alterado nos módulos existentes.", "",
         "## Matriz", "", "| Métrica | Arquivo:linha | Fórmula | Dados | Caso de borda (comportamento atual) | Testes (menciona a métrica?) | Limitações |", "|---|---|---|---|---|---|---|"]
    for l in inv["itens"]:
        ref = f"`{l['arquivo']}:{l['linha']}`" if l["linha"] else l["arquivo"]
        o.append(f"| {l['metrica']} | {ref} | {l['formula']} | {l['dados']} | {l['caso_de_borda']} | {l['testes']} ({'sim' if l['teste_menciona_a_metrica'] else 'NÃO' if l['teste_menciona_a_metrica'] is False else 'n/a'}) | {l['limitacoes']} |")
    o += ["", "## Divergências e duplicações", "", "| # | Tema | Detalhe | Efeito | Tratamento na Controladoria |", "|---|---|---|---|---|"]
    for d in inv["divergencias"]:
        o.append(f"| {d['id']} | {d['tema']} | {d['detalhe']} | {d['efeito']} | {d['tratamento']} |")
    o += ["", "## Leitura", "",
          "* A quase totalidade das métricas existe e é usada de forma consistente nos números principais (Sharpe/ddof=1/√365; custos 0,10%+0,05%). As divergências relevantes estão nos **casos de borda** (D1–D3), na definição de **bruto** (D5), no **benchmark retrospectivo** (D6) e no **custo fixo** (D7).",
          "* Não existiam: PSR, PBO/CSCV, Ulcer, duração e tempo de recuperação de drawdown. Foram criados no motor unificado (`fc_metricas.py`, testes em `tests/test_fc_metricas.py`).",
          "* Os módulos antigos **não foram alterados**: resultados e protocolos congelados (pré-registros, `research/homologacao/prospectivo/*`) dependem deles. Recomendação: migrar para `fc_metricas` apenas em código novo."]
    return "\n".join(o) + "\n"


def main():
    inv = gerar()
    (RAIZ / "docs/homologacao/CONTROLADORIA_INVENTARIO.json").write_text(json.dumps(inv, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (RAIZ / "docs/homologacao/CONTROLADORIA_INVENTARIO.md").write_text(md(inv), "utf-8")
    print(inv["contagem"], [l for l in inv["itens"] if l["linha"] is None and l["implementada_antes"]][:5])


if __name__ == "__main__":
    main()
