# Central Financeira (experimental)

> CENTRAL FINANCEIRA EXPERIMENTAL — SIMULAÇÃO (Binance Spot Testnet/replay); nenhum dinheiro real; não é recomendação. Gerada por `research/homologacao/controladoria/fc_central.py`; dados em `research/homologacao/controladoria/central_financeira.json`.

## Origem dos dados

* **REAL:** candles e livro públicos da Binance; livro de IA da produção (15–17/12/2026).
* **SIMULADO:** execução, taxas, slippage e patrimônio da corretora simulada; backtests de baixa frequência.
* **SINTÉTICO:** nenhum (séries sintéticas só em testes unitários).

## Patrimônio e resultado (429 operações, 01/03/2025 a 15/12/2026)

| Item | Valor (US$) | Rótulo |
|---|---|---|
| Capital inicial | 10,000.00 | SIMULADO |
| Patrimônio final | 9,256.49 (-7.44%) | SIMULADO |
| Resultado bruto (preço de referência) | -135.58 | SIMULADO |
| Taxas (0,10%/lado) | -405.29 | SIMULADO |
| Slippage (0,05%/lado, premissa do simulador) | -202.64 | SIMULADO |
| **Líquido** | **-743.51** | SIMULADO |
| Custos acumulados (taxas + slippage) | 607.93 | SIMULADO |

Auditoria: totais conferem com os registros = True; curva diária = capital + realizado em 387/387 dias sem posição aberta.

## Risco e recuperação (curva diária)

* Drawdown máximo -7.99%; duração submersa máxima 653 dias (de 656); **recuperado: NÃO**; Ulcer 4.30.
* Sharpe -1.65; Sortino -2.49; Calmar -0.53; PSR(>0) 0.018. Por operação: acerto 30.5%, profit factor 0.687 (bruto 0.931), expectativa líquida US$ -1.73.

## Evolução mensal (por mês de saída)

| Mês | Op. fechadas | Líquido mês | Bruto acum. | Custos acum. | Líquido acum. | Patrimônio fim do mês |
|---|---|---|---|---|---|---|
| 2025-03 | 19 | -23.95 | 3.9 | 27.85 | -23.95 | 9976.05 |
| 2025-04 | 24 | -63.41 | -24.6 | 62.76 | -87.36 | 9928.3 |
| 2025-05 | 25 | -61.84 | -50.18 | 99.03 | -149.2 | 9850.8 |
| 2025-06 | 19 | -28.57 | -51.29 | 126.48 | -177.77 | 9844.19 |
| 2025-07 | 26 | 46.35 | 32.95 | 164.37 | -131.42 | 9887.64 |
| 2025-08 | 17 | -7.19 | 50.6 | 189.22 | -138.61 | 9861.39 |
| 2025-09 | 17 | -10.62 | 64.57 | 213.81 | -149.24 | 9863.16 |
| 2025-10 | 18 | -13.38 | 77.28 | 239.89 | -162.61 | 9837.39 |
| 2025-11 | 19 | -89.37 | 15.22 | 267.2 | -251.99 | 9748.01 |
| 2025-12 | 24 | -161.99 | -112.95 | 301.02 | -413.97 | 9586.07 |
| 2026-01 | 16 | 36.94 | -53.4 | 323.63 | -377.03 | 9622.97 |
| 2026-02 | 10 | -12.47 | -51.77 | 337.74 | -389.51 | 9610.49 |
| 2026-03 | 22 | -26.42 | -47.24 | 368.69 | -415.93 | 9579.17 |
| 2026-04 | 25 | -67.31 | -79.6 | 403.64 | -483.23 | 9516.76 |
| 2026-05 | 21 | -87.42 | -137.9 | 432.75 | -570.65 | 9439.95 |
| 2026-06 | 15 | 7.83 | -109.28 | 453.54 | -562.82 | 9443.09 |
| 2026-07 | 26 | -11.04 | -84.3 | 489.57 | -573.87 | 9435.68 |
| 2026-08 | 21 | 22.93 | -32.3 | 518.63 | -550.94 | 9456.9 |
| 2026-09 | 22 | 17.43 | 15.66 | 549.17 | -533.51 | 9466.49 |
| 2026-10 | 23 | -125.68 | -78.38 | 580.81 | -659.18 | 9340.82 |
| 2026-11 | 11 | -48.87 | -112.31 | 595.75 | -708.06 | 9312.54 |
| 2026-12 | 9 | -35.45 | -135.58 | 607.93 | -743.51 | 9256.49 |

## Estratégias avaliadas

| Id | Veredito | Retorno líquido histórico | Queda máx. | Observação |
|---|---|---|---|---|
| LF1 | REPROVADA | 4629.9 | -49.1 | H-LF1 TSMOM 30 dias (long/caixa) |
| LF2 | REPROVADA | 1569.3 | -33.9 | H-LF2 controle de volatilidade |
| LF3 | REPROVADA | 5222.0 | -55.5 | H-LF3 rotação lenta BTC/ETH/caixa |
| M52 | REPROVADA | — | — | M5-2 momentum ponderado por volume |
| M53 | REPROVADA | — | — | M5-3 TSMOM + reversão 5d |
| M54 | REPROVADA | — | — | M5-4 funding como filtro |
| SISTEMA_ORIGINAL | REPROVADA | -743.51 | — | Sistema oficial (429 operações, 2025–2026, simulação) |

Aprovadas: 0. Todas exploratórias (histórico inteiro já consultado).

## Comparação

| Alternativa | Retorno no período | Rótulo |
|---|---|---|
| Caixa | 0,00% | — |
| Sistema original | -7.44% | SIMULADO |
| Comprar e manter BTC / ETH | −47,16% / −37,67% | REAL |

Baixa frequência (diário 2019–2026, em amostra): diferença média diária da estratégia contra o B&H de mesma exposição média (pb/dia; IC95%):

| Estratégia | A retrospectivo original | B retrospectivo rebalanceado | C causal (pós-aquecimento) |
|---|---|---|---|
| LF1 | 4.27 [-2.64; 11.08] | 7.80 [2.07; 13.32] | 6.54 [1.28; 12.04] |
| LF2 | 0.47 [-6.65; 7.76] | 4.85 [0.99; 8.76] | 4.53 [0.73; 8.42] |
| LF3 | 5.29 [-2.27; 13.18] | 8.20 [1.50; 15.02] | 7.14 [0.90; 13.57] |

## Contribuição por agente

* Nas 429 operações: **NÃO CALCULÁVEL** (24 agentes e núcleo de 6 módulos decidiram igual em 31.440 ciclos; sem votos por agente registrados).
* Ablação histórica do conselho (diário; sinais reais; efeito líquido em pontos percentuais; **nenhum significativo, Holm = 1,0**):

| Agente | Contribuição líquida (pp) | Δ operações |
|---|---|---|
| EINSTEIN | +0.18 | +1 |
| LEVELS | +4.91 | +12 |
| NEURAL | -31.42 | +71 |
| TREND | -39.74 | +113 |
| VISION | +4.01 | +15 |
| VOLUME | -11.62 | +35 |

## Custo por decisão

* Execução: US$ 1.417 por operação; US$ 0.0193 por ciclo de decisão (31,440 ciclos). IA nas 429 operações: zero (desligada).
* IA em produção (REAL): mediana US$ 0.0010 e média US$ 0.0127 por hora-reunião; benefício financeiro da IA NÃO DEMONSTRADO.

## Evidência estatística

* Bruto por operação: média US$ -0.316, IC95% [-1.45; 0.85] (inclui zero).
* Veredito: SEM vantagem demonstrada; 0 estratégias aprovadas.

## Ponto de equilíbrio

* Custo de execução máximo suportável: **NÃO DEMONSTRADO**. O bruto é negativo no ponto central (−135,58) mas não é distinguível de zero (IC95% do bruto por operação [−1,45; 0,85], contém zero); não se conclui que não exista custo suportável. A razão bruto/custo é uma ESTIMATIVA pontual, não uma conclusão. Estimativa pontual bruto/custo = -0.223×.

| Múltiplo dos custos | Líquido (US$) | Retorno |
|---|---|---|
| 0.0× | -135.58 | -1.36% |
| 0.5× | -439.54 | -4.39% |
| 1.0× | -743.51 | -7.43% |
| 1.5× | -1,047.48 | -10.47% |
| 2.0× | -1,351.44 | -13.51% |
| 3.0× | -1,959.38 | -19.59% |

Piso de retorno BRUTO mensal para cobrir custo fixo + execução (cenário B: VPS + IA medida; slippage medido máx. 1,2 bps, OTIMISTA frente aos 5 bps do simulador; câmbio 5,5 NÃO VERIFICADO), por capital em R$: 500: 24.32%; 1000: 12.27%; 2500: 5.03%; 5000: 2.62%; 10000: 1.42%; 25000: 0.69%; 50000: 0.45%; 100000: 0.33%.

## Limites

* Registro-fonte é simulação; confirmação contra extrato de exchange é impossível (não existe).
* Candles de 12 a 15/12/2026 não estão nos dados locais: a regeneração completa do replay (24-K) não foi refeita aqui.
* Preço de saída por alvo/stop é nível de referência registrado; execução intrabarra real NÃO VERIFICADA.
* sem rota de API/painel: central apenas em arquivos (extensão somente leitura ao painel é trabalho futuro)
* custos de estresse escalam os mesmos 429 negócios (sem refazer o replay com patrimônio diferente)
