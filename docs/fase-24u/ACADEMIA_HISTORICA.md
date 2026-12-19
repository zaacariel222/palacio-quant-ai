# 24-U — Academia histórica (exploratória)
**Todo o período 2019–2026 já foi examinado pelos laboratórios V2–V4. Nada aqui é teste inédito nem evidência de rentabilidade.** Nenhum dado a partir de 16/12/2026 foi baixado ou lido.

## Inventário e armazenamento
* Já existiam (na VPS): diário de 719 pares USDT, inclusive deslistados (V3/V4), e 4 h de 323 pares (V2). No notebook: 1 h de BTC/ETH.
* Baixado agora: diário de 8 pares de data-api.binance.vision (1,8 MB, fora do repositório; hashes no `RESULTADO_ACADEMIA.json`). São todos ativos sobreviventes: **viés de sobrevivência**; o universo com deslistados é o do V3/V4.
* Estimativa para 8 pares x 8 anos em CSV: 1d ~2 MB; 4h ~10 MB; 1h ~40 MB; 30m ~75 MB; 15m ~150 MB; 5m ~450 MB; 1m ~2,3 GB (estimativa). Só o diário foi usado.
* NumPy disponível; Polars, DuckDB e PyArrow **não instalados**, e não são necessários neste volume (replay inteiro: 7.6 s no notebook).

## Qualidade dos dados
| Par | velas | início | dias faltando | duplicadas | incoerentes |
|---|---|---|---|---|---|
| BTCUSDT | 2906 | 2019-01-01 | 0 | 0 | 0 |
| ETHUSDT | 2906 | 2019-01-01 | 0 | 0 | 0 |
| SOLUSDT | 2318 | 2020-08-11 | 0 | 0 | 0 |
| BNBUSDT | 2906 | 2019-01-01 | 0 | 0 | 0 |
| XRPUSDT | 2906 | 2019-01-01 | 0 | 0 | 0 |
| ADAUSDT | 2906 | 2019-01-01 | 0 | 0 | 0 |
| LINKUSDT | 2891 | 2019-01-16 | 0 | 0 | 0 |
| AVAXUSDT | 2276 | 2020-09-22 | 0 | 0 | 0 |

## Simulador (`coletivo/replay.py`)
A regra só recebe dias já fechados; execução na abertura seguinte; custo 0.15% por lado; experiências só de operações encerradas. Testes: alterar o futuro não altera o passado (todas as regras, com e sem memória). Não registra "análise de agente" em texto: as regras são código.

## Resultado (carteira de pesos iguais; desenvolvimento 2019–2023, validação 2024–15/12/2026)
| Regra | desenv. retorno / Sharpe | valid. retorno / Sharpe | queda | custo dobrado | ops | vetos | p (Holm) | DSR |
|---|---|---|---|---|---|---|---|---|
| caixa | +0% / 0.00 | +0% / 0.00 | 0% | +0% | 0 | 0 | - | - |
| comprar_manter | +1639% / 1.20 | -32% / 0.12 | -74% | -32% | 0 | 0 | - | - |
| sma_20_50 | +2046% / 1.53 | +30% / 0.42 | -39% | +25% | 214 | 0 | 1.00 | 0.51 |
| sma_20_50+memoria | +2046% / 1.53 | +30% / 0.42 | -39% | +25% | 214 | 0 | 1.00 | 0.51 |
| rsi_reversao | +2% / 0.23 | -41% / -0.30 | -64% | -44% | 327 | 0 | 1.00 | 0.11 |
| rsi_reversao+memoria | +2% / 0.23 | -41% / -0.30 | -64% | -44% | 327 | 0 | 1.00 | 0.11 |
| bollinger_reversao | -26% / 0.06 | -14% / 0.02 | -55% | -19% | 329 | 0 | 1.00 | 0.26 |
| bollinger_reversao+memoria | -26% / 0.06 | -14% / 0.02 | -55% | -19% | 329 | 0 | 1.00 | 0.26 |
| momentum_90 | +453% / 0.97 | +1% / 0.21 | -50% | -5% | 421 | 0 | 1.00 | 0.37 |
| momentum_90+memoria | +453% / 0.97 | +1% / 0.21 | -50% | -5% | 417 | 24 | 1.00 | 0.37 |
| donchian_20_10 | +2543% / 1.84 | +3% / 0.19 | -46% | -2% | 275 | 0 | 1.00 | 0.36 |
| donchian_20_10+memoria | +2543% / 1.84 | +3% / 0.19 | -46% | -2% | 275 | 0 | 1.00 | 0.36 |

**Conclusão: nenhuma regra tem vantagem estatística.** Os ganhos de desenvolvimento desaparecem na validação. A memória (vetar entradas em situação com média passada negativa, >= 30 casos) quase nunca atuou (24 vetos em momentum) e **não melhorou nada**. 10 configurações testadas, sem busca de parâmetros. Caixa (0%) continua sendo a referência a bater. Comparação com o laboratório anterior: mesma conclusão do V4 (reprovado, melhor B com Sharpe 0,76 e p 0,23).

844 experiências com erro foram registradas na memória durante a execução (categorias: previsão incorreta, custo eliminou o ganho, excesso de confiança). A memória roda em RAM; o registro reproduzível é o próprio comando.

## Biblioteca de metodologias
Referências bibliográficas citadas de conhecimento prévio; **texto original NÃO VERIFICADO nesta sessão**. Popularidade não é evidência.

| Método | Fonte | Regra objetiva / fundamento | Limitação | Reprodução |
|---|---|---|---|---|
| Teoria de Dow | Rhea, The Dow Theory (1932) | tendência por topos e fundos confirmados | subjetiva sem regra fixa | parcial (via rompimento) |
| Wyckoff | curso de R. Wyckoff (anos 1930) | acumulação/distribuição por preço e volume | fases identificadas a posteriori | baixa sem definição objetiva |
| Price action | literatura diversa | padrões de preço sem indicador | muito discricionário | só se as regras forem fixadas antes |
| Candlesticks | Nison, Japanese Candlestick Charting Techniques (1991) | formas de 1 a 3 velas | muitas variantes: risco de garimpo | alta, com correção múltipla |
| Médias móveis | Brock, Lakonishok e LeBaron (J. Finance, 1992) | cruzamento/posição em relação à média | atraso e serra em lateralidade | feita (sma_20_50) |
| RSI | Wilder, New Concepts (1978) | sobrevenda/sobrecompra 14 períodos | falha em tendência forte | feita (rsi_reversao) |
| MACD | G. Appel (anos 1970) | diferença de médias exponenciais | redundante com médias | alta; não implementada |
| ATR | Wilder (1978) | amplitude média: dimensiona posição e stop | não dá direção | usada em risco |
| Bandas de Bollinger | Bollinger on Bollinger Bands (2001) | média +- 2 desvios | banda rompida pode seguir | feita (bollinger_reversao) |
| VWAP | Berkowitz, Logue e Noser (J. Finance, 1988) | preço médio ponderado por volume | referência de execução, intradiário | exige intradiário |
| Volume Profile | Steidlmayer (Market Profile, anos 1980) | volume por faixa de preço | exige dados finos | exige intradiário |
| Momentum | Jegadeesh e Titman (J. Finance, 1993; ações) | retorno passado persiste | quedas bruscas do próprio fator | feita (momentum_90) |
| Reversão à média | De Bondt e Thaler (J. Finance, 1985; ações) | excessos revertem | faca caindo | feita (RSI/Bollinger) |
| Análise quantitativa | E. Chan, Quantitative Trading (2009) | hipóteses testáveis com custos | sobreajuste | é o método do laboratório |
| Regimes de mercado | Hamilton (Econometrica, 1989) | estados com parâmetros próprios | detecta com atraso | parcial (acima/abaixo da média 200) |
| Microestrutura | Kyle (Econometrica, 1985) | fluxo e liquidez movem preço | exige livro de ofertas | sem dados históricos no projeto |
| Rompimento (Turtles) | relatos sobre R. Dennis/W. Eckhardt, futuros, 1983 | máxima de 20 dias, saída por mínima de 10 | muitas falsas rupturas | feita (donchian_20_10) |

## Evidências (verificadas só em resumos de busca)
* Contra/cautela: [Park e Irwin 2007](https://ideas.repec.org/a/bla/jecsur/v21y2007i4p786-826.html): muitos estudos positivos têm garimpo de dados e custos mal tratados. [Sullivan, Timmermann e White 1999](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf): a melhor regra não foi significativa fora da amostra.
* A favor, com ressalvas, em cripto: [estudo com ~15 mil regras](https://link.springer.com/article/10.1007/s10479-019-03357-1) acha previsibilidade, mas não para BTC fora da amostra.

## Traders citados (nenhum histórico auditado encontrado ou verificado)
| Nome | Mercado | Método divulgado | Registro auditável |
|---|---|---|---|
| Richard Dennis / William Eckhardt | futuros | tendência por rompimento (Turtles) | [relatos](https://en.wikipedia.com/wiki/Richard_Dennis) secundários; NÃO VERIFICADO |
| Ed Seykota | futuros | seguimento de tendência | NÃO VERIFICADO |
| Linda Raschke | futuros/ações | padrões de curto prazo | NÃO VERIFICADO |
| Larry Williams | futuros | rompimento de volatilidade, sazonalidade | NÃO VERIFICADO |
| Mark Minervini | ações | crescimento + tendência | NÃO VERIFICADO |
| Andreas Clenow | futuros/ações | momentum e tendência sistemáticos | NÃO VERIFICADO |
| Ernest Chan | ações/futuros | quantitativo (livros) | NÃO VERIFICADO |

Nada disso se transfere automaticamente para cripto. Operações perdedoras individuais não estão disponíveis.
