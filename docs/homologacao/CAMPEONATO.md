# Campeonato experimental (somente simulação)

> Estado: resultados acrescentados abaixo. A seção "Pré-declaração" foi commitada ANTES de qualquer resultado (commit `326f819`); os desvios posteriores estão listados em "Desvios e correções". Rótulo: **EXPLORATÓRIO** (janela já examinada).

## Pré-declaração
- **Dados:** velas 1 h BTCUSDT e ETHUSDT locais (fora do git). Decisões de 2025-03-01 00:00 a 2026-12-15 23:00 UTC; aquecimento anterior. Corte duro < 2026-12-16; o período reservado nunca é lido.
- **Divisão temporal:** treino 2025-03-01 a 2025-12-31 (só sanidade, nada é ajustado); teste 2026-01-01 a 2026-12-15 (métrica principal).
- **Motor único:** patrimônio inicial US$ 10.000; posição = 5% do patrimônio por entrada (nocional médio da produção); máx. 10% por ativo, 30% total, 3 posições; custo 0,15% por lado (`palacio.custos`); decisão no fechamento da vela i, ordem na abertura de i+1; stop 3% e alvo 6% sobre o preço de entrada, checados no fechamento (limites de `config/risk_limits.yaml`), com cooldown de 4 h após qualquer saída; igual para todos os competidores ativos (menos comprar e manter e caixa).
- **Competidores:** originais (TREND, LEVELS, VISION, EINSTEIN, NEURAL: funções reais de `orchestrator.analysts`/`quant`, sem IA); núcleo determinístico (regra de produção: TREND em alta sem objeção de TREND/VOLUME; saída TREND em baixa); conselho Mega Brain (`coletivo.conselho.deliberar`, vozes determinísticas dos agentes, SIMULADO); aprimorados rotulados experimentais (TREND, núcleo e conselho + critérios de `nao_operar`); referências: caixa, comprar e manter, SMA 20/50, Donchian 20/10, controle aleatório (20 sementes fixas).
- **Contribuição individual:** valor de coalizão = retorno líquido no teste do conselho com apenas os agentes da coalizão; Shapley exato (determinístico) e remoção de um por vez.
- **Intervalos:** bootstrap em blocos (7 dias) sobre retornos diários, 2.000 reamostragens, semente fixa.
- **Critério de vencedor (pré-declarado):** o IC95% da diferença de retorno no teste contra o caixa **e** contra o melhor controle (maior retorno no teste entre referências e média dos controles aleatórios) deve excluir 0, com sinal positivo. Caso contrário: **sem vencedor**.

## Resultados
Reprodução: `PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/campeonato/campeonato.py` → `docs/homologacao/dados/campeonato.json`. Código: `research/homologacao/campeonato/{sinais,competidores,motor,campeonato}.py`; testes: `tests/test_campeonato.py`. Retornos em % do patrimônio (US$ 10.000; posição de 5%, por isso as magnitudes são pequenas). Teste = 2026-01-01 a 2026-12-15.

| Competidor | Tipo | Teste: retorno % | Teste: queda máx. % | Teste: operações | Treino: retorno % | IC95% dif. vs caixa (p.p.) | IC95% dif. vs melhor controle (p.p.) |
|---|---|---|---|---|---|---|---|
| orig_TREND | original | -4.12 | -5.57 | 351 | -6.36 | [-10.07; 2.09] | [-5.71; 2.47] |
| nucleo_deterministico | nucleo | -3.88 | -4.97 | 238 | -4.01 | [-8.86; 1.39] | [-4.65; 2.17] |
| orig_LEVELS | original | -1.88 | -3.12 | 188 | -0.72 | [-6.36; 3.20] | [-1.94; 3.51] |
| orig_VISION | original | -11.66 | -11.98 | 752 | -8.67 | [-17.27; -7.01] | [-14.24; -5.36] |
| orig_EINSTEIN | original | 0.47 | -0.55 | 5 | -0.42 | [-0.71; 2.32] | [-1.16; 7.15] |
| orig_NEURAL | original | -5.29 | -5.58 | 131 | -3.99 | [-9.53; -1.63] | [-8.66; 2.60] |
| conselho_mega_brain | conselho | -6.91 | -7.21 | 475 | -5.94 | [-11.16; -2.85] | [-7.65; -1.79] |
| ENH_TREND | aprimorado_experimental | -3.78 | -4.18 | 112 | -3.42 | [-6.47; -1.14] | [-5.62; 3.11] |
| ENH_NUCLEO | aprimorado_experimental | -3.33 | -3.63 | 86 | -2.71 | [-5.21; -1.45] | [-4.80; 2.94] |
| ENH_CONSELHO | aprimorado_experimental | -3.42 | -3.55 | 120 | -2.68 | [-5.15; -1.66] | [-4.80; 2.76] |
| caixa | referencia | 0.0 | 0.0 | 0 | 0.0 | – | – |
| comprar_manter | referencia | -6.05 | -7.82 | 0 | 1.9 | – | – |
| sma_20_50 | referencia | -4.82 | -5.77 | 231 | -4.48 | – | – |
| donchian_20_10 | referencia | -2.51 | -3.55 | 220 | -2.65 | – | – |

Controle aleatório (20 sementes, entrada 2%/h, saída 1/24 por hora, mesmo motor): teste média -4.51% (p5 -7.2; p95 -2.19). Melhor controle no teste: **donchian_20_10**. Controles aleatórios superados (de 20): {'orig_TREND': 13, 'nucleo_deterministico': 13, 'conselho_mega_brain': 2, 'ENH_TREND': 13, 'ENH_NUCLEO': 14, 'ENH_CONSELHO': 14}.

### Veredito
**Sem vencedor.** Nenhum competidor tem IC95% da diferença contra o caixa **e** contra o melhor controle acima de 0. Contra o caixa, vários têm o IC inteiro **abaixo** de 0 (VISION, NEURAL, conselho, as três variantes aprimoradas): perderam dinheiro de forma estatisticamente distinguível de zero. Só EINSTEIN fica positivo (+0,47%), com **5 operações**: sem significado. Sem correção de multiplicidade para 10 competidores; seria ainda mais exigente.

### Aprimorados (critérios de `nao_operar`, rotulados experimentais)
Reduzem operações (TREND 351 → 112; núcleo 238 → 86; conselho 475 → 120) e perdem menos em valor absoluto que o conselho (−3,42% contra −6,91%), mas **não** superam a regra original de forma demonstrável (TREND −3,78% contra −4,12%; núcleo −3,33% contra −3,88%) e ficam abaixo do caixa. A taxa de acerto por operação até piora (≈ 23 a 26%): os filtros removem entradas, não perdas. Conclusão: "não operar" só se aproxima do caixa; não produz lucro.

### Contribuição individual ao conselho (valor da coalizão = retorno no teste do conselho só com aquelas vozes; Shapley exato com 6 vozes, determinístico)
| Voz | Shapley (p.p.) | Remoção de uma (p.p.) |
|---|---|---|
| TREND | -2.566 | -3.380 |
| VOLUME | -0.519 | -1.530 |
| LEVELS | -0.286 | +0.630 |
| VISION | -2.436 | -4.260 |
| EINSTEIN | +0.258 | +0.090 |
| NEURAL | -1.360 | -1.360 |

Conselho completo: -6.91%; soma de Shapley -6.909 (eficiência conferida). Sinal negativo = a voz piora o resultado do conselho nesta janela. Os dois métodos discordam em LEVELS e o resultado vem de uma única janela sem intervalo de confiança: **a ordenação das vozes não é estável (NÃO VERIFICADO)**. Dado robusto: com as vozes deterministas atuais o conselho perde mais que seus componentes principais, e todas as vozes são derivadas das mesmas velas (a independência declarada por "família de cálculo" é fraca).

### Desvios e correções (honestidade)
1. Na primeira execução as variantes aprimoradas ficaram com **0 operações no teste**: o critério F7 (3 perdas seguidas) se auto-trava quando o próprio filtro impede novas operações. Correção aplicada no motor: F7 só considera perdas encerradas nas últimas 72 h (`JANELA_SEQUENCIA_H`). A investigação dos prejuízos mantém F7 exatamente como pré-declarado (usa o histórico de operações realizadas). Resultados reportados são os da versão corrigida; a escolha de 72 h foi fixada por razão lógica, não por desempenho.
2. NEURAL é reavaliada uma vez por dia (custo computacional). CHRONOS e MULTIVERSE não competem (sem sinal direcional próprio). Voz VOLUME só objeta (WAIT) ou se abstém, como o agente real.
3. Stop/alvo são checados no fechamento e a saída ocorre na abertura seguinte (produção: ciclo horário); o preço real de execução intravela NÃO foi simulado.
4. Conselho: `deliberar` real, chamado por combinação de votos (memorizada); conferido contra a regra vetorial nas 729 combinações (teste). Saída do conselho quando ele "apoia WAIT"; stop/alvo valem para todos os ativos (menos caixa e comprar e manter).
