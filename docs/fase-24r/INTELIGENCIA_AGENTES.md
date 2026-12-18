# Inteligência real dos agentes — Fase 24-R, Missão 2 (e Missão 3)

> **Leitura obrigatória antes dos números.** Os 16 analistas de regras são **fórmulas determinísticas**. "Acertar" aqui significa
> *calcular corretamente e recusar dado ruim* — **não** significa prever o mercado, ter discernimento ou gerar lucro.
> Os agentes que dependem de modelo de linguagem (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, e a triagem de IA do ORACLE) **não foram avaliados**:
> não houve chamada paga (proibida), e **não se usou resposta simulada de IA como prova**. Eles ficam **NÃO VERIFICADOS**.

## Dados e proteção do período reservado

Candles reais da Binance (`data-api.binance.vision`, 1 h) de BTC, ETH, BNB, ADA, SOL e XRP; Fear & Greed real (3.234 registros).
O leitor (`research/fase24/excelencia_24r/dados_reais.py`) **descarta tudo a partir de 16/12/2026 00:00 UTC antes de entrar na memória**
(teste `test_leitor_real_nunca_carrega_periodo_reservado`). O último candle lido foi 11/12/2026 23:00 UTC em todos os ativos. Os CSV não são versionados.

## Bateria independente (390 janelas reais de 150 candles; `bateria_inteligencia.py`; resultado em `RESULTADO_INTELIGENCIA.json`)

Cada teste compara a saída do agente (versão v4) com **recomputação independente** feita na própria bateria.

| Dimensão pedida | Teste | Resultado | Status |
|---|---|---|---|
| Interpretar informação | sinal do TREND = sinal de SMA10 − SMA30 recalculado | 369/369 | MEDIDO |
| Raciocínio quantitativo | valores SMA10/SMA30 do TREND; razão e ressalva do VOLUME; suporte/resistência/estado do LEVELS; estatística t do EINSTEIN | 369/369 cada | MEDIDO |
| Detectar inconsistências | 6 tipos de defeito injetados (NaN, preço negativo, high<low, pico, duplicado, fora de ordem) × 4 agentes: nenhum aceita em silêncio | 8.856/8.856 | MEDIDO |
| Reconhecer incerteza | histórico insuficiente → `sem_dados` + WAIT (TREND, EINSTEIN, CHRONOS, MULTIVERSE) | 1.476/1.476 | MEDIDO |
| Reconhecer limitações | CHRONOS declara "dentro da amostra; não prevê o futuro" | 369/369 | MEDIDO |
| Fonte e dado social | PULSE com 200 registros reais de Fear & Greed; valores impossíveis (−5, 150, "abc", None, NaN) recusados | 200/200 e 5/5 | MEDIDO |
| Memória contextual | `resultados_ate`/`semelhantes_ate` nunca devolvem desfecho posterior ao corte | 51/51 | MEDIDO (memória de regras; não a de IA) |
| Discordância fundamentada | exige o conselho de IA real | — | **NÃO VERIFICADO** |
| Qualidade da justificativa | idem; só há 3 chamadas reais de IA nos registros de produção | — | **NÃO VERIFICADO** |
| Detecção de informação falsa pelo modelo de linguagem | idem (a recusa por regras está medida acima) | — | **NÃO VERIFICADO** |
| Confiabilidade de fonte (ORACLE com IA) | 32/92 ciclos de produção falharam por cota; sem amostra | — | **NÃO VERIFICADO** |

21 das 390 janelas reais continham uma **lacuna real** de candles (paradas da exchange). A v4 as recusa (WAIT); a v1 as aceitava. Foram contadas à parte,
nem como acerto nem como erro.

**Limite honesto do que 100% significa:** os testes verificam que o agente calcula o que diz calcular. Que TREND/VOLUME/LEVELS tenham valor preditivo é outra pergunta,
e a resposta medida na 24-M é **não**: nenhum agente teve contribuição estatisticamente demonstrada, e todas as estratégias foram reprovadas contra ficar em caixa.

## Missão 3 — falsos positivos e falsos negativos (`validar_detectores_reais.py`; `RESULTADO_DETECTORES_REAIS.json`)

4.627 janelas reais (6 ativos, passo de 97 candles). Verdade de referência = verificação simples e independente nos dados brutos
(lacuna, preço ≤ 0/não finito, high<low, último candle sem volume, mercado parado).

| Detector | Verdadeiros positivos | Falsos positivos | Falsos negativos | Verdadeiros negativos |
|---|---|---|---|---|
| SENTINEL original (v1) | 211 | **0** | 0 | 4.416 |
| SENTINEL v3 (blindado) | 211 | **0** | 0 | 4.416 |
| SENTINEL v4 (experimental) | 211 | **0** | 0 | 4.416 |

Os 211 positivos são todos "lacunas nos candles". **A v4 não bloqueou nenhum dado real legítimo**, inclusive nos 40 maiores movimentos de 1 h da história
(até 33,7%), testados em 3 defasagens (120 testes, 0 bloqueios indevidos). Nas 73 janelas limpas comparadas, os 9 agentes de candles da v4 deram
saída **idêntica** à da v1 (0 recusas indevidas, 0 diferenças).

**Falsos negativos por injeção** (300 janelas reais limpas × 12 tipos de corrupção; fração detectada):

| Corrupção | v1 | v3 | v4 |
|---|---|---|---|
| NaN, infinito, preço negativo, preço zero, high<low, volume negativo | 0% | 100% | 100% |
| pico alto / pico baixo (outlier) | 0% | 0% | **100%** |
| duplicado, fora de ordem, candle do futuro | 100% | 100% | 100% |
| lacuna (3 a 29 candles removidos) | 89,7% | 89,7% | 89,7% |

Isto confirma, com dados reais, os defeitos da v1 apontados em 24-P/24-Q (cegueira a NaN/negativos/high<low) e o ganho da v4 (picos). Os 10,3% de "lacunas não detectadas"
**não são falha dos detectores**: o corruptor apaga de 3 a 29 candles a partir de uma posição sorteada e, quando a posição fica perto do fim da janela, apenas encurta a janela
(não cria buraco). A probabilidade aritmética disso (~9–10%) bate com o valor observado; foi verificado lendo o código do corruptor, não com um teste dedicado.

**Dados ausentes, agente indisponível e informação conflitante:** cobertos pela matriz de 24-Q (22 cenários + 17 de 24-P: livro lixo, notícia malformada, posição sem cotação,
patrimônio zero, etc.), reexecutada no Linux (748 testes passando). Nenhuma compra em ciclo de dado ruim em 500 ciclos de estabilidade.

## Como avaliar o que falta (sem gastar nada agora)

Quando o fundador autorizar chamadas pagas, a bateria de IA deve usar: (a) casos com gabarito objetivo (manchete falsa com data futura, números contraditórios entre fontes,
pergunta sem dados suficientes → a resposta correta é "não sei"); (b) pontuação por regra, não por outro modelo; (c) orçamento prévio (≈ US$ 0,032 por ciclo completo do conselho,
limite US$ 0,50/dia); (d) pré-registro dos critérios antes de rodar. Sem isso, "inteligência comprovada" não pode ser declarada.
