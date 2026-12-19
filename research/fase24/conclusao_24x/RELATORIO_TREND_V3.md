# 24-X — TREND V3 (experimental)

## Resultado: NEGATIVO

**Nenhuma das três hipóteses demonstrou vantagem.** Na avaliação (01/03/2025 a 15/12/2026) as três tiveram líquido
negativo na carteira e **nenhuma superou o percentil 95 dos controles em nenhum dos 8 pares** (o critério pedia 6).
Na carteira, as três ficaram no percentil 48 a 49 dos controles de mesma exposição e giro: indistinguíveis de sorteio.
Não recomendo levar nenhuma à produção, nem promover V1 ou 20/50 com base nestes números.

| Hipótese | Líquido da carteira | Pares acima do p95 | Vantagem demonstrada |
|---|---|---|---|
| T1 | -35,5% | 0/8 | **não** |
| T2 | -22,8% | 0/8 | **não** |
| T3 | -23,9% | 0/8 | **não** |

## Hipóteses (fixadas no protocolo, sem busca de parâmetros)

* **T1, momento de 90 dias, revisão semanal.** Justificativa: se a informação e os fluxos se incorporam devagar ao preço, a direção dos últimos meses tende a persistir.
* **T2, T1 com alvo de volatilidade de 40% a.a.** Justificativa: a volatilidade se agrupa no tempo, então reduzir a posição quando ela sobe busca um risco mais estável e quedas menores.
* **T3, fechamento acima da média de 200 dias.** Justificativa: ficar fora em tendências longas de baixa, comuns em ciclos de liquidez, busca evitar as maiores perdas a um giro baixo.

São justificativas a priori; os resultados abaixo não as confirmam como fonte de lucro líquido.

## Método e interpretações

* Diários de 8 pares, só compra, exposição de 0 a 1; 0,15% por lado; decisão no fechamento, execução na abertura seguinte.
* Cada janela começa em caixa e é zerada no último fechamento, com custo, para todos (inclusive controles).
* Revisão semanal no fechamento de domingo (UTC). Volatilidade: 30 retornos diários, raiz de 365. No T2 o tamanho também
  é revisto só semanalmente; o limiar de 0,10 vale para reajustes, entrar e sair sempre executa.
* V1 é a regra de `trend()` da produção aplicada a velas **diárias** (a produção usa 1 h por padrão). Empate mantém a posição.
* Carteira: 1/8 do capital por par, sem rebalancear entre pares. Giro, exposição, custos e trocas são médias dos pares.
* Controles: deslocamento circular da série de alvos. Na avaliação, **todos** os 654 deslocamentos (sem sorteio); no
  desenvolvimento, 500 igualmente espaçados. A exposição média é praticamente a mesma; o número de trocas difere no máximo
  em cerca de 1 por causa da emenda (faixas no JSON).
* Critério por par: líquido da estratégia estritamente acima do p95 dos controles. O percentil da carteira (mesmo deslocamento
  nos 8 pares, preservando a correlação) é só informativo.
* "Giro" é a soma do volume negociado dividido pelo patrimônio. "Custos pagos" é em % do **capital inicial** (passa de 100%
  quando o patrimônio multiplica várias vezes).
* Todos os pares têm histórico suficiente para aquecer antes da avaliação (mínimo 200 velas). No desenvolvimento, cada par
  começa na 201ª vela própria; a carteira começa quando todos estão aquecidos (10/04/2021, limitada pela AVAX).

Reprodução (sem rede; CSVs fora do repositório, SHA-256 no JSON):

    python research/fase24/conclusao_24x/avaliar_trend_v3.py PASTA_DIARIOS

## Leitura

* **Avaliação:** T1, T2 e T3 perderam menos que comprar e manter (−56,5%), mas isso acompanha a menor exposição (26% a 38%):
  os controles com a mesma exposição têm mediana quase igual. As três ficaram **piores que caixa, que o V1 (−1,9%) e que
  20/50 (+3,2%)**. V1 e 20/50 são comparações, não candidatos, e não passaram por controles aleatórios.
* **Desenvolvimento:** as três renderam mais que comprar e manter na carteira, mas menos que V1 e 20/50, e nenhuma superou o
  p95 dos controles em par algum (percentil da carteira 63 a 78). O ganho ali é compatível com exposição a um mercado em alta.
* **T2** reduziu a queda máxima em relação ao T1 nas duas janelas, com exposição bem menor. É efeito de risco, não prova de sinal.

## Avaliação (01/03/2025 a 15/12/2026)

### Carteira (desde 2025-03-01)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -35,5% | -0,54 | -52,3% | 12,0x | 37,7% | 1,6% | 12 | +111,9% | 48 |
| T2 | -22,8% | -0,52 | -40,6% | 9,4x | 26,3% | 1,4% | 17,8 | +70,0% | 49 |
| T3 | -23,9% | -0,27 | -40,2% | 8,2x | 33,5% | 1,1% | 8,2 | +79,8% | 48 |
| V1 (SMA10/30) | -1,9% | 0,12 | -34,4% | 24,2x | 42,8% | 3,5% | 24,2 | — | — |
| Médias 20/50 | +3,2% | 0,22 | -37,7% | 12,7x | 42,4% | 1,8% | 12,8 | — | — |
| Comprar e manter | -56,5% | -0,42 | -73,1% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### ADAUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -48,9% | -0,81 | -51,3% | 12,0x | 24,6% | 1,4% | 12 | +69,2% | 36 |
| T2 | -34,3% | -0,94 | -37,1% | 7,4x | 13,6% | 0,9% | 14 | +40,7% | 24 |
| T3 | -46,9% | -0,21 | -70,3% | 14,0x | 23,8% | 1,8% | 14 | +44,0% | 36 |
| V1 (SMA10/30) | -65,2% | -1,13 | -67,4% | 28,0x | 37,3% | 2,4% | 28 | — | — |
| Médias 20/50 | -4,1% | 0,15 | -41,2% | 12,0x | 35,9% | 1,7% | 12 | — | — |
| Comprar e manter | -81,2% | -0,53 | -89,6% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### AVAXUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -45,7% | -0,41 | -58,1% | 14,0x | 32,1% | 1,6% | 14 | +84,2% | 46 |
| T2 | -17,5% | -0,24 | -36,1% | 9,3x | 17,2% | 1,3% | 17 | +43,0% | 57 |
| T3 | -44,0% | -0,59 | -55,4% | 6,0x | 19,2% | 0,7% | 6 | +87,7% | 28 |
| V1 (SMA10/30) | +3,3% | 0,28 | -43,4% | 22,0x | 41,7% | 3,0% | 22 | — | — |
| Médias 20/50 | -28,9% | -0,07 | -59,7% | 14,0x | 41,5% | 1,5% | 14 | — | — |
| Comprar e manter | -75,5% | -0,54 | -84,8% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### BNBUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -9,8% | 0,02 | -54,4% | 14,0x | 47,3% | 2,3% | 14 | +115,5% | 65 |
| T2 | +6,2% | 0,26 | -40,3% | 14,5x | 40,6% | 2,6% | 22 | +89,3% | 74 |
| T3 | -9,0% | 0,04 | -49,7% | 12,0x | 49,5% | 1,8% | 12 | +84,5% | 62 |
| V1 (SMA10/30) | +54,0% | 0,85 | -34,4% | 18,0x | 54,5% | 3,4% | 18 | — | — |
| Médias 20/50 | +19,0% | 0,45 | -48,2% | 14,0x | 48,9% | 2,2% | 14 | — | — |
| Comprar e manter | -27,0% | -0,09 | -67,5% | 2,0x | 100,0% | 0,3% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### BTCUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -26,0% | -0,56 | -46,4% | 8,0x | 42,0% | 1,2% | 8 | +83,7% | 52 |
| T2 | -24,5% | -0,55 | -44,8% | 7,7x | 40,7% | 1,2% | 8 | +80,4% | 53 |
| T3 | -15,0% | -0,21 | -30,9% | 8,0x | 45,2% | 1,1% | 8 | +45,2% | 71 |
| V1 (SMA10/30) | -14,6% | -0,25 | -38,2% | 28,0x | 45,0% | 4,2% | 28 | — | — |
| Médias 20/50 | +22,0% | 0,56 | -29,0% | 14,0x | 50,5% | 2,3% | 14 | — | — |
| Comprar e manter | -47,6% | -0,55 | -65,4% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### ETHUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -12,2% | 0,02 | -55,2% | 6,0x | 41,7% | 1,1% | 6 | +256,4% | 65 |
| T2 | -17,4% | -0,25 | -48,2% | 6,1x | 28,8% | 1,1% | 16 | +152,5% | 50 |
| T3 | +3,4% | 0,23 | -44,9% | 4,0x | 32,1% | 0,7% | 4 | +163,2% | 64 |
| V1 (SMA10/30) | +60,7% | 0,82 | -42,7% | 26,0x | 46,6% | 5,8% | 26 | — | — |
| Médias 20/50 | +32,2% | 0,58 | -47,2% | 10,0x | 46,6% | 1,7% | 10 | — | — |
| Comprar e manter | -38,5% | -0,05 | -72,5% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### LINKUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -34,9% | -0,17 | -68,7% | 14,0x | 38,8% | 2,2% | 14 | +137,1% | 53 |
| T2 | -24,2% | -0,35 | -49,3% | 8,6x | 21,6% | 1,3% | 21 | +67,3% | 41 |
| T3 | -22,4% | 0,00 | -42,5% | 8,0x | 30,2% | 1,0% | 8 | +123,6% | 49 |
| V1 (SMA10/30) | -31,1% | -0,20 | -50,5% | 26,0x | 42,1% | 2,9% | 26 | — | — |
| Médias 20/50 | +56,1% | 0,75 | -35,0% | 12,0x | 42,4% | 2,1% | 12 | — | — |
| Comprar e manter | -53,3% | -0,14 | -74,3% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### SOLUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -54,6% | -0,78 | -63,5% | 14,0x | 39,5% | 1,5% | 14 | +106,6% | 29 |
| T2 | -45,1% | -1,05 | -51,4% | 10,7x | 25,7% | 1,3% | 21 | +69,1% | 13 |
| T3 | -27,7% | -0,26 | -40,0% | 6,0x | 27,8% | 0,8% | 6 | +90,9% | 39 |
| V1 (SMA10/30) | +29,3% | 0,55 | -42,3% | 20,0x | 43,2% | 3,2% | 20 | — | — |
| Médias 20/50 | -35,0% | -0,33 | -61,8% | 14,0x | 43,7% | 1,7% | 14 | — | — |
| Comprar e manter | -63,1% | -0,38 | -77,9% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### XRPUSDT (2025-03-01 a 2026-12-15, 655 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | -52,2% | -0,59 | -67,2% | 14,0x | 35,6% | 1,6% | 14 | +53,2% | 24 |
| T2 | -25,4% | -0,40 | -49,2% | 10,5x | 22,0% | 1,6% | 23 | +42,8% | 46 |
| T3 | -29,7% | -0,12 | -49,1% | 8,0x | 39,8% | 1,1% | 8 | +20,2% | 57 |
| V1 (SMA10/30) | -51,8% | -1,10 | -64,9% | 26,0x | 32,2% | 3,1% | 26 | — | — |
| Médias 20/50 | -35,3% | -0,54 | -52,0% | 12,0x | 29,5% | 1,6% | 12 | — | — |
| Comprar e manter | -65,5% | -0,45 | -79,3% | 2,0x | 100,0% | 0,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

## Desenvolvimento (antes de 01/03/2025)

### Carteira (desde 2021-04-10)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +113,7% | 0,63 | -59,0% | 26,7x | 52,5% | 4,1% | 26,2 | +1995,7% | 75 |
| T2 | +76,2% | 0,71 | -39,8% | 20,6x | 30,7% | 3,2% | 47 | +380,9% | 78 |
| T3 | +63,8% | 0,52 | -64,4% | 21,0x | 51,0% | 3,9% | 20,4 | +1364,1% | 63 |
| V1 (SMA10/30) | +189,8% | 0,79 | -54,2% | 53,7x | 46,6% | 14,0% | 53,6 | — | — |
| Médias 20/50 | +117,8% | 0,64 | -61,5% | 33,2x | 47,1% | 7,7% | 33,2 | — | — |
| Comprar e manter | +62,1% | 0,56 | -86,5% | 2,0x | 100,0% | 0,4% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### ADAUSDT (2019-07-20 a 2025-02-28, 2051 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +859,2% | 0,90 | -74,6% | 26,0x | 44,7% | 16,7% | 26 | +2012,6% | 86 |
| T2 | +464,5% | 0,98 | -52,3% | 20,2x | 22,5% | 8,7% | 50 | +910,7% | 88 |
| T3 | +3466,0% | 1,20 | -60,2% | 14,0x | 47,3% | 56,1% | 13 | +10649,8% | 93 |
| V1 (SMA10/30) | +4716,8% | 1,28 | -75,5% | 66,0x | 45,5% | 233,7% | 66 | — | — |
| Médias 20/50 | +6629,0% | 1,37 | -61,9% | 36,0x | 43,8% | 255,7% | 36 | — | — |
| Comprar e manter | +957,9% | 0,92 | -91,8% | 2,0x | 100,0% | 1,7% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### AVAXUSDT (2021-04-10 a 2025-02-28, 1421 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +130,2% | 0,66 | -68,9% | 20,0x | 43,0% | 5,2% | 20 | +2775,1% | 75 |
| T2 | +85,4% | 0,66 | -43,3% | 11,3x | 17,1% | 2,4% | 34 | +579,9% | 72 |
| T3 | -24,8% | 0,32 | -72,1% | 16,0x | 42,4% | 1,7% | 16 | +1577,2% | 48 |
| V1 (SMA10/30) | +93,3% | 0,61 | -74,3% | 48,0x | 45,0% | 10,4% | 48 | — | — |
| Médias 20/50 | +80,9% | 0,60 | -79,5% | 36,0x | 44,9% | 9,0% | 36 | — | — |
| Comprar e manter | -29,2% | 0,48 | -93,5% | 2,0x | 100,0% | 0,3% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### BNBUSDT (2019-07-20 a 2025-02-28, 2051 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +332,1% | 0,71 | -82,4% | 38,0x | 59,0% | 19,8% | 37 | +5470,1% | 44 |
| T2 | +136,9% | 0,58 | -61,3% | 34,0x | 39,6% | 9,7% | 80 | +1739,2% | 31 |
| T3 | +283,8% | 0,67 | -84,5% | 36,0x | 59,3% | 19,5% | 35 | +8406,9% | 38 |
| V1 (SMA10/30) | +1711,5% | 1,06 | -61,0% | 79,9x | 53,5% | 206,8% | 79 | — | — |
| Médias 20/50 | +3206,4% | 1,19 | -61,4% | 42,0x | 54,6% | 99,4% | 42 | — | — |
| Comprar e manter | +1921,6% | 1,04 | -70,9% | 2,0x | 100,0% | 3,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### BTCUSDT (2019-07-20 a 2025-02-28, 2051 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +357,5% | 0,81 | -62,6% | 32,0x | 59,7% | 10,7% | 31 | +1901,8% | 71 |
| T2 | +248,5% | 0,81 | -45,7% | 30,4x | 46,0% | 9,0% | 62 | +1127,7% | 67 |
| T3 | +377,8% | 0,83 | -56,9% | 26,0x | 61,7% | 10,3% | 25 | +1719,1% | 67 |
| V1 (SMA10/30) | +424,4% | 0,89 | -64,2% | 79,9x | 54,6% | 34,0% | 80 | — | — |
| Médias 20/50 | +358,2% | 0,83 | -59,2% | 48,0x | 54,2% | 19,8% | 48 | — | — |
| Comprar e manter | +700,5% | 0,90 | -76,6% | 2,0x | 100,0% | 1,4% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### ETHUSDT (2019-07-20 a 2025-02-28, 2051 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +443,8% | 0,79 | -75,8% | 32,0x | 60,8% | 17,9% | 32 | +2665,7% | 62 |
| T2 | +409,2% | 0,96 | -48,8% | 27,7x | 37,2% | 13,3% | 69 | +1166,6% | 79 |
| T3 | +701,8% | 0,90 | -62,2% | 20,0x | 62,5% | 15,1% | 20 | +3893,1% | 67 |
| V1 (SMA10/30) | +943,2% | 1,00 | -54,6% | 64,0x | 50,8% | 73,6% | 64 | — | — |
| Médias 20/50 | +1110,0% | 1,02 | -62,2% | 42,0x | 52,1% | 44,8% | 42 | — | — |
| Comprar e manter | +910,2% | 0,92 | -79,3% | 2,0x | 100,0% | 1,7% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### LINKUSDT (2019-08-04 a 2025-02-28, 2036 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +185,6% | 0,66 | -87,1% | 36,0x | 58,4% | 8,3% | 35 | +2200,8% | 56 |
| T2 | +251,0% | 0,79 | -50,0% | 21,7x | 26,5% | 5,7% | 64 | +633,1% | 78 |
| T3 | +20,4% | 0,48 | -94,4% | 32,0x | 54,2% | 7,2% | 31 | +2649,8% | 28 |
| V1 (SMA10/30) | +94,3% | 0,57 | -84,3% | 77,9x | 54,0% | 28,5% | 78 | — | — |
| Médias 20/50 | +8,0% | 0,45 | -90,5% | 50,0x | 52,7% | 10,4% | 50 | — | — |
| Comprar e manter | +510,5% | 0,85 | -90,2% | 2,0x | 100,0% | 1,1% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### SOLUSDT (2021-02-27 a 2025-02-28, 1463 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +1706,1% | 1,26 | -74,5% | 26,0x | 58,5% | 25,8% | 26 | +13035,6% | 88 |
| T2 | +310,1% | 1,07 | -56,6% | 15,9x | 27,5% | 5,0% | 43 | +1397,8% | 71 |
| T3 | +1409,3% | 1,20 | -79,6% | 18,0x | 59,3% | 36,8% | 18 | +11537,9% | 84 |
| V1 (SMA10/30) | +2204,3% | 1,34 | -76,6% | 58,0x | 51,1% | 98,0% | 58 | — | — |
| Médias 20/50 | +1272,1% | 1,20 | -69,9% | 28,0x | 51,0% | 46,6% | 28 | — | — |
| Comprar e manter | +987,4% | 1,09 | -96,3% | 2,0x | 100,0% | 1,8% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

### XRPUSDT (2019-07-20 a 2025-02-28, 2051 dias)

| Estratégia | Líquido | Sharpe | Queda máx. | Giro | Exposição | Custos pagos | Trocas | p95 controles | Percentil |
|---|---|---|---|---|---|---|---|---|---|
| T1 | +9,0% | 0,43 | -88,8% | 48,0x | 51,8% | 3,9% | 47 | +3410,7% | 29 |
| T2 | +149,2% | 0,60 | -51,6% | 37,1x | 27,9% | 6,5% | 82 | +748,7% | 57 |
| T3 | +0,8% | 0,41 | -92,1% | 38,0x | 46,7% | 3,5% | 37 | +2250,1% | 28 |
| V1 (SMA10/30) | +1371,4% | 0,99 | -55,2% | 69,9x | 44,9% | 47,4% | 70 | — | — |
| Médias 20/50 | +369,6% | 0,73 | -67,2% | 44,0x | 47,7% | 11,0% | 44 | — | — |
| Comprar e manter | +571,1% | 0,82 | -83,2% | 2,0x | 100,0% | 1,2% | 1 | — | — |
| Caixa | 0,0% | 0,00 | 0,0% | 0,0x | 0,0% | 0,0% | 0 | — | — |

## Limites

* Todo o histórico já foi examinado por fases anteriores; a "avaliação" não é inédita.
* Uma única janela de avaliação, majoritariamente de queda; os 8 pares são correlacionados, não são 8 provas independentes.
* Três hipóteses, sem correção para múltiplos testes (irrelevante para o resultado negativo).
* O controle circular tem poder limitado com poucas trocas; "não demonstrado" não prova que o efeito não existe.
* Sem stop, alvo, motor de risco, funding, juros sobre o caixa ou impacto de mercado; custo fixo. Não comparável com os
  números da 24-K nem com os de 1 h da 24-W.

## Verificações

`tests/test_fase24x_trend.py` (só sintéticos, 16 testes passam): causalidade alterando todo o futuro da série entregue à
função, com um teste que mostra que a verificação **reprova** uma estratégia vazada; execução na abertura seguinte e custos;
revisão só no domingo; V1 igual ao `trend()` da produção. A suíte completa não foi executada nesta frente.
