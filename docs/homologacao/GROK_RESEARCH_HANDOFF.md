# GROK_RESEARCH_HANDOFF — pesquisa de baixa frequência (21/12/2026)

> Branch `claude/hml-baixa-frequencia`. SIMULAÇÃO. Nenhum dado depois do corte, nenhuma chamada paga, nenhum dinheiro real, nada em produção, nenhum experimento congelado alterado.
> Este arquivo é GERADO por `research/homologacao/baixa_frequencia/relatorio.py` a partir dos JSON agregados (números não digitados à mão). Pré-registro (congelado, commit anterior a qualquer resultado): `PRE_REGISTRO_BAIXA_FREQUENCIA.md`; auditoria das recomendações: `AUDITORIA_RECOMENDACOES_GROK.md`.

## Veredito

**NENHUMA ESTRATÉGIA APROVADA.** Nenhuma das três hipóteses cumpriu os 6 critérios do pré-registro.

* Todo o histórico (2019 a 2026-12-14) já havia sido consultado em fases anteriores. **Tudo aqui é exploratório**; não existe resultado "fora da amostra" limpo.
* Os três candidatos têm retorno líquido positivo e queda máxima menor que o B&H 50/50 na janela inteira, e ganham do caixa de forma significativa depois de Holm (efeito dominado por 2020-2021, ver estabilidade). Mas **nenhum supera o comprar-e-manter de exposição equivalente de forma estatisticamente distinguível** (critério 2: o limite inferior do IC95% da diferença é negativo nas três). Em outras palavras: o ganho sobre o caixa é, em boa parte, o prêmio de risco de estar comprado em BTC/ETH em 2019-2021, não habilidade de timing demonstrada.
* O sistema original (429 operações) perdeu US$ 743.51 na janela de 2025-26; as hipóteses lentas ficaram positivas **na mesma janela curta** (tabela abaixo), mas essa janela tem só ~21 meses e não generaliza.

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
Saídas: `docs/homologacao/dados/baixa_frequencia{,_agentes,_viabilidade,_dados}.json`. Duas execuções seguidas produziram arquivos com SHA-256 idêntico. Semente única 20261221; sem aleatoriedade fora das sementes declaradas. Módulos: `dados.py` (leitor com corte duro), `bf_motor.py` (motor diário), `bf_estrategias.py` (H-LF1/2/3, SMA, B&H, controle aleatório), `bf_estatistica.py`, `bf_analise.py`, `bf_agentes.py`, `bf_viabilidade.py` (prefixo `bf_` evita colisão com módulos homônimos da Fase 11).
Validações do motor: caso manual calculado à mão (entrada e saída com custo), encerramento final com custo, execução somente na abertura de d+1, sem alavancagem, ausência de vazamento (alterar/truncar o futuro não muda decisões passadas), e conferência independente do bolso BTC de H-LF1 por forma fechada (116 operações, patrimônio final idêntico).

## 3. Dados utilizados
Candles diários UTC de BTCUSDT e ETHUSDT (spot), arquivos locais fora do git. Corte duro: `open_time` ≤ 2026-12-14 00:00 UTC.
| Ativo | Primeira | Última | Candles | Lacunas | Linhas pós-corte descartadas | SHA-256 do arquivo | SHA-256 das linhas ≤ corte |
|---|---|---|---|---|---|---|---|
| BTCUSDT | 2019-01-01 | 2026-12-14 | 2905 | 0 | 1 | `e76db42a77c5e3bf99742557273f35e57eb34a612c3fd02562f8ba6d36606db8` | `81152ff80d531f01c5ca301fe039601428cea173b96699a569828d82c21ec6fc` |
| ETHUSDT | 2019-01-01 | 2026-12-14 | 2905 | 0 | 1 | `f213b9516c5b7875d54ef0b5a891c8498733dcf1b7502986d8982a7334866f18` | `ec41a1ae06bed8f460675c8919bd10e5459093d8d1e69a8da19fb354625ff726` |

Cada arquivo local contém **1 linha além do corte** (candle de 2026-12-15): o leitor a descarta sem convertê-la em número, e o hash das linhas ≤ corte está registrado. Janela de simulação: 2019-01-31 (1º dia com 30 retornos) a 2026-12-14 = 2875 dias (7.87 anos). Capital US$ 10,000, 50/50 BTC/ETH (bolsos) em H-LF1/2; capital único em H-LF3. Nenhum candle é gravado no repositório.
Sinais de agentes: cache horário real local (`sinais.py` do campeonato; sem IA), 2025-03-01 a 2026-12-14.

## 4. Resultados principais (cenário `oficial`: 0,10% taxa + 0,05% slippage por lado)
| Estratégia | Retorno líq. % | Anualiz. % | Queda máx. % | Sharpe | Sortino | Profit factor | Ops | Meses +/− | Pior seq. perdas | Custos US$ | Expo. média % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | 4 629.9 | 63.2 | -49.1 | 1.26 | 1.93 | 1.75 | 219 | 44/42 | 14 | 70 180 | 55.4 |
| H-LF2 controle de vol. | 1 569.3 | 43.0 | -33.9 | 1.34 | 2.15 | 1.80 | 219 | 44/42 | 14 | 24 950 | 39.0 |
| H-LF3 rotação BTC/ETH/caixa | 5 222.0 | 65.7 | -55.5 | 1.17 | 1.76 | 2.02 | 70 | 49/36 | 5 | 43 628 | 64.1 |
| SMA 20/50 (referência) | 1 839.9 | 45.7 | -55.6 | 1.02 | 1.51 | 2.07 | 58 | 44/38 | 10 | 8 933 | 53.9 |
| Comprar e manter 50/50 | 1 212.3 | 38.7 | -77.1 | 0.83 | 1.19 | — | 2 | 54/41 | 0 | 212 | 100.0 |
| B&H exposição equiv. a LF1 | 672.5 | 29.6 | -75.2 | 0.73 | 1.05 | — | 2 | 54/41 | 0 | 118 | 90.3 |
| B&H exposição equiv. a LF2 | 473.6 | 24.8 | -73.5 | 0.68 | 0.97 | — | 2 | 54/41 | 0 | 83 | 84.0 |
| B&H exposição equiv. a LF3 | 777.7 | 31.8 | -75.8 | 0.76 | 1.08 | — | 2 | 54/41 | 0 | 136 | 92.8 |
| Caixa | 0.0 | 0.0 | 0.0 | 0.00 | 0.00 | — | 0 | 0/0 | 0 | 0 | 0.0 |

Custos: taxa de tabela é **observada** (0,10% Spot padrão; página oficial conferida pela biblioteca de conhecimento do projeto, não reconferida por mim); slippage de 0,05% é **estimado** (premissa; medições de livro do HF-3 não foram usadas).
| Cenário oficial | Taxa de tabela 0,10% (observada) US$ | Slippage 0,05% (ESTIMADO, premissa) US$ | Nocional negociado US$ |
|---|---|---|---|
| H-LF1 TSMOM 30d | 46 787 | 23 393 | 46 786 868 |
| H-LF2 controle de vol. | 16 634 | 8 317 | 16 633 502 |
| H-LF3 rotação BTC/ETH/caixa | 29 086 | 14 543 | 29 085 654 |
| SMA 20/50 (referência) | 5 955 | 2 978 | 5 955 335 |
| Comprar e manter 50/50 | 141 | 71 | 141 408 |

### Sensibilidade aos 4 cenários pré-definidos de custo
| Retorno líquido % por cenário | baixo | oficial | elevado | estresse |
|---|---|---|---|---|
| H-LF1 TSMOM 30d | 5 222.1 | 4 629.9 | 4 149.1 | 2 981.3 |
| H-LF2 controle de vol. | 1 753.8 | 1 569.3 | 1 425.1 | 1 063.6 |
| H-LF3 rotação BTC/ETH/caixa | 5 648.0 | 5 222.0 | 4 862.2 | 3 922.3 |
| SMA 20/50 (referência) | 1 901.7 | 1 839.9 | 1 785.3 | 1 630.6 |
| Comprar e manter 50/50 | 1 213.7 | 1 212.3 | 1 210.9 | 1 207.0 |
| B&H exposição equiv. a LF1 | 673.0 | 672.5 | 672.1 | 670.8 |
| B&H exposição equiv. a LF2 | 474.2 | 473.6 | 473.1 | 471.7 |
| B&H exposição equiv. a LF3 | 778.2 | 777.7 | 777.2 | 775.9 |
| Caixa | 0.0 | 0.0 | 0.0 | 0.0 |

Cenários: `baixo` 0,075%+0,02%; `oficial` 0,10%+0,05%; `elevado` 0,10%+0,10%; `estresse` 0,15%+0,20% (por lado). Sensibilidade descritiva à janela de momentum (fora do Holm; já testada na Fase 06): L=20: 1385% (queda -62%, 306 ops); L=60: 2787% (queda -57%, 118 ops).

### Inferência (bootstrap estacionário, bloco médio 20, 5.000 reamostragens, semente 20261221; Holm sobre 6 testes; α=0,05 unilateral)
| Hipótese | Dif. média diária vs B&H equiv. (pb) | IC95% | p / p Holm | IC95% vs caixa (pb) | p / p Holm (vs caixa) | IC95% dif. Sharpe vs B&H equiv. | DSR N=145 | DSR N=300 |
|---|---|---|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | 4.27 | [-2.38; 11.19] | 0.1082 / 0.2501 | [6.85; 27.46] | 0.0010 / 0.0050 | [0.07; 1.00] | 0.809 | 0.738 |
| H-LF2 controle de vol. | 0.47 | [-6.82; 7.95] | 0.4569 / 0.4569 | [4.33; 18.04] | 0.0006 / 0.0036 | [0.13; 1.18] | 0.870 | 0.811 |
| H-LF3 rotação BTC/ETH/caixa | 5.29 | [-2.23; 13.07] | 0.0834 / 0.2501 | [7.47; 30.18] | 0.0010 / 0.0050 | [-0.06; 0.90] | 0.730 | 0.647 |

DSR = Sharpe deflacionado (Bailey & López de Prado) com N=145 e N=300 testes e T=7.87 anos; valores < 0,95 não rejeitam "Sharpe nulo" após a deflação. Premissa de independência dos retornos: **limitação** (retornos de cripto têm caudas pesadas e clusters de volatilidade).

### Os 6 critérios do pré-registro
| Hipótese | 1 retorno>0 (oficial) | 2 IC>0 vs B&H equiv. e Holm<0,05 vs caixa | 3 queda ≤ B&H 50/50 | 4 retorno>0 (elevado) | 5 regimes e folds | 6 percentil ≥ 95 (controle) | Veredito |
|---|---|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | passa | FALHA | passa | passa | passa | passa | REPROVADA |
| H-LF2 controle de vol. | passa | FALHA | passa | passa | passa | passa | REPROVADA |
| H-LF3 rotação BTC/ETH/caixa | passa | FALHA | passa | passa | passa | passa | REPROVADA |

Detalhe do critério 5 (duas leituras do texto ambíguo, ambas exigidas, mais as folds): ver "Desvios e interpretações".

### Estabilidade por regime e por fold
| Retorno composto % no grupo (oficial) | R1 acima SMA200 | R1 abaixo SMA200 | R2 vol. baixa | R2 vol. média | R2 vol. alta |
|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | 1 243.0 | 62.9 | 314.4 | 551.2 | 60.3 |
| H-LF2 controle de vol. | 593.1 | 21.9 | 237.9 | 210.3 | 49.3 |
| H-LF3 rotação BTC/ETH/caixa | 659.3 | 173.2 | 678.8 | 314.5 | 64.8 |
| SMA 20/50 (referência) | 877.4 | -4.6 | 125.0 | 263.9 | 146.5 |
| Comprar e manter 50/50 | 745.0 | -39.4 | 179.5 | 27.8 | 203.3 |

| R3 ano-calendário, retorno % | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | 47.6 | 370.5 | 202.6 | -30.8 | 78.9 | 20.1 | 46.6 | 3.3 |
| H-LF2 controle de vol. | 49.6 | 198.7 | 78.9 | -23.7 | 78.3 | 22.4 | 21.5 | 3.1 |
| H-LF3 rotação BTC/ETH/caixa | 45.7 | 347.6 | 177.8 | -16.7 | 81.4 | 26.1 | 26.1 | 22.4 |
| SMA 20/50 (referência) | 48.1 | 235.2 | 198.3 | -42.9 | 34.6 | 33.5 | 31.8 | -3.2 |
| Comprar e manter 50/50 | 65.2 | 363.7 | 212.8 | -66.5 | 110.2 | 73.7 | -8.8 | -50.8 |

| Folds de 12 meses (a partir de 31/01/2019; a 8ª é parcial), retorno % | F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 |
|---|---|---|---|---|---|---|---|---|
| H-LF1 TSMOM 30d | 81.0 | 465.3 | 105.3 | -14.1 | 24.7 | 33.9 | 26.0 | 24.6 |
| H-LF2 controle de vol. | 71.8 | 211.7 | 49.4 | -4.1 | 29.6 | 30.4 | 7.9 | 19.3 |
| H-LF3 rotação BTC/ETH/caixa | 70.8 | 451.9 | 99.9 | -2.0 | 39.9 | 37.8 | 9.1 | 37.1 |
| SMA 20/50 (referência) | 71.1 | 329.0 | 101.8 | -32.2 | 12.7 | 38.8 | 12.0 | 10.3 |
| Comprar e manter 50/50 | 124.9 | 408.8 | 54.7 | -39.8 | 61.6 | 76.7 | -18.1 | -47.4 |
| B&H exposição equiv. a LF1 | 69.3 | 301.3 | 51.2 | -38.1 | 57.3 | 73.3 | -17.6 | -45.9 |
| B&H exposição equiv. a LF2 | 48.8 | 241.4 | 48.2 | -36.6 | 53.7 | 70.4 | -17.2 | -44.6 |
| B&H exposição equiv. a LF3 | 80.1 | 327.4 | 52.2 | -38.6 | 58.5 | 74.3 | -17.8 | -46.4 |

### Controle aleatório de giro equivalente (1.000 trajetórias; mesmo nº de entradas e mesmo tempo em posição por bolso)
| Hipótese | Retorno da estratégia % | Média do controle % | p5–p95 do controle % | Percentil da estratégia |
|---|---|---|---|---|
| H-LF1 TSMOM 30d | 4 629.9 | 374.6 | [2.4; 1197.6] | 100.0 |
| H-LF2 controle de vol. | 1 569.3 | 264.1 | [40.1; 626.1] | 99.8 |
| H-LF3 rotação BTC/ETH/caixa | 5 222.0 | 710.0 | [-29.0; 2474.5] | 98.6 |

O controle aleatório tem o mesmo giro, mas não o mesmo momento: bater o 95º percentil mostra que o **timing** vale mais que sorteio com o mesmo giro, o que é compatível com o prêmio de tendência de BTC/ETH; não prova superioridade sobre o B&H de mesma exposição (critério 2).

### Estratégia original, janela comum e curta
| Janela 2025-03-02 a 2026-12-14 (CURTA) | Resultado | Retorno % |
|---|---|---|
| Sistema original (429 operações) | -743.51 US$ | -7.44 (se capital US$ 10.000, premissa) |
| H-LF1 TSMOM 30d | — | 65.16 |
| H-LF2 controle de vol. | — | 36.05 |
| H-LF3 rotação BTC/ETH/caixa | — | 61.57 |
| SMA 20/50 (referência) | — | 28.04 |
| Comprar e manter 50/50 | — | -48.56 |
| Caixa | — | 0.00 |

## 5. Contribuição dos agentes (missão 7)
Pergunta: melhoria líquida real ou só menos operações? "Bruto" = mesmo sinal com custo zero (se a melhoria desaparece no bruto, era giro). Período 2025-03-01 a 2026-12-14 (654 dias; janela curta; B&H 50/50 nessa janela: -42.4%). Regra do conselho = a de `coletivo.conselho.deliberar` (≥2 votos e estritamente maior). A inferência vs caixa usa Holm sobre todas as variantes da família (**família não pré-registrada: exploratória**).
**Conselho TREND+VOLUME+EINSTEIN+NEURAL (as 4 pedidas)**
| Variante | Líq. % | Bruto (custo 0) % | Ops | Custos US$ | Expo. % | Controle mesmo giro % | Percentil | p vs caixa | p Holm (família) |
|---|---|---|---|---|---|---|---|---|---|
| completo | -20.0 | -4.4 | 121 | 1 746 | 17.3 | -20.5 | 56 | 0.783 | 1.000 |
| sem_EINSTEIN | -20.5 | -5.6 | 116 | 1 633 | 15.8 | -19.5 | 52 | 0.815 | 1.000 |
| sem_NEURAL | -3.9 | -1.3 | 18 | 283 | 2.5 | -2.7 | 47 | 0.620 | 1.000 |
| sem_TREND | -3.6 | -2.4 | 8 | 119 | 6.0 | -2.5 | 51 | 0.627 | 1.000 |
| sem_VOLUME | 38.8 | 51.6 | 66 | 1 187 | 48.8 | -23.6 | 99 | 0.149 | 1.000 |
| solo_EINSTEIN | -3.1 | -2.5 | 4 | 69 | 38.4 | -4.1 | 58 | 0.467 | 1.000 |
| solo_NEURAL | -40.2 | -27.1 | 133 | 1 946 | 47.8 | -32.4 | 39 | 0.844 | 1.000 |
| solo_TREND | -45.2 | -10.2 | 329 | 3 702 | 49.8 | -50.2 | 69 | 0.887 | 1.000 |
| solo_VOLUME | 0.0 | 0.0 | 0 | 0 | 0.0 | — | — | — | — |

| Agente X | completo − sem X, líquido (pp) | idem, bruto (pp) | Δ operações (com X − sem X) | Leitura |
|---|---|---|---|---|
| EINSTEIN | 0.5 | 1.2 | 5 | melhora o líquido e o bruto (efeito de sinal) |
| NEURAL | -16.1 | -3.1 | 103 | não melhora o líquido |
| TREND | -16.4 | -2.0 | 113 | não melhora o líquido |
| VOLUME | -58.8 | -55.9 | 55 | não melhora o líquido |

**Extensão com LEVELS e VISION (têm sinal histórico real)**
| Variante | Líq. % | Bruto (custo 0) % | Ops | Custos US$ | Expo. % | Controle mesmo giro % | Percentil | p vs caixa | p Holm (família) |
|---|---|---|---|---|---|---|---|---|---|
| completo | -15.6 | 5.4 | 149 | 2 147 | 21.3 | -25.5 | 74 | 0.767 | 1.000 |
| sem_EINSTEIN | -15.8 | 5.1 | 148 | 2 160 | 20.6 | -24.9 | 73 | 0.761 | 1.000 |
| sem_LEVELS | -20.5 | -2.4 | 137 | 1 941 | 20.4 | -24.5 | 65 | 0.827 | 1.000 |
| sem_NEURAL | 15.8 | 30.2 | 78 | 1 285 | 14.0 | -14.3 | 96 | 0.178 | 1.000 |
| sem_TREND | 24.2 | 31.1 | 36 | 637 | 13.1 | -8.0 | 95 | 0.134 | 1.000 |
| sem_VISION | -19.6 | -2.2 | 134 | 1 971 | 18.7 | -23.4 | 64 | 0.771 | 1.000 |
| sem_VOLUME | -4.0 | 13.3 | 114 | 1 912 | 47.8 | -29.1 | 89 | 0.460 | 1.000 |
| solo_EINSTEIN | -3.1 | -2.5 | 4 | 69 | 38.4 | -3.1 | 58 | 0.467 | 1.000 |
| solo_LEVELS | -15.5 | -13.4 | 18 | 270 | 42.4 | -5.9 | 45 | 0.602 | 1.000 |
| solo_NEURAL | -40.2 | -27.1 | 133 | 1 946 | 47.8 | -31.3 | 38 | 0.844 | 1.000 |
| solo_TREND | -45.2 | -10.2 | 329 | 3 702 | 49.8 | -49.8 | 69 | 0.887 | 1.000 |
| solo_VISION | -29.2 | -22.6 | 59 | 868 | 48.7 | -21.8 | 41 | 0.679 | 1.000 |
| solo_VOLUME | 0.0 | 0.0 | 0 | 0 | 0.0 | — | — | — | — |

| Agente X | completo − sem X, líquido (pp) | idem, bruto (pp) | Δ operações (com X − sem X) | Leitura |
|---|---|---|---|---|
| EINSTEIN | 0.2 | 0.3 | 1 | melhora o líquido e o bruto (efeito de sinal) |
| LEVELS | 4.9 | 7.8 | 12 | melhora o líquido e o bruto (efeito de sinal) |
| NEURAL | -31.4 | -24.8 | 71 | não melhora o líquido |
| TREND | -39.7 | -25.6 | 113 | não melhora o líquido |
| VISION | 4.0 | 7.6 | 15 | melhora o líquido e o bruto (efeito de sinal) |
| VOLUME | -11.6 | -7.9 | 35 | não melhora o líquido |

* ORACLE e MAGNUS: dependem de IA paga e **não têm sinal histórico**; nada foi inventado. Entregues: contrato de exportação (JSON Schema, em `baixa_frequencia_agentes.json` e `agentes.contrato_exportacao()`) e a ferramenta de ablação testada com sinais sintéticos (rotulados SINTÉTICO nos testes). Para avaliar de verdade, é preciso gravar os votos reais em operação (prospectivo, com `gravado_em_ms` provando que não são retrospectivos).
* Demais agentes (CHRONOS, MULTIVERSE, ATLAS, SENTINEL, GUARDIAN, CAPITAL, SHIELD e os restantes): **sem evidência histórica disponível** (sem sinal direcional próprio ou dependem de IA/dados de risco).
* Leitura honesta: nenhuma variante tem p de Holm < 0,05 contra o caixa. Remover VOLUME (que só vota WAIT) do conselho de 4 vozes dá resultado positivo na janela curta (percentil alto no controle de mesmo giro), mas é uma entre 20 variantes testadas na mesma janela de 21 meses, num período em que o B&H caiu; **não é evidência de valor do agente**, no máximo hipótese para sombra prospectiva. EINSTEIN: contribuição líquida de ~0 com 4 a 5 operações: sem significado.

## 6. Viabilidade financeira (missão 8)
Custos fixos (lidos do repositório):
* `dominio_brl_mes`: 27.76: docs/fase-24m/CUSTOS.md (R$ 333,08/ano, já pago até 14/12/2027) / 12
* `ia_usd_mes_medido`: 1.50: docs/fase-24/AUDITORIA_24A_24B_24E.md (IA medida ≈ US$ 1,5/mês); outros documentos citam US$ 2 a US$ 2,8 (24I, 24L); medidas pontuais, não contínuas
* `ia_usd_mes_teto`: 5.00: docs/homologacao/CUSTOS_E_MEMORIA.md (orçamento US$ 5/mês)
* `vps_brl_mes`: 108.99: docs/fase-24/AUDITORIA_24A_24B_24E.md (linha 'VPS KVM 2') e docs/fase-24m/CUSTOS.md; pago até 14/01/2027, sem renovação automática; preço após essa data: NÃO VERIFICADO
Câmbio é parâmetro (R$ 5,00/5,50/6,00 por US$); **o câmbio atual NÃO foi verificado**. Preço da VPS depois de 14/01/2027, impostos, custo de conversão cambial, lote mínimo e depósito mínimo da corretora: NÃO VERIFICADOS. Taxas e slippage já estão dentro dos retornos simulados.
| Capital R$ | IA | Custo fixo R$/mês (câmbio 5,50) | Retorno mensal necessário % | Custos fixos/ano % do capital | Meses até custos fixos = capital |
|---|---|---|---|---|---|
| 500 | medido | 145.00 | 29.00 | 348.0 | 3.4 |
| 1000 | medido | 145.00 | 14.50 | 174.0 | 6.9 |
| 5000 | medido | 145.00 | 2.90 | 34.8 | 34.5 |
| 10000 | medido | 145.00 | 1.45 | 17.4 | 69.0 |
| 50000 | medido | 145.00 | 0.29 | 3.5 | 344.8 |
| 500 | teto | 164.25 | 32.85 | 394.2 | 3.0 |
| 1000 | teto | 164.25 | 16.42 | 197.1 | 6.1 |
| 5000 | teto | 164.25 | 3.28 | 39.4 | 30.4 |
| 10000 | teto | 164.25 | 1.64 | 19.7 | 60.9 |
| 50000 | teto | 164.25 | 0.33 | 3.9 | 304.4 |

Quando os custos fixos engolem o capital: com R$ 500 e R$ 1.000 o retorno mensal necessário só para pagar a infraestrutura fica entre ~14% e ~33% ao mês (muito acima do que a evidência sustenta como meta); a partir de ~R$ 5.000 o requisito cai para poucos % e a partir de R$ 50.000 fica em fração de ponto percentual.
Capital de equilíbrio implícito pelos retornos mensais **históricos médios** (média aritmética dos meses de 2019-2026, cenário oficial; dominada por 2020-2021; NÃO é projeção):
| Hipótese | IA | Câmbio | Retorno mensal histórico médio % | Capital de equilíbrio R$ |
|---|---|---|---|---|
| lf1 | medido | 5.0 | 5.12 | 2 818 |
| lf2 | medido | 5.0 | 3.46 | 4 169 |
| lf3 | medido | 5.0 | 5.39 | 2 676 |
| lf1 | teto | 5.0 | 5.12 | 3 160 |
| lf2 | teto | 5.0 | 3.46 | 4 674 |
| lf3 | teto | 5.0 | 5.39 | 3 001 |
| lf1 | medido | 5.5 | 5.12 | 2 833 |
| lf2 | medido | 5.5 | 3.46 | 4 190 |
| lf3 | medido | 5.5 | 5.39 | 2 690 |
| lf1 | teto | 5.5 | 5.12 | 3 209 |
| lf2 | teto | 5.5 | 3.46 | 4 747 |
| lf3 | teto | 5.5 | 5.39 | 3 047 |
| lf1 | medido | 6.0 | 5.12 | 2 847 |
| lf2 | medido | 6.0 | 3.46 | 4 212 |
| lf3 | medido | 6.0 | 5.39 | 2 704 |
| lf1 | teto | 6.0 | 5.12 | 3 257 |
| lf2 | teto | 6.0 | 3.46 | 4 819 |
| lf3 | teto | 6.0 | 5.39 | 3 093 |

Resultado histórico médio aplicado ao capital (IA no teto de US$ 5; câmbio 5,50), **sem projeção nem promessa**:
| Hipótese | Capital R$ | Resultado histórico médio/mês R$ | Custo fixo/mês R$ (IA no teto) | Após custos fixos R$/mês |
|---|---|---|---|---|
| lf1 | 500 | 25.60 | 164.25 | -138.65 |
| lf2 | 500 | 17.30 | 164.25 | -146.95 |
| lf3 | 500 | 26.95 | 164.25 | -137.29 |
| lf1 | 1000 | 51.19 | 164.25 | -113.06 |
| lf2 | 1000 | 34.60 | 164.25 | -129.64 |
| lf3 | 1000 | 53.91 | 164.25 | -110.34 |
| lf1 | 5000 | 255.95 | 164.25 | 91.70 |
| lf2 | 5000 | 173.01 | 164.25 | 8.77 |
| lf3 | 5000 | 269.53 | 164.25 | 105.28 |
| lf1 | 10000 | 511.90 | 164.25 | 347.65 |
| lf2 | 10000 | 346.02 | 164.25 | 181.78 |
| lf3 | 10000 | 539.06 | 164.25 | 374.81 |
| lf1 | 50000 | 2 559.51 | 164.25 | 2 395.26 |
| lf2 | 50000 | 1 730.12 | 164.25 | 1 565.87 |
| lf3 | 50000 | 2 695.28 | 164.25 | 2 531.04 |

## 7. Resultados positivos e negativos
Positivos (exploratórios): as três hipóteses reduzem o giro em ~9x a ~27x por ano contra o original; retorno líquido positivo em todos os 4 cenários de custo (inclusive `estresse`); queda máxima menor que a do B&H 50/50; 7 de 8 folds positivas; superam 95% dos controles aleatórios de mesmo giro; Sharpe diário maior que o do B&H equivalente (IC95% da diferença de Sharpe acima de 0 em H-LF1 e H-LF2).
Negativos: nenhuma supera o B&H de exposição equivalente em retorno médio diário com significância; o ganho sobre o caixa se concentra em 2020-2021 (2022 é negativo em todas); em 2026 H-LF1 e H-LF2 ficam perto de zero (+3%); DSR não chega a 0,95; H-LF2 reduz drawdown mas por menor exposição (a leitura obrigatória do pré-registro): contra o B&H de mesma exposição a diferença é ~0 (p=0.46); custos de 0,15% por lado consomem boa parte do ganho de H-LF1 (retorno cai de 4630% para 2981% no `estresse`); os agentes não acrescentam valor demonstrável.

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
7. **p-valores:** bootstrap unilateral p = (1 + #{diferença bootstrap ≤ 0})/(B+1); Holm sobre as 6 comparações de média diária; a diferença de Sharpe tem IC mas não entra no Holm.
8. **DSR:** variância do Sharpe entre os N testes assumida 1/(T−1) (premissa nula iid; T diário); reportado com N=145 e 300.
9. **Controle aleatório:** sorteio de intervalos de dias mantidos (≥ 1 dia de caixa entre eles; mesma quantidade e mesmo total de dias); H-LF2 usa o peso médio efetivo em posição; H-LF3 sorteia o ativo de cada intervalo com a mesma proporção de dias BTC/ETH.
10. **Arquivo de dados:** cada CSV tem 1 linha após o corte (2026-12-15), descartada sem conversão; o corte foi aplicado ao `open_time` e confirmado por asserts.
11. **Agentes:** extensão com LEVELS e VISION (há sinal real) e inferência vs caixa com Holm na família da ablação: **não estavam no pré-registro**; os sinais horários foram reduzidos ao fechamento diário; o sistema original é comparado pelo patrimônio marcado a mercado nas datas da janela (sem custo de saída nas pontas).
12. Custos fixos de IA: dois níveis (medido US$ 1,5; teto US$ 5) porque os documentos divergem (US$ 1,5 a 2,8).

**NENHUMA ESTRATÉGIA APROVADA.** Nenhuma das três hipóteses cumpriu os 6 critérios do pré-registro.
