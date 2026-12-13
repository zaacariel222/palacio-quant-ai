# Fase 06 — Pré-registro de hipóteses e critérios de aprovação

Escrito e publicado **antes** de qualquer download de dados novos ou execução de estratégia desta fase. Qualquer mudança depois disto será registrada como emenda datada, com o motivo, sem apagar o texto original.

Branch: `research/fase-06` (backend). Somente simulação. Sem dinheiro real, sem API paga, sem alteração da `main`, sem redução de proteção.

## 1. Pergunta

Existe alguma estratégia com **vantagem estatística sustentável depois dos custos** em criptoativos à vista da Binance?

"Não existe" é uma resposta aceitável e esperada como hipótese nula.

## 2. Dados e segmentos

- **Fonte:** API pública `data-api.binance.vision`, klines de 1 h. Os candles de 4 h e 1 dia são agregados a partir dos de 1 h, com fronteiras em UTC.
- **Ativos:** BTCUSDT, ETHUSDT, BNBUSDT, XRPUSDT, ADAUSDT e SOLUSDT, cada um desde o primeiro candle disponível.
- **Integridade:** hashes SHA-256, primeiro e último candle, lacunas, duplicidades, timestamps no futuro e preços inconsistentes vão no manifesto (`research/fase06/data/MANIFEST.json`).

| Segmento | Período (UTC) | Uso | Situação |
|---|---|---|---|
| Desenvolvimento | 2022-01-01 → 2026-12-11 | Escolha de parâmetros, walk-forward, estudos de custo | **Já consultado** na auditoria anterior; não é inédito |
| **Holdout retroativo** | 2018-07-01 → 2021-12-31 | Teste único das configurações congeladas | **Nunca usado** em nenhum teste de estratégia deste projeto |
| Prospectivo | de 2026-12-14 em diante | Simulação contínua das configurações aprovadas | Dados que ainda não existem |

- **Contaminação declarada:** o holdout é anterior ao desenvolvimento. Quem escreveu as estratégias (eu) conhece a história geral do mercado de 2018–2021 (inverno cripto de 2018, alta de 2021). Por isso as estratégias e as grades abaixo são clássicas e fixadas aqui, antes de ver os números.
- **Aquecimento:** os indicadores usam o histórico anterior ao início de cada segmento. Um ativo só entra no holdout quando tem pelo menos 200 dias de histórico.
- O conjunto "teste final" da auditoria anterior (2025-07 → 2026-12) **não é tratado como inédito**: faz parte do desenvolvimento.

## 3. Estratégias e grades (congeladas)

As estratégias só compram (sem venda a descoberto, sem alavancagem). A posição vai de 0 a 1 do capital do experimento. O sinal do candle `t` é executado no **preço de abertura de `t+1`**.

| Família | Regra | Grade |
|---|---|---|
| tendencia | média curta acima da longa | (10,30), (20,50), (50,200) |
| momentum | retorno dos últimos L candles > 0 | L = 20, 60, 120 |
| reversao | entra com RSI(14) < x, sai com RSI(14) > 55 | x = 25, 30, 35 |
| rompimento | entra na máxima de N candles, sai na mínima de N/2 | N = 20, 55, 100 |
| volatilidade | comprado quando a volatilidade de 20 candles está abaixo do percentil q dos últimos 250 | q = 0,3; 0,5; 0,7 |
| volume | fechamento > média de N **e** volume > média de 20; sai quando o fechamento < média de N | N = 20, 50, 100 |
| regime | comprado quando o fechamento > média de N | N = 100, 200, 300 |
| combinacao | votos de tendencia(20,50), momentum(60) e rompimento(55); comprado com ≥ k votos | k = 2, 3 |
| forca_relativa | só no diário: a cada 7 dias, os k ativos de maior retorno em 60 dias, se positivo, com pesos iguais | k = 1, 2, 3 |

- **Tempos gráficos:** 1 h, 4 h e 1 dia (forca_relativa só no diário).
- **Referências:** caixa (0%), comprar e manter, e um **controle aleatório** (posição sorteada com semente fixa e a mesma rotatividade média da estratégia comparada), ideia da branch `muse/quant-research-lab`.

## 4. Custos (nunca zero)

| Cenário | Taxa por lado | Deslizamento + meio spread por lado | Impacto por liquidez |
|---|---|---|---|
| Normal | 0,10% | 5 bps | + 10 bps × √(ordem / volume médio da hora) |
| Elevado | 0,10% | 15 bps | idem × 2 |
| Extremo | 0,10% | 50 bps | idem × 4 |

- A ordem de referência para o impacto é de 10.000 USDT.
- A rotatividade (soma das mudanças de posição) é registrada.
- **Estudos de redução de custo**, só no desenvolvimento: tempo gráfico maior e período mínimo de permanência (faixa de histerese).

## 5. Validação

1. **Walk-forward no desenvolvimento:** 24 meses de treino e 6 meses de teste, avançando de 6 em 6 meses. Em cada janela, o parâmetro da grade com maior Sharpe líquido no treino é aplicado no teste seguinte.
2. **Configuração congelada para o holdout:** o parâmetro escolhido mais vezes no walk-forward; em caso de empate, o do meio da grade.
3. **Estabilidade de parâmetros:** a mediana do Sharpe líquido da grade inteira no desenvolvimento, e a fração de janelas que escolheram o mesmo parâmetro.
4. **Bootstrap em blocos:** 7 dias, 10.000 reamostragens, semente fixa.
5. **Monte Carlo:** 10.000 cenários de 365 dias por bootstrap em blocos dos retornos diários líquidos do holdout, com distribuição do retorno e do drawdown.
6. **Múltiplas comparações:** correção de Holm sobre **todos** os testes de holdout (família × tempo gráfico × ativo), com α = 5% unilateral. O número total de configurações testadas é informado.
7. **Regimes:** os resultados são separados por regime (alta, baixa ou lateral pelo retorno de 90 dias de ±10%; volatilidade alta ou baixa pela mediana).

## 6. Critérios de aprovação (todos obrigatórios)

Uma configuração (família, tempo gráfico, ativo) é **aprovada para teste prospectivo em simulação** somente se:

- **C1:** o retorno líquido fora da amostra do walk-forward no desenvolvimento é > 0, e ≥ 60% das janelas são positivas.
- **C2:** a mediana do Sharpe líquido da grade no desenvolvimento é > 0 (não depende de um único parâmetro).
- **C3:** no holdout, a média do retorno diário líquido é > 0, com p ajustado por Holm < 0,05 (bootstrap em blocos, unilateral).
- **C4:** no holdout, o Sharpe líquido é maior que o de comprar e manter o mesmo ativo.
- **C5:** no holdout, o resultado líquido continua > 0 no cenário de custo **elevado**.
- **C6:** no holdout, o drawdown máximo é ≤ o de comprar e manter.
- **C7:** no Monte Carlo de 10.000 cenários, a probabilidade de perda em 1 ano é < 50%.

Aprovação aqui **não** é promoção. Uma estratégia aprovada:
- passa apenas a rodar no teste prospectivo em simulação;
- continua subordinada ao motor de risco independente;
- só chega à produção por decisão do proprietário.

**Se nenhuma for aprovada, o sistema permanece em pesquisa.**

## 7. Hipóteses sobre os agentes (holdout 2018-07 → 2021-12, BTC e ETH, 1 h)

- **H-A1:** o sinal de cada agente técnico do frontend (VISION, TREND, VOLUME, LEVELS, CHRONOS, MULTIVERSE) tem correlação positiva com o retorno das 24 h seguintes. O teste usa bootstrap em blocos e Holm sobre os 6 agentes × 2 ativos.
- **H-A2:** o CHRONOS, especificamente, mantém o efeito em períodos independentes (pedido explícito).
- **H-A3 (redundância):** pares de agentes com correlação de sinais > 0,7 são redundantes.
- **ATLAS:** examinado pelo código (o sinal é fixo em 0), sem teste estatístico.

## 8. Fora de escopo nesta fase

- Chamadas de IA: o experimento A/B/C/D fica **preparado**, mas não é executado sem orçamento autorizado. Nenhum resultado de IA será inventado.
- Venda a descoberto, alavancagem, derivativos e qualquer execução real.

## Emenda 1 — 13/12/2026, escrita antes de baixar os dados do índice

- **Situação do holdout:** já foi usado uma vez (commit 50499eb). Esta emenda não o reutiliza.
- **Motivo:** procurar fontes gratuitas para os agentes indisponíveis. O índice "Fear and Greed" (api.alternative.me, gratuito, sem chave, histórico diário desde 2018) é um candidato a substituto parcial do PULSE (sentimento).
- **H-P1 (exploratória):** o índice prevê o retorno de 7 dias do BTC e do ETH no desenvolvimento (2022-01 → 2026-12).
- **Teste:** dias de "medo extremo" (índice ≤ 25) contra os demais dias, e dias de "ganância extrema" (≥ 75) contra os demais. A amostra é tomada a cada 7 dias, sem sobreposição. O p é bilateral, por bootstrap em blocos de 4 amostras, com Holm sobre 4 testes (2 sinais × 2 ativos).
- **Interpretação:** o resultado é **exploratório**. Por não ter holdout próprio, mesmo um p de Holm < 0,05 só autoriza observar o índice no teste prospectivo; não autoriza usá-lo para decidir.

## Emenda 2 — Fase 06.1 (inteligência adaptativa), 13/12/2026, escrita antes de qualquer teste desta fase

- **Situação dos dados:** todo o histórico disponível já foi consultado. O desenvolvimento (2022-01 → 2026-12) foi usado na Fase 06, e o holdout (2018-07 → 2021-12) foi usado uma vez no commit 50499eb. Por isso **nenhum resultado histórico da Fase 06.1 é confirmatório**.
  - Os testes rodam em walk-forward dentro do desenvolvimento (treino de 24 meses, teste de 6, sem sobreposição) e são relatados como exploratórios.
  - A única validação possível é o **teste prospectivo**, com as previsões gravadas antes dos resultados.
- **H-R1:** o motor de regimes (somente informação disponível no momento) + uma estratégia escolhida por regime no treino + caixa quando nenhuma tiver Sharpe líquido > 0 no treino supera a melhor estratégia única da Fase 06 no mesmo walk-forward.
- **H-M1:** modelos de aprendizado (regressão logística, floresta aleatória, gradient boosting, HMM gaussiano, filtro de anomalias e ensemble), implementados em numpy porque o scikit-learn, o XGBoost e o LightGBM não estão instalados, superam uma regra simples (tendência 20/50 no diário) em Sharpe líquido no walk-forward.
- **Escopo de H-R1 e H-M1:** diário, BTC e ETH, custo normal. O p vem do teste pareado de diferença de retornos diários com bootstrap em blocos de 7 dias, com Holm sobre **todos** os testes desta emenda.
- **Critério para entrar no teste prospectivo:** p de Holm < 0,05 **e** diferença positiva nos 2 ativos.
  - Mesmo aprovada, a estratégia só é observada em simulação. Sem promoção.
- **Controles iguais para todas:** caixa, comprar e manter, controle aleatório com a mesma exposição e rotatividade, e a referência (tendência 10/30 em 1 h, a mais próxima do modo de regras do backend).

## Emenda 3 — Fase 06.2 (reengenharia), 13/12/2026, escrita antes de qualquer teste desta fase

- **Natureza:** tudo é **exploratório**. Todo o histórico já foi consultado; nada desta fase é confirmatório. A confirmação só virá do registro prospectivo, que é preservado.
- **Forense (F62-F):** decompor o resultado do sistema de agentes no período 2018-07 → 2021-12 (replay já executado) em:
  - retorno bruto e custos;
  - tempo investido e exposição média;
  - oportunidades recusadas;
  - qualidade das entradas e das saídas (retorno nas 24 h seguintes);
  - efeito dos stops e efeito dos períodos em caixa;
  - ablação por agente.
  - **Comparação com comprar e manter na mesma exposição média.** Descritivo, sem teste de hipótese.
- **MULTIVERSE (F62-MV):** acerto contra a taxa-base ingênua (sempre "alta" e sinal aleatório com a mesma frequência).
  - Teste binomial e bootstrap em blocos.
  - Autocorrelação dos acertos, estabilidade por regime e resultado líquido de seguir só o sinal.
  - Holm sobre 2 ativos × 2 períodos.
- **Aprendizado de máquina (F62-M):** a lista é congelada aqui.
  - **Modelos:** logística, floresta aleatória, extra trees, XGBoost, LightGBM, CatBoost, HMM (hmmlearn), ensemble (média) e empilhamento logístico.
  - **Controles:** regra simples de tendência 20/50, sempre comprado, aleatório com a mesma exposição e caixa.
  - **Protocolo:** o mesmo walk-forward da emenda 2 (BTC e ETH, diário, custo normal).
  - **Hiperparâmetros:** padrões fixos; o Optuna só ajusta usando os últimos 6 meses de cada janela de treino como validação interna, com 25 tentativas, e a variante ajustada é relatada separadamente.
  - **Métricas:** calibração por Brier, log-loss e curva de confiabilidade, junto do resultado econômico líquido. **Nunca só a taxa de acerto.**
  - **Teste:** p pareado contra a regra simples, com Holm sobre todos os testes F62-M.
- **Fontes novas (F62-D):** avaliar o valor incremental de famílias de atributos no mesmo walk-forward, com LightGBM base + família, Holm sobre as famílias. **Todos os atributos são defasados para o que existia no instante da decisão.**

| Família | Atributo | Defasagem |
|---|---|---|
| Microestrutura | fração de volume comprador agressor (klines) | 0 dia (fechado em t) |
| Liquidez e volatilidade | volume, volatilidade realizada e amplitude | 0 dia |
| Correlação entre ativos | retorno e correlação BTC↔ETH | 0 dia |
| Derivativos | taxa de financiamento perpétuo (Binance, pública) | 0 dia (liquidada até t) |
| Macro | juros dos EUA de 10 anos (FRED DGS10) | **1 dia útil** |
| On-chain | volume de transações estimado (blockchain.info) | **1 dia** |

- **Notícias:** sem histórico com horário verificável obtido gratuitamente nesta sessão (o GDELT limita a 1 requisição a cada 5 s). **Não serão avaliadas**, apenas registradas como lacuna.
- **Critério para observação prospectiva (o mesmo da emenda 2):** Holm < 0,05 e diferença positiva nos 2 ativos.
