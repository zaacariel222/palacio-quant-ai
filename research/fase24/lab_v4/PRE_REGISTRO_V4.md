# Quant Lab V4 — Pré-registro (fixado ANTES de qualquer experimento do V4)

> Data: 17/12/2026. Branch `claude/fase-24-quant-lab-v4`. Armazenamento próprio: `/var/lib/palacio-v4` na VPS.
> Não toca o teste oficial de 30 dias, os parâmetros congelados do V3 nem o executor em sombra do V3. Usa somente dados públicos de mercado, sem dinheiro real e sem credenciais de negociação.
> A única informação usada para desenhar as hipóteses é a auditoria da Etapa 1 (`RELATORIO_AUDITORIA_V4.md`), feita em dados já examinados.
> Qualquer mudança neste documento depois do primeiro experimento será feita como **emenda datada**, nunca por edição silenciosa.

## 1. Dados e papéis
| Uso | Período | Status |
|---|---|---|
| Pesquisa (escolha de parâmetros, walk-forward, sensibilidade) | 2019-01-01 → 2026-12-16 | **Já examinado.** Nada calculado aqui conta como confirmação. |
| Confirmação prospectiva em sombra (V4) | candles abertos a partir da segunda-feira seguinte ao commit de `ESCOLHAS_V4.json`, nunca antes de **2027-01-11 00:00 UTC** | Inédito |

- **Universo pontual:**
  - pares USDT spot (713 pares da Fase 22 + BTC, ETH, SOL, BNB, XRP e ADA, que agora entram por serem os mais líquidos);
  - sem stablecoins/fiat nem tokens alavancados;
  - ≥ 90 candles diários e mediana de 30 dias do volume em USDT ≥ 2 milhões;
  - os 20 mais líquidos por essa mediana;
  - na confirmação, a lista é atualizada pela exchangeInfo pública.
- **Viés residual declarado:** pares listados e deslistados antes de 2018 e fora da lista da Fase 22 não entram na pesquisa.
- **Barras diárias:** decisão no fechamento, execução na abertura do dia seguinte. Rebalanceamento só no fechamento de segunda-feira (exceto saídas de risco, §3). **Sem obrigação de operar**: caixa é posição válida.
- **BTC:** referência para força relativa, regime e benchmark.

## 2. Hipóteses (grade fechada: 10 configurações + 1 combinação = 11)
| # | Hipótese (área da diretiva) | Regra (pesos-alvo antes da camada de risco) | Grade |
|---|---|---|---|
| A | Momentum absoluto e relativo + força relativa contra BTC | Entre os 20 líquidos, ordenar pelo retorno de L dias. Manter os K melhores com retorno > 0 **e** > retorno de L dias do BTC; o BTC entra se o próprio retorno for > 0. Pesos iguais. Sem candidatos, caixa. | L ∈ {30, 90}, K ∈ {3, 5} → 4 |
| B | Seguimento de tendência com peso inverso à volatilidade (o único sinal com seleção positiva na auditoria) | Ativo com fechamento > SMA_M e SMA_M subindo (> SMA_M de 5 dias antes); peso ∝ 1/vol de 30 dias, normalizado sobre os 20 líquidos (exposição ≤ 100%) | M ∈ {50, 100} → 2 |
| C | Reversão à média dentro de tendência | Ativo acima da SMA100 cujo retorno de 3 dias, dividido pela vol diária de 60 dias × √3, seja ≤ z. Compra com peso igual de 1/10 e sai após 5 dias ou quando o retorno de 3 dias voltar a > 0. **Exceção à regra semanal:** entradas e saídas diárias. | z ∈ {−1,5; −2,0} → 2 |
| D | Rompimento de volatilidade | Fechamento > máxima dos N dias anteriores **e** vol de 10 dias / vol de 60 dias > 1,2. Peso ∝ 1/vol (como B). Sai quando o fechamento fica < SMA20. Entradas diárias, saídas diárias. | N ∈ {20, 55} → 2 |
| E | Exposição dinâmica + permanência em caixa (camada comum, sem parâmetro livre) | Regime **favorável:** BTC > SMA200 **e** amplitude (fração dos elegíveis acima da SMA50) ≥ 50%, teto de exposição de 100%. **Neutro:** só uma das duas condições, teto de 50%. **Adverso:** nenhuma, 0% (caixa). | aplicada a A–D |
| F | Combinação | Média dos pesos-alvo das configurações escolhidas de A, B, C e D, depois da camada de risco | 1 |

Toda hipótese é avaliada **com** a camada de risco (§3). A versão sem a camada é registrada só como diagnóstico e nunca é escolhida.

## 3. Camada independente de risco (parâmetros fixos, não otimizados)
Módulo próprio (`risco_v4.py`), aplicado depois dos sinais e antes da execução, com testes unitários.

| Controle | Regra |
|---|---|
| Exposição total | ≤ 100% (spot, sem alavancagem) e ≤ teto do regime (E) |
| Concentração | ≤ 20% por ativo; BTC ≤ 40% |
| Correlação | Sobre a correlação de 60 dias: um ativo com correlação > 0,85 com outro já incluído (ordem de prioridade do sinal) é descartado. Se a correlação média par a par da carteira passar de 0,6, a exposição é multiplicada por 0,6 / média. |
| Volatilidade da carteira | Vol ex-ante (covariância de 60 dias, × √365) ≤ 25% a.a.; acima disso, a exposição é reduzida proporcionalmente |
| Limite de perda | Queda ≥ 10% desde o pico do patrimônio: exposição × 0,5 |
| Circuit breaker | Queda ≥ 18% desde o pico: tudo em caixa por pelo menos 7 dias e até o regime não ser adverso. Na volta, o pico de referência passa a ser o patrimônio do dia, e a exposição volta a 50% até a carteira subir 5% a partir dali. |
| Liquidez | A ordem não passa de 1% da mediana de volume diário de 30 dias para um capital de referência de US$ 100 mil; o excedente é cortado |
| Custos | Taxa de 0,15% + deslizamento de 0,05% por lado + impacto de 0,1% × √(ordem / (1% do volume mediano)), tudo cobrado sobre o valor negociado; teste adicional com custo dobrado |
| Giro | Banda de 25% em torno do alvo (fora das saídas de risco) |

## 4. Validação científica (sobre dados de pesquisa)
1. **Walk-forward ancorado:** treino desde 2019-01-01 e teste no ano seguinte, com dobras em 2021, 2022, 2023, 2024, 2025 e 2026 (até 16/12).
   - Em cada dobra, a configuração de cada hipótese é escolhida no treino pelo **Sharpe líquido mediano por ano**, com desempate pelo menor giro, **nunca pelo retorno total**.
   - O resultado fora da amostra é a concatenação das 6 dobras.
2. **Escolha final congelada:** a mesma regra aplicada a 2019–2026 inteiro. Grava `ESCOLHAS_V4.json`.
3. **Bootstrap em blocos:** circular, bloco de 20 dias, 5000 repetições. Mede a média diária fora da amostra (contra caixa) e a diferença diária contra o BTC ajustado ao risco.
4. **Múltiplas comparações:**
   - Holm sobre as 5 hipóteses (A, B, C, D, F);
   - Sharpe deflacionado (DSR) com **N = 130** tentativas acumuladas (V2 60 + 24-G cerca de 35 + V3 24 + V4 11).
5. **Sensibilidade:**
   - cada parâmetro com ±50% (L, K, M, z, N) e cada limite da camada de risco com ±25%;
   - o Sharpe precisa continuar > 0 e ≥ 50% do valor da escolha.
6. **Perturbação:**
   - retirar 10% dos ativos ao acaso (100 sorteios; o percentil 5 do Sharpe precisa ser > 0);
   - atrasar a execução em +1 dia;
   - aplicar ruído de ±0,2% nas aberturas;
   - dobrar o custo.
7. **Benchmarks:**
   - caixa (0%);
   - BTC comprar e manter;
   - BTC ajustado ao risco (exposição semanal ao BTC escalada para a mesma volatilidade realizada da estratégia);
   - cesta igual dos 20 líquidos sem rebalanceamento;
   - V3 H6 como referência interna.

## 5. Critérios de aprovação (todos obrigatórios)
**Etapa de pesquisa:** decide só se a hipótese vira **candidata** à confirmação; nunca aprova operação.
1. Sharpe líquido fora da amostra (walk-forward) > 1.
2. Queda máxima ≤ 25%.
3. Profit factor das operações fechadas, líquido, > 1,3.
4. Expectativa líquida por operação > 0, com bootstrap p < 0,05 depois de Holm.
5. Robustez:
   - retorno líquido > 0 em pelo menos 4 das 6 dobras;
   - em regime adverso (índice abaixo da SMA100), retorno anualizado ≥ −5%;
   - critérios 5 e 6 do §4 cumpridos.
6. Superior aos benchmarks em risco: Sharpe > BTC comprar e manter, > BTC ajustado ao risco e > cesta dos 20; diferença diária contra o BTC ajustado ao risco com bootstrap p < 0,05.
7. DSR > 0,95 com N = 130.
8. Positiva com custo dobrado.

**Confirmação prospectiva independente:**
- executor em sombra próprio do V4, separado do V3;
- avaliação só depois de **≥ 180 dias e ≥ 30 operações fechadas**;
- os critérios 1 a 4 e 6 são recalculados só nos dados inéditos;
- com amostra insuficiente ou p ≥ 0,05, o resultado é **"inconclusivo"**, não "aprovado".

**Nenhuma promoção automática.** Uma candidata aprovada na confirmação vai, no máximo, para a Arena (simulação). Qualquer passo além disso exige nova autorização explícita do dono.

## 6. Declaração antecipada
- Se nenhuma hipótese cumprir os critérios, o relatório final dirá explicitamente que **não foi encontrada vantagem estatística robusta**.
- Resultados negativos serão publicados com o mesmo detalhe dos positivos.
- Expectativa honesta: o critério de Sharpe > 1 fora da amostra com DSR (N = 130) é exigente. **A reprovação é o resultado mais provável.**

## 7. Eficiência operacional
- Todo o V4 é Python determinístico (numpy), sem chamadas de IA.
- Roda em contêiner de pesquisa limitado (≤ 1,5 CPU, ≤ 3 GB), fora do horário da sombra V3 (00:20 UTC).
- Nenhum agente, interface ou animação novo.

---
## Emenda 1 (17/12/2026, antes de rodar qualquer experimento em dados reais)
Esclarece a implementação. Nenhum parâmetro, grade ou critério muda.
1. **F** = média dos **sinais** (pesos-alvo antes do risco) das configurações escolhidas de A–D. A camada de risco é aplicada **uma vez** à carteira combinada, com um único patrimônio e um único controle de perda. A combinação rebalanceia diariamente, porque C e D são diários.
2. **A e B** decidem só no fechamento de segunda-feira e mantêm o alvo durante a semana. A camada de risco roda todos os dias (pode reduzir, nunca aumentar). A banda de 25% evita ajustes pequenos.
3. **Na volta do disjuntor**, a redução pela metade não se acumula com a redução por queda de 10%: o fator é 0,5 uma única vez.
4. **O limite de liquidez vale só para compras.** Vendas nunca são bloqueadas, mas pagam o impacto. Na compra, o impacto é calculado sobre o valor da ordem e a liquidez do dia da decisão.
5. **Critério 4:** o teste de "expectativa > 0" é o bootstrap em blocos da média diária fora da amostra (§4.3), com Holm. A expectativa por operação fechada é informada junto.
6. **Os testes de sensibilidade e perturbação** (§4.5, §4.6: ±50%, ±25%, 100 sorteios, ruído) são executados para toda hipótese que passar nos critérios 1–3. Quem já falhou em 1–3 está reprovada, e o relatório diz que esses testes não foram necessários. Custo dobrado e atraso de 1 dia são calculados para todas.
7. **BTC ajustado ao risco:** exposição constante ao BTC igual a vol(estratégia) / vol(BTC) no período fora da amostra (≤ 1), sem custos. Isso favorece o benchmark.
8. **Regime adverso do critério 5:** a cesta dos 30 líquidos (a mesma da auditoria) abaixo da própria média de 100 dias.
9. **DSR:** a variância dos Sharpes das tentativas é estimada pelas 10 configurações do V4. N continua 130.
10. **Desempate pelo giro:** giro somado nos anos de treino.
11. **Benchmarks:** calculados de 2021-01-01 até o fim. A cesta de 20 usa os 20 líquidos no início desse período, sem rebalanceamento.

## Emenda 2 (17/12/2026, depois da primeira execução em dados reais: correção de métrica, sem efeito na decisão)
1. **"Expectativa por operação"** passa a ser a **média do resultado líquido de cada operação fechada, em % do capital inicial**. É a definição usual, coerente com o profit factor.
   - A primeira versão usava a média simples de resultado/custo de cada operação, o que dava a operações minúsculas o mesmo peso das grandes. Ela continua informada como `media_simples_das_razoes_pct`.
   - O critério 4 também exige p (Holm) < 0,05. Na primeira execução nenhuma hipótese teve p (Holm) < 0,226, então **a correção não pode mudar a aprovação de nenhuma delas**.
2. **Os critérios passam a ser gravados como booleanos.** Antes, alguns saíam como texto `"False"` no JSON. Os valores não mudam.
