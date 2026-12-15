# Fase 22 — Motor Quant de Rentabilidade: pré-registro

Este documento foi escrito e publicado (commit e push) **antes** de baixar qualquer dado novo, escrever o código de avaliação ou ver qualquer resultado desta fase. Mudanças posteriores entram como emendas datadas, com o motivo, sem apagar este texto.

Branch: `claude/fase-21-auditoria` (backend), pasta `research/fase22/`.

**Limites da fase:**
- somente pesquisa e simulação;
- sem dinheiro real, sem credenciais financeiras e sem API paga;
- **sem chamadas de IA**: tudo é cálculo determinístico;
- sem alteração da `main`, do motor de risco ou dos limites.

**Esta fase não promove estratégia nenhuma.** Uma candidata aprovada só ganha o direito de ser acompanhada no teste prospectivo da Fase 24, em simulação ou Testnet. Isso acontece com os limites atuais e só com a decisão do proprietário.

## 1. Pergunta e hipótese nula

Pergunta: alguma das estratégias candidatas que já existem tem **vantagem depois dos custos** em dados que o projeto nunca examinou?

- **H0:** nenhuma candidata supera o comprar-e-manter nem uma posição aleatória com a mesma exposição.
- "Nenhuma passou" é um resultado aceitável. Nesse caso o sistema continua em WAIT.

## 2. Por que um conjunto de teste novo

O histórico diário completo de BTC, ETH, SOL, BNB, XRP e ADA (2017 → 12/2026) já foi usado nas Fases 06 a 12.

- As 4 candidatas da Seção 3 foram **escolhidas olhando esse histórico**: o laboratório testou várias médias e ficou com as melhores.
- Por isso o desempenho delas nesses 6 ativos é viesado para cima. **Nada desses ativos conta como evidência nesta fase.**

O único dado inédito hoje são **os outros pares à vista da Binance**, que o projeto nunca baixou nem testou. É sobre eles o teste confirmatório.

**Contaminação declarada:**
- os períodos coincidem com os já vistos, então o mercado cripto é correlacionado com o que já foi examinado;
- quem escreve conhece a história geral do mercado (inverno de 2018, alta de 2021, quedas de 2022).

As regras da Seção 4 são mecânicas para reduzir escolhas manuais.

## 3. Candidatas (congeladas, sem novos parâmetros)

Família confirmatória: as 4 marcadas "candidata a teste prospectivo" no ranking do laboratório de 15/12/2026, todas cruzamentos de médias móveis simples sobre o fechamento diário, só compradas.

| Nome | Rápida | Lenta |
|---|---|---|
| sma_12_36 | 12 | 36 |
| sma_10_40 | 10 | 40 |
| sma_10_30 | 10 | 30 |
| sma_8_24 | 8 | 24 |

- **Regra:** posição 1 (100% da fatia) se a média rápida > a lenta no fechamento do dia t; senão, 0 (caixa).
- O código é o mesmo do laboratório (`research/fase11/estrategias.py::sma`, `motor.py::retornos_liquidos`).
- **Custos:** 0,15% por lado (taxa 0,10% mais derrapagem 0,05%), iguais aos do motor oficial.
- **Referências:**
  - comprar-e-manter;
  - caixa;
  - posição aleatória (Monte Carlo);
  - SMA 50/200 e SMA 20/50, reportadas como controles secundários fora da família confirmatória.

## 4. Dados do teste (regra mecânica, fixada agora)

- **Fonte:** API pública `data-api.binance.vision`, sem chave.
  - `exchangeInfo` para a lista de pares;
  - `klines` diários (`1d`) para os preços.
- Baixados uma única vez, congelados em CSV com sha256 num manifesto e nunca sobrescritos.
- **Fim dos dados:** último candle fechado antes de 2026-12-15T00:00Z.
- **Universo:** todos os pares que a `exchangeInfo` listar, em qualquer status (inclusive os suspensos), que cumpram todas as condições:
  1. moeda de cotação `USDT`;
  2. moeda base fora de {BTC, ETH, SOL, BNB, XRP, ADA}, os ativos já examinados;
  3. moeda base que não seja stablecoin nem moeda fiduciária: USDC, BUSD, TUSD, USDP, PAX, DAI, FDUSD, UST, USTC, USDS, USDSB, SUSD, AEUR, EUR, EURI, GBP, AUD, TRY, BRL, RUB, UAH, NGN, ZAR, PLN, RON, ARS, JPY, MXN, COP, CZK, IDRT, BIDR, BKRW, XUSD, USD1, BFUSD, RLUSD, PYUSD, PAXG, WBTC, WBETH, BETH;
  4. base que não seja token alavancado (terminada em UP, DOWN, BULL ou BEAR);
  5. ao menos 1.095 candles diários (3 anos);
  6. no máximo 1% de dias faltando entre o primeiro e o último candle, e nenhum fechamento ≤ 0.
- **Sobrevivência declarada:** pares removidos por completo da `exchangeInfo` não podem ser obtidos. O universo favorece quem sobreviveu.
  - Isso ajuda o comprar-e-manter e as estratégias por igual.
  - Pode inflar o retorno absoluto. O critério principal é relativo (estratégia contra comprar-e-manter no mesmo ativo).

## 5. Construção (sem escolha de ativos)

- Cada ativo é simulado sozinho. A carteira de cada estratégia é a **média igual dos retornos líquidos diários** de todos os ativos disponíveis naquele dia, o que equivale a fatias iguais rebalanceadas por dia.
  - O custo de rebalancear entre fatias não é cobrado. É igual para todas as estratégias e para o comprar-e-manter.
- **Período de avaliação:** de 2020-01-01 (ou do primeiro dia com ≥ 10 ativos, o que vier depois) até o fim dos dados.
  - Antes de entrar na carteira, cada ativo precisa de 40 dias de aquecimento para as médias.
- **Comparação justa:** a carteira de comprar-e-manter usa exatamente os mesmos ativos e dias.

## 6. Testes confirmatórios (família de 8 = 4 candidatas × 2 testes, Holm, α = 0,05)

- **T1, contra comprar-e-manter:** a diferença de Sharpe anualizado (365 dias) entre as duas carteiras.
  - Bootstrap estacionário pareado (Politis-Romano, blocos médios de 20 dias, 5.000 reamostras, os mesmos índices para as duas séries).
  - O valor-p é unilateral, pela distribuição centrada: `p = (1 + #{d* − d_obs ≥ d_obs}) / (B + 1)`.
- **T2, habilidade de tempo (contra aleatório):**
  - 1.000 permutações dos dias, a mesma permutação para todos os ativos, o que preserva a correlação entre eles.
  - Em cada permutação a estratégia roda em todos os ativos e se calcula o Sharpe da carteira.
  - `p = (1 + #{Sharpe_nulo ≥ Sharpe_obs}) / (1.000 + 1)`.
- **Sementes fixas:** `[22, i]`. Os resultados são reproduzíveis.

## 7. Critérios de aprovação (todos obrigatórios)

| # | Critério |
|---|---|
| A1 | p de Holm < 0,05 em T1 **e** em T2 |
| A2 | Custos dobrados (0,30% por lado): a diferença de Sharpe contra comprar-e-manter continua > 0 |
| A3 | Latência: executar um dia depois do sinal (posição atrasada em 1 dia) mantém a diferença de Sharpe > 0 |
| A4 | Sensibilidade: vizinhos com rápida ∈ {r−2, r, r+2} e lenta ∈ {⌊0,8·l⌉, l, ⌊1,2·l⌉}, sem o próprio ponto e sem rápida ≥ lenta. A mediana da diferença de Sharpe é > 0 e ≥ 75% dos vizinhos são positivos |
| A5 | Subperíodos: diferença de Sharpe > 0 em pelo menos 3 de 4 subperíodos de mesmo tamanho |
| A6 | Amplitude: Sharpe acima do comprar-e-manter em ≥ 55% dos ativos individuais |
| A7 | Absoluto: CAGR líquido da carteira > 0 e drawdown máximo menor (menos profundo) que o do comprar-e-manter |
| A8 | Sharpe deflacionado (Bailey e López de Prado) ≥ 0,95, com N = 500 tentativas declaradas. É um teto conservador para todas as configurações já avaliadas no projeto; as 960.000 simulações anteriores são reamostragens, não estratégias distintas |
| A9 | Janelas sequenciais (walk-forward sem reajuste, já que os parâmetros estão congelados): janelas de 180 dias sem sobreposição; excesso de retorno contra comprar-e-manter > 0 em ≥ 50% delas |

**Vereditos:**
- **aprovada para teste prospectivo:** A1 a A9;
- **rejeitada:** qualquer critério falho, com a lista dos que falharam.

Se nenhuma for aprovada, o resultado da fase é **WAIT**: nada muda no sistema oficial.

## 8. Exploratório (não conta como evidência)

O mesmo pipeline roda nos 6 ativos já examinados, só para comparação, marcado como **exploratório e viesado**.

## 9. O que esta fase não faz

- não ajusta parâmetros nos dados novos;
- não acrescenta candidatas depois de ver resultados;
- não troca o critério depois de ver resultados;
- não usa dados sintéticos como evidência. Os testes automáticos do código usam séries artificiais só para verificar a mecânica.

## Emenda 1 — 15/12/2026, depois dos resultados confirmatórios (não altera o veredito)

1. **Correções de execução, sem efeito no método:**
   - o download foi interrompido duas vezes: por limite de tempo e por um símbolo com caracteres não-ASCII;
   - ele foi retomado reaproveitando os CSV já gravados (candles fechados não mudam);
   - a primeira execução da avaliação não conseguiu gravar a saída por permissão de pasta e foi repetida sem mudança no código. Nenhum número foi visto antes da repetição.
2. **Defeito de dados descoberto depois dos resultados:** três ativos têm saltos impossíveis, por reutilização de ticker ou redenominação:
   - LUNAUSDT: +17.739.900% num dia;
   - COCOSUSDT: +129.440%;
   - DREPUSDT: +10.658%.

   O pré-registro não tinha regra para isso. Eles inflam os retornos absolutos (o critério A7 e o CAGR).
3. Uma checagem de sensibilidade **posterior** sem esses 3 ativos foi feita e publicada. Ela é **exploratória**: não pode aprovar nenhuma estratégia, porque o critério não muda depois de ver resultados.
