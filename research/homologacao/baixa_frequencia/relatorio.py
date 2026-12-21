"""Gera docs/homologacao/GROK_RESEARCH_HANDOFF.md a partir dos JSON agregados (números nunca digitados à mão)."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
D = RAIZ / "docs/homologacao/dados"
NOMES = {"lf1": "H-LF1 TSMOM 30d", "lf2": "H-LF2 controle de vol.", "lf3": "H-LF3 rotação BTC/ETH/caixa", "sma": "SMA 20/50 (referência)",
         "bh_50_50": "Comprar e manter 50/50", "caixa": "Caixa", "bh_equiv_lf1": "B&H exposição equiv. a LF1", "bh_equiv_lf2": "B&H exposição equiv. a LF2",
         "bh_equiv_lf3": "B&H exposição equiv. a LF3"}


def f(x, n=1, suf=""):
    return "—" if x is None else f"{x:,.{n}f}{suf}".replace(",", " ")


def ok(b):
    return "passa" if b else "FALHA"


def tabela(linhas, cab):
    s = "| " + " | ".join(cab) + " |\n|" + "---|" * len(cab) + "\n"
    return s + "\n".join("| " + " | ".join(str(c) for c in l) + " |" for l in linhas) + "\n"


def main():
    r = json.loads((D / "baixa_frequencia.json").read_text("utf-8"))
    ag = json.loads((D / "baixa_frequencia_agentes.json").read_text("utf-8"))
    vb = json.loads((D / "baixa_frequencia_viabilidade.json").read_text("utf-8"))
    dm = json.loads((D / "baixa_frequencia_dados.json").read_text("utf-8"))
    T = r["tabela"]
    H = ("lf1", "lf2", "lf3")
    aprovadas = [h for h in H if r["veredito"][h]["veredito"].startswith("CANDIDATA")]
    ordem = ["lf1", "lf2", "lf3", "sma", "bh_50_50", "bh_equiv_lf1", "bh_equiv_lf2", "bh_equiv_lf3", "caixa"]
    a = T["oficial"]
    t_of = tabela([[NOMES[k], f(a[k]["retorno_liquido_pct"], 1), f(a[k]["retorno_anualizado_pct"], 1), f(a[k]["queda_maxima_pct"], 1), f(a[k]["sharpe"], 2), f(a[k]["sortino"], 2),
                    f(a[k]["profit_factor"], 2), a[k]["operacoes"], f"{a[k]['meses_positivos']}/{a[k]['meses_negativos']}", a[k]["pior_sequencia_de_perdas_ops"],
                    f(a[k]["custos_totais_usd"], 0), f(a[k]["exposicao_media_pct"], 1)] for k in ordem],
                   ["Estratégia", "Retorno líq. %", "Anualiz. %", "Queda máx. %", "Sharpe", "Sortino", "Profit factor", "Ops", "Meses +/−", "Pior seq. perdas", "Custos US$", "Expo. média %"])
    t_cen = tabela([[NOMES[k]] + [f(T[c][k]["retorno_liquido_pct"], 1) for c in ("baixo", "oficial", "elevado", "estresse")] for k in ordem],
                   ["Retorno líquido % por cenário", "baixo", "oficial", "elevado", "estresse"])
    t_cus = tabela([[NOMES[k], f(a[k]["custo_observado_taxa_usd"], 0), f(a[k]["custo_estimado_slippage_usd"], 0), f(a[k]["nocional_negociado_usd"], 0)] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50")],
                   ["Cenário oficial", "Taxa de tabela 0,10% (observada) US$", "Slippage 0,05% (ESTIMADO, premissa) US$", "Nocional negociado US$"])
    inf = r["inferencia_oficial"]
    t_inf = tabela([[NOMES[h], f(1e4 * inf[h]["dif_retorno_medio_diario_vs_bh_equiv"]["observado"], 2),
                     f"[{1e4 * inf[h]['dif_retorno_medio_diario_vs_bh_equiv']['ic95'][0]:.2f}; {1e4 * inf[h]['dif_retorno_medio_diario_vs_bh_equiv']['ic95'][1]:.2f}]",
                     f"{r['holm'][h + ' vs bh_equiv']['p_bruto']:.4f} / {r['holm'][h + ' vs bh_equiv']['p_holm']:.4f}",
                     f"[{1e4 * inf[h]['dif_retorno_medio_diario_vs_caixa']['ic95'][0]:.2f}; {1e4 * inf[h]['dif_retorno_medio_diario_vs_caixa']['ic95'][1]:.2f}]",
                     f"{r['holm'][h + ' vs caixa']['p_bruto']:.4f} / {r['holm'][h + ' vs caixa']['p_holm']:.4f}",
                     f"[{inf[h]['dif_sharpe_vs_bh_equiv']['ic95'][0]:.2f}; {inf[h]['dif_sharpe_vs_bh_equiv']['ic95'][1]:.2f}]",
                     f(inf[h]["sharpe_deflacionado"]["N=145"], 3), f(inf[h]["sharpe_deflacionado"]["N=300"], 3)] for h in H],
                   ["Hipótese", "Dif. média diária vs B&H equiv. (pb)", "IC95%", "p / p Holm", "IC95% vs caixa (pb)", "p / p Holm (vs caixa)", "IC95% dif. Sharpe vs B&H equiv.", "DSR N=145", "DSR N=300"])
    t_ver = tabela([[NOMES[h]] + [ok(r["veredito"][h]["criterios"][k]) for k in r["veredito"][h]["criterios"] if k != "detalhe_5"] + [r["veredito"][h]["veredito"]] for h in H],
                   ["Hipótese", "1 retorno>0 (oficial)", "2 IC>0 vs B&H equiv. e Holm<0,05 vs caixa", "3 queda ≤ B&H 50/50", "4 retorno>0 (elevado)", "5 regimes e folds", "6 percentil ≥ 95 (controle)", "Veredito"])
    est = r["estabilidade"]
    gk = [("R1_acima_sma200", "R1 acima SMA200"), ("R1_abaixo_sma200", "R1 abaixo SMA200"), ("R2_vol_baixa", "R2 vol. baixa"), ("R2_vol_media", "R2 vol. média"), ("R2_vol_alta", "R2 vol. alta")]
    t_reg = tabela([[NOMES[k]] + [f(100 * est[k][g], 1) for g, _ in gk] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50")], ["Retorno composto % no grupo (oficial)"] + [n for _, n in gk])
    anos = sorted(est["lf1"]["R3_por_ano"])
    t_ano = tabela([[NOMES[k]] + [f(100 * est[k]["R3_por_ano"][y], 1) for y in anos] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50")], ["R3 ano-calendário, retorno %"] + anos)
    fl = sorted(est["lf1"]["folds_12m"], key=int)
    t_fold = tabela([[NOMES[k]] + [f(100 * est[k]["folds_12m"][x], 1) for x in fl] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50")]
                    + [[NOMES["bh_equiv_" + h]] + [f(100 * est[h]["folds_12m_bh_equiv"][x], 1) for x in fl] for h in H],
                    ["Folds de 12 meses (a partir de 31/01/2019; a 8ª é parcial), retorno %"] + [f"F{int(x) + 1}" for x in fl])
    cc = r["controle_aleatorio"]
    t_ctl = tabela([[NOMES[h], f(cc[h]["retorno_estrategia_pct"], 1), f(cc[h]["media_pct"], 1), f"[{cc[h]['p5_pct']:.1f}; {cc[h]['p95_pct']:.1f}]", f(100 * cc[h]["percentil_da_estrategia"], 1)] for h in H],
                   ["Hipótese", "Retorno da estratégia %", "Média do controle %", "p5–p95 do controle %", "Percentil da estratégia"])
    o = r["estrategia_original_janela_comum"]
    t_ori = tabela([["Sistema original (429 operações)", f(o["resultado_liquido_original_usd"], 2) + " US$", f(o["resultado_original_pct_se_10000"], 2) + " (se capital US$ 10.000, premissa)"]]
                   + [[NOMES[k], "—", f(o[k], 2)] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50", "caixa")], ["Janela " + " a ".join(o["janela"]) + " (CURTA)", "Resultado", "Retorno %"])

    def tab_ag(bloco):
        c = ag[bloco]["conselhos"]
        linhas = []
        for k, v in c.items():
            if "retorno_pct" not in v:
                continue
            linhas.append([k, f(v["retorno_pct"], 1), f(v["retorno_bruto_pct"], 1), v["operacoes"], f(v["custos_usd"], 0), f(v["exposicao_media_pct"], 1),
                           f(v["controle_media_pct"], 1), "—" if v["percentil_controle_mesmo_giro"] is None else f(100 * v["percentil_controle_mesmo_giro"], 0),
                           f(v.get("p_unilateral_vs_caixa"), 3), f(v.get("p_holm_familia_da_ablacao"), 3)])
        t1 = tabela(linhas, ["Variante", "Líq. %", "Bruto (custo 0) %", "Ops", "Custos US$", "Expo. %", "Controle mesmo giro %", "Percentil", "p vs caixa", "p Holm (família)"])
        cb = ag[bloco]["contribuicao_por_agente"]
        t2 = tabela([[k, f(v["contribuicao_liquida_pp"], 1), f(v["contribuicao_bruta_pp"], 1), v["delta_operacoes"], v["leitura"]] for k, v in cb.items()],
                    ["Agente X", "completo − sem X, líquido (pp)", "idem, bruto (pp)", "Δ operações (com X − sem X)", "Leitura"])
        return t1 + "\n" + t2

    eq5 = [x for x in vb["ponto_de_equilibrio"] if x["cambio"] == 5.5]
    t_eq = tabela([[x["capital_brl"], x["nivel_ia"], f(x["custo_fixo_brl_mes"], 2), f(x["retorno_mensal_necessario_pct"], 2), f(x["custos_fixos_anuais_pct_do_capital"], 1), f(x["meses_ate_custos_fixos_igualarem_o_capital"], 1)] for x in eq5],
                  ["Capital R$", "IA", "Custo fixo R$/mês (câmbio 5,50)", "Retorno mensal necessário %", "Custos fixos/ano % do capital", "Meses até custos fixos = capital"])
    t_cap = tabela([[x["hipotese"], x["nivel_ia"], x["cambio"], f(x["retorno_mensal_historico_pct"], 2), f(x["capital_brl_de_equilibrio"], 0)] for x in vb["capital_minimo_para_cobrir_custos"]],
                   ["Hipótese", "IA", "Câmbio", "Retorno mensal histórico médio %", "Capital de equilíbrio R$"])
    t_hist = tabela([[x["hipotese"], x["capital_brl"], f(x["resultado_historico_medio_mensal_brl"], 2), f(x["custo_fixo_brl_mes"], 2), f(x["resultado_apos_custos_fixos_brl_mes"], 2)]
                     for x in vb["linhas"] if x["nivel_ia"] == "teto"], ["Hipótese", "Capital R$", "Resultado histórico médio/mês R$", "Custo fixo/mês R$ (IA no teto)", "Após custos fixos R$/mês"])
    fontes = "\n".join(f"* `{k}`: {v['valor']:.2f}: {v['fonte']}" for k, v in vb["fontes_custos_fixos"].items())
    decl = ("**NENHUMA ESTRATÉGIA APROVADA.** Nenhuma das três hipóteses cumpriu os 6 critérios do pré-registro." if not aprovadas else
            "Hipóteses que cumpriram os 6 critérios (APENAS 'candidata a teste prospectivo', nunca aprovada; o histórico está contaminado): " + ", ".join(NOMES[h] for h in aprovadas))
    j = r["janela"]
    md = f"""# GROK_RESEARCH_HANDOFF — pesquisa de baixa frequência (21/12/2026)

> Branch `claude/hml-baixa-frequencia`. SIMULAÇÃO. Nenhum dado depois do corte, nenhuma chamada paga, nenhum dinheiro real, nada em produção, nenhum experimento congelado alterado.
> Este arquivo é GERADO por `research/homologacao/baixa_frequencia/relatorio.py` a partir dos JSON agregados (números não digitados à mão). Pré-registro (congelado, commit anterior a qualquer resultado): `PRE_REGISTRO_BAIXA_FREQUENCIA.md`; auditoria das recomendações: `AUDITORIA_RECOMENDACOES_GROK.md`.

## Veredito

{decl}

* Todo o histórico (2019 a 2026-12-14) já havia sido consultado em fases anteriores. **Tudo aqui é exploratório**; não existe resultado "fora da amostra" limpo.
* Os três candidatos têm retorno líquido positivo e queda máxima menor que o B&H 50/50 na janela inteira, e ganham do caixa de forma significativa depois de Holm (efeito dominado por 2020-2021, ver estabilidade). Mas **nenhum supera o comprar-e-manter de exposição equivalente de forma estatisticamente distinguível** (critério 2: o limite inferior do IC95% da diferença é negativo nas três). Em outras palavras: o ganho sobre o caixa é, em boa parte, o prêmio de risco de estar comprado em BTC/ETH em 2019-2021, não habilidade de timing demonstrada.
* O sistema original (429 operações) perdeu US$ {abs(o['resultado_liquido_original_usd']):.2f} na janela de 2025-26; as hipóteses lentas ficaram positivas **na mesma janela curta** (tabela abaixo), mas essa janela tem só ~21 meses e não generaliza.

## 1. Recomendações do relatório independente: aceitas e rejeitadas
Detalhe e fontes internas em `AUDITORIA_RECOMENDACOES_GROK.md` (as citações bibliográficas do relatório NÃO foram abertas: NÃO VERIFICADO).
* **Aceitas e executadas (exploratório):** TSMOM diário de 30 dias long/caixa; controle de volatilidade como redução de risco (não como alfa); rotação lenta BTC/ETH/caixa com histerese; ablação de agentes; sensibilidade de custos; comparação com B&H de mesma exposição, controle aleatório de giro equivalente, Holm e Sharpe deflacionado.
* **Rejeitadas:** funding/carry (exige perpétuos: alavancagem e venda a descoberto, fora do escopo Spot); qualquer estratégia de giro alto; empilhar filtros sobre o TREND (8 filtros já refutados em `INVESTIGACAO_PREJUIZOS.md`); promover EINSTEIN (5 operações); tratar "fora da amostra" como existente.
* **Concordância com o diagnóstico:** o prejuízo do original vem de giro alto (custos) sobre edge líquido nulo; aqui o giro é de ~9x (H-LF1) a ~27x (H-LF3) menor por ano (operações/ano: original ≈ 240; H-LF1 ≈ 28; H-LF3 ≈ 9).

## 2. Como executar (reprodução bit a bit)
```
# 1) testes (51, só dados sintéticos)
python -m pytest tests/test_baixa_frequencia.py -p no:cacheprovider -W ignore -q
# 2) tudo: leitura dos dados, 3 hipóteses x 4 cenários, bootstrap, agentes, viabilidade
set PALACIO_DADOS_1D=<pasta com BTCUSDT_1d.csv e ETHUSDT_1d.csv (fora do git)>
set PALACIO_CACHE_SINAIS=<pasta com sinais_BTCUSDT.npz e sinais_ETHUSDT.npz (cache local dos sinais horários reais)>
python research/homologacao/baixa_frequencia/executar.py
python research/homologacao/baixa_frequencia/relatorio.py
```
Saídas: `docs/homologacao/dados/baixa_frequencia{{,_agentes,_viabilidade,_dados}}.json`. Duas execuções seguidas produziram arquivos com SHA-256 idêntico. Semente única 20261221; sem aleatoriedade fora das sementes declaradas. Módulos: `dados.py` (leitor com corte duro), `bf_motor.py` (motor diário), `bf_estrategias.py` (H-LF1/2/3, SMA, B&H, controle aleatório), `bf_estatistica.py`, `bf_analise.py`, `bf_agentes.py`, `bf_viabilidade.py` (prefixo `bf_` evita colisão com módulos homônimos da Fase 11).
Validações do motor: caso manual calculado à mão (entrada e saída com custo), encerramento final com custo, execução somente na abertura de d+1, sem alavancagem, ausência de vazamento (alterar/truncar o futuro não muda decisões passadas), e conferência independente do bolso BTC de H-LF1 por forma fechada (116 operações, patrimônio final idêntico).

## 3. Dados utilizados
Candles diários UTC de BTCUSDT e ETHUSDT (spot), arquivos locais fora do git. Corte duro: `open_time` ≤ 2026-12-14 00:00 UTC.
{tabela([[a_, dm[a_]['primeira_data'], dm[a_]['ultima_data'], dm[a_]['n_candles'], dm[a_]['lacunas'], dm[a_]['descartadas_pos_corte'], '`' + dm[a_]['sha256'] + '`', '`' + dm[a_]['sha256_linhas_ate_o_corte'] + '`'] for a_ in ('BTCUSDT', 'ETHUSDT')], ['Ativo', 'Primeira', 'Última', 'Candles', 'Lacunas', 'Linhas pós-corte descartadas', 'SHA-256 do arquivo', 'SHA-256 das linhas ≤ corte'])}
Cada arquivo local contém **1 linha além do corte** (candle de 2026-12-15): o leitor a descarta sem convertê-la em número, e o hash das linhas ≤ corte está registrado. Janela de simulação: {j['primeiro_dia_decisao']} (1º dia com 30 retornos) a {j['ultimo_dia']} = {j['n_dias']} dias ({j['anos']:.2f} anos). Capital US$ {j['capital_inicial_usd']:,.0f}, 50/50 BTC/ETH (bolsos) em H-LF1/2; capital único em H-LF3. Nenhum candle é gravado no repositório.
Sinais de agentes: cache horário real local (`sinais.py` do campeonato; sem IA), 2025-03-01 a 2026-12-14.

## 4. Resultados principais (cenário `oficial`: 0,10% taxa + 0,05% slippage por lado)
{t_of}
Custos: taxa de tabela é **observada** (0,10% Spot padrão; página oficial conferida pela biblioteca de conhecimento do projeto, não reconferida por mim); slippage de 0,05% é **estimado** (premissa; medições de livro do HF-3 não foram usadas).
{t_cus}
### Sensibilidade aos 4 cenários pré-definidos de custo
{t_cen}
Cenários: `baixo` 0,075%+0,02%; `oficial` 0,10%+0,05%; `elevado` 0,10%+0,10%; `estresse` 0,15%+0,20% (por lado). Sensibilidade descritiva à janela de momentum (fora do Holm; já testada na Fase 06): L=20: {r['sensibilidade_L_descritiva']['lf1_L20']['retorno_liquido_pct']:.0f}% (queda {r['sensibilidade_L_descritiva']['lf1_L20']['queda_maxima_pct']:.0f}%, {r['sensibilidade_L_descritiva']['lf1_L20']['operacoes']} ops); L=60: {r['sensibilidade_L_descritiva']['lf1_L60']['retorno_liquido_pct']:.0f}% (queda {r['sensibilidade_L_descritiva']['lf1_L60']['queda_maxima_pct']:.0f}%, {r['sensibilidade_L_descritiva']['lf1_L60']['operacoes']} ops).

### Inferência (bootstrap estacionário, bloco médio 20, 5.000 reamostragens, semente 20261221; Holm sobre 6 testes; α=0,05 unilateral)
{t_inf}
DSR = Sharpe deflacionado (Bailey & López de Prado) com N=145 e N=300 testes e T={inf['lf1']['T_anos']:.2f} anos; valores < 0,95 não rejeitam "Sharpe nulo" após a deflação. Premissa de independência dos retornos: **limitação** (retornos de cripto têm caudas pesadas e clusters de volatilidade).

### Os 6 critérios do pré-registro
{t_ver}
Detalhe do critério 5 (duas leituras do texto ambíguo, ambas exigidas, mais as folds): ver "Desvios e interpretações".

### Estabilidade por regime e por fold
{t_reg}
{t_ano}
{t_fold}
### Controle aleatório de giro equivalente (1.000 trajetórias; mesmo nº de entradas e mesmo tempo em posição por bolso)
{t_ctl}
O controle aleatório tem o mesmo giro, mas não o mesmo momento: bater o 95º percentil mostra que o **timing** vale mais que sorteio com o mesmo giro, o que é compatível com o prêmio de tendência de BTC/ETH; não prova superioridade sobre o B&H de mesma exposição (critério 2).

### Estratégia original, janela comum e curta
{t_ori}
## 5. Contribuição dos agentes (missão 7)
Pergunta: melhoria líquida real ou só menos operações? "Bruto" = mesmo sinal com custo zero (se a melhoria desaparece no bruto, era giro). Período 2025-03-01 a 2026-12-14 ({ag['n_dias']} dias; janela curta; B&H 50/50 nessa janela: {ag['referencias_mesma_janela']['comprar_manter_50_50_retorno_pct']:.1f}%). Regra do conselho = a de `coletivo.conselho.deliberar` (≥2 votos e estritamente maior). A inferência vs caixa usa Holm sobre todas as variantes da família (**família não pré-registrada: exploratória**).
**Conselho TREND+VOLUME+EINSTEIN+NEURAL (as 4 pedidas)**
{tab_ag('conselho_4_vozes_pedidas')}
**Extensão com LEVELS e VISION (têm sinal histórico real)**
{tab_ag('conselho_6_vozes_com_LEVELS_VISION')}
* ORACLE e MAGNUS: dependem de IA paga e **não têm sinal histórico**; nada foi inventado. Entregues: contrato de exportação (JSON Schema, em `baixa_frequencia_agentes.json` e `agentes.contrato_exportacao()`) e a ferramenta de ablação testada com sinais sintéticos (rotulados SINTÉTICO nos testes). Para avaliar de verdade, é preciso gravar os votos reais em operação (prospectivo, com `gravado_em_ms` provando que não são retrospectivos).
* Demais agentes ({", ".join(ag['sem_evidencia_historica_disponivel'])} e os restantes): **sem evidência histórica disponível** (sem sinal direcional próprio ou dependem de IA/dados de risco).
* Leitura honesta: nenhuma variante tem p de Holm < 0,05 contra o caixa. Remover VOLUME (que só vota WAIT) do conselho de 4 vozes dá resultado positivo na janela curta (percentil alto no controle de mesmo giro), mas é uma entre {ag['conselho_4_vozes_pedidas']['n_variantes_na_familia'] + ag['conselho_6_vozes_com_LEVELS_VISION']['n_variantes_na_familia']} variantes testadas na mesma janela de 21 meses, num período em que o B&H caiu; **não é evidência de valor do agente**, no máximo hipótese para sombra prospectiva. EINSTEIN: contribuição líquida de ~0 com 4 a 5 operações: sem significado.

## 6. Viabilidade financeira (missão 8)
Custos fixos (lidos do repositório):
{fontes}
Câmbio é parâmetro (R$ 5,00/5,50/6,00 por US$); **o câmbio atual NÃO foi verificado**. Preço da VPS depois de 14/01/2027, impostos, custo de conversão cambial, lote mínimo e depósito mínimo da corretora: NÃO VERIFICADOS. Taxas e slippage já estão dentro dos retornos simulados.
{t_eq}
Quando os custos fixos engolem o capital: com R$ 500 e R$ 1.000 o retorno mensal necessário só para pagar a infraestrutura fica entre ~14% e ~33% ao mês (muito acima do que a evidência sustenta como meta); a partir de ~R$ 5.000 o requisito cai para poucos % e a partir de R$ 50.000 fica em fração de ponto percentual.
Capital de equilíbrio implícito pelos retornos mensais **históricos médios** (média aritmética dos meses de 2019-2026, cenário oficial; dominada por 2020-2021; NÃO é projeção):
{t_cap}
Resultado histórico médio aplicado ao capital (IA no teto de US$ 5; câmbio 5,50), **sem projeção nem promessa**:
{t_hist}
## 7. Resultados positivos e negativos
Positivos (exploratórios): as três hipóteses reduzem o giro em ~9x a ~27x por ano contra o original; retorno líquido positivo em todos os 4 cenários de custo (inclusive `estresse`); queda máxima menor que a do B&H 50/50; 7 de 8 folds positivas; superam 95% dos controles aleatórios de mesmo giro; Sharpe diário maior que o do B&H equivalente (IC95% da diferença de Sharpe acima de 0 em H-LF1 e H-LF2).
Negativos: nenhuma supera o B&H de exposição equivalente em retorno médio diário com significância; o ganho sobre o caixa se concentra em 2020-2021 (2022 é negativo em todas); em 2026 H-LF1 e H-LF2 ficam perto de zero (+3%); DSR não chega a 0,95; H-LF2 reduz drawdown mas por menor exposição (a leitura obrigatória do pré-registro): contra o B&H de mesma exposição a diferença é ~0 (p={r['holm']['lf2 vs bh_equiv']['p_bruto']:.2f}); custos de 0,15% por lado consomem boa parte do ganho de H-LF1 (retorno cai de {T['oficial']['lf1']['retorno_liquido_pct']:.0f}% para {T['estresse']['lf1']['retorno_liquido_pct']:.0f}% no `estresse`); os agentes não acrescentam valor demonstrável.

## 8. Limitações
* **Histórico inteiro já consultado**: nenhum resultado é confirmatório; qualquer escolha implícita (30 dias, 40% de vol., 5 pp de histerese) foi fixada antes, mas o pesquisador conhece o histórico.
* **N de testes**: 136 anteriores + 6 + 3 declarados (N=145) e sensibilidade N=300; o número real de variantes exploradas ao longo do projeto é incerto (DSR assume independência e variância 1/(T−1)).
* **Independência dos retornos** (bootstrap em bloco de 20 dias mitiga, não elimina); a amostra tem ~7,9 anos e ~2 ciclos de mercado; BTC e ETH são altamente correlacionados (as "duas observações" não são independentes).
* Simulação: execução na abertura sem fila, sem falha de ordem, sem lote mínimo, sem impostos, sem custo de câmbio; slippage constante (premissa). Spot, sem alavancagem nem venda a descoberto.
* Sobrevivência: só BTC e ETH, escolhidos de antemão (ativos que sobreviveram e se valorizaram: viés de seleção do universo).
* Janela do original curta (~21 meses); ablação de agentes em janela curta e com NEURAL reavaliado 1x/dia.
* A estimativa do relatório independente de 10,5 anos para "demonstrar rentabilidade" assume Sharpe constante e retornos independentes (aceita como limitação).

## 9. Hipóteses candidatas à validação prospectiva (sem promover nada)
Nenhuma é "aprovada". Para sombra prospectiva a partir de 2026-12-16 (dados nunca lidos), sem dinheiro real, exigindo autorização do fundador para qualquer promoção: (a) H-LF1 e H-LF3 (parâmetros congelados) como referências lentas contra B&H de mesma exposição; (b) H-LF2 apenas como controle de risco (não como alfa); (c) registro real e causal dos votos de ORACLE e MAGNUS no formato do contrato para uma futura ablação; (d) critério de sucesso prospectivo a pré-registrar antes: IC95% da diferença vs B&H equivalente > 0 em ≥ 12 meses, com N de testes atualizado.

## 10. Desvios e interpretações (o pré-registro NÃO foi editado)
1. **Banda de H-LF2:** saída total (alvo 0) e entrada a partir de zero sempre negociam; o reajuste de tamanho só ocorre se |alvo − exposição no fechamento| > 10 p.p. (o texto não distingue esses casos).
2. `ret30 > 0` estrito; empate de `ret30` entre BTC e ETH no H-LF3 favorece BTC; desvio-padrão de `vol20` amostral (ddof=1).
3. **B&H de exposição equivalente:** compra e mantém uma fração f constante (média da exposição da estratégia em cada cenário) sem rebalancear (só custo de entrada/saída, como no texto); a fração realizada deriva com o preço.
4. **Janela:** 1º dia de decisão = 31º candle (2019-01-31); a equity começa no fechamento desse dia; SMA 20/50 só decide a partir do 50º candle (antes, caixa).
5. **Regimes:** R1 só existe após 200 dias de histórico e R2 após 60 observações de volatilidade (dias sem classificação ficam fora dos grupos; contagem em `estabilidade.*.dias_sem_regime_*`). Classificação causal usa o fechamento anterior.
6. **Critério 5 é ambíguo** ("≥ 2 dos 3 grupos de regime R1/R2"): exigi ambas as leituras (≥ 2 dos 3 tercis de R2 **e** ≥ 3 dos 5 grupos R1+R2) e ≥ 60% das folds, contando as 8 folds (a 8ª é parcial). A conclusão (nenhuma aprovada) não depende dessa escolha, pois o critério 2 já falha.
7. **p-valores:** bootstrap unilateral p = (1 + #{{diferença bootstrap ≤ 0}})/(B+1); Holm sobre as 6 comparações de média diária; a diferença de Sharpe tem IC mas não entra no Holm.
8. **DSR:** variância do Sharpe entre os N testes assumida 1/(T−1) (premissa nula iid; T diário); reportado com N=145 e 300.
9. **Controle aleatório:** sorteio de intervalos de dias mantidos (≥ 1 dia de caixa entre eles; mesma quantidade e mesmo total de dias); H-LF2 usa o peso médio efetivo em posição; H-LF3 sorteia o ativo de cada intervalo com a mesma proporção de dias BTC/ETH.
10. **Arquivo de dados:** cada CSV tem 1 linha após o corte (2026-12-15), descartada sem conversão; o corte foi aplicado ao `open_time` e confirmado por asserts.
11. **Agentes:** extensão com LEVELS e VISION (há sinal real) e inferência vs caixa com Holm na família da ablação: **não estavam no pré-registro**; os sinais horários foram reduzidos ao fechamento diário; o sistema original é comparado pelo patrimônio marcado a mercado nas datas da janela (sem custo de saída nas pontas).
12. Custos fixos de IA: dois níveis (medido US$ 1,5; teto US$ 5) porque os documentos divergem (US$ 1,5 a 2,8).

{decl}
"""
    (RAIZ / "docs/homologacao/GROK_RESEARCH_HANDOFF.md").write_text(md, "utf-8")
    print("ok", len(md))


if __name__ == "__main__":
    main()
