# Investigação individual dos maiores prejuízos (somente simulação)

> Estado: resultados acrescentados abaixo. A seção "Pré-declaração" foi commitada ANTES de qualquer resultado (commit `326f819`) e não foi alterada.
> Rótulo: **EXPLORATÓRIA**. Os dados (2025-03 a 2026-12-15) já foram examinados em fases anteriores; nada aqui confirma hipótese. As hipóteses H-A/H-B/H-C de `HIPOTESES_PRE_REGISTRADAS.md` continuam exigindo dados novos.

## Pré-declaração
- **Universo:** as 429 operações de `research/fase24/auditoria_24k/OPERACOES_24K.json` (já versionado). Candles 1 h BTC/ETH locais, fora do git; corte duro: nenhuma vela com data >= 2026-12-16; nenhuma semente de holdout.
- **Seleção das piores:** N = 20, as de menor `resultado_liquido` em US$ (critério fixado antes de olhar os dados; empates por ordem de entrada).
- **Ponto no tempo (point-in-time):** na entrada T (hora cheia) só existem velas com `open_time < T` (a última é a de T−1 h; o `preco_ref_entrada` do arquivo coincide com o fechamento dela). Teste automatizado trunca as velas e exige indicadores idênticos.
- **Divisão temporal (declarada antes):** treino = entradas até 2025-12-31; teste = entradas a partir de 2026-01-01. Os limiares dos filtros são FIXOS (não ajustados no treino); o treino serve para verificar estabilidade, e a aprovação exige os dois períodos.
- **Filtros (máximo 8, nenhum outro será testado):**
  - F1 lateral: ADX(14) 1 h < 20.
  - F2 sem vantagem: ATR(14)% × sqrt(24) < 3 × custo ida e volta (0,30%).
  - F3 incerteza: ATR(14)% no percentil >= 0,80 contra as 720 h anteriores.
  - F4 sem confirmação: fechamento <= SMA(50) 1 h.
  - F5 liquidez baixa: volume das últimas 24 h < 0,8 × média 24 h das 720 h anteriores.
  - F6 horário: hora UTC de entrada em [0, 6).
  - F7 sequência improdutiva: as 3 últimas operações encerradas antes da entrada (qualquer ativo) foram perdas líquidas.
  - F8 exposição desnecessária: o outro ativo já tem posição aberta na entrada.
- **Métricas por filtro:** operações evitadas, perdas evitadas (US$), ganhos eliminados (US$ e nº), efeito líquido em US$ vs. não filtrar e vs. caixa (0), taxa de captura entre as 20 piores vs. taxa-base nas 429.
- **Controle:** bloquear, ao acaso (2.000 sorteios, semente 20261221), o mesmo número de operações no mesmo período. Como o total é negativo, qualquer bloqueio "melhora" em média; só a diferença contra o bloqueio ao acaso conta. p unilateral; correção de Bonferroni para 8 filtros (alfa 0,05/8).
- **Aprovação de um filtro (todas):** efeito líquido > 0 no treino e no teste; p ajustado < 0,05 no teste; ganhos eliminados reportados. Resultado negativo é válido e será publicado.
- **Fora do escopo:** busca de limiares, combinações além das 8, uso de dados >= 2026-12-16.

## Resultados
Reprodução: `PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/prejuizos/investigar.py` → `docs/homologacao/dados/investigacao_prejuizos.json` (só agregados e IDs `op_NNN`; nenhuma vela publicada). Testes: `tests/test_nao_operar.py` (sem vazamento do futuro: truncar as velas ou anexar um "futuro" absurdo não muda nenhum indicador) e verificação em execução de que o preço de referência de **429/429** entradas é o fechamento da vela imediatamente anterior (o que a estratégia podia saber).
Divisão: treino 209 operações (líquido −US$ 416,39), teste 220 (−US$ 327,12). Total −US$ 743,51.

### 1. As 20 piores operações (menor líquido; soma −US$ 408,50 = 54,9% da perda total)
- **Todas as 20 são saídas por stop** (15 ETH, 5 BTC), duração mediana 11 h, perda bruta de −3,2% a −6,3% do nocional (o stop era de 3%: o fechamento horário que cruza o limite já está além dele; 7 dos 46 stops perderam mais de 4% brutos). Os custos explicam só 6,9% dessas 20 perdas: nelas o prejuízo é de **preço**, não de custo.
- Contraponto essencial: os 46 stops somam −US$ 820,33, mas os 34 alvos somam +US$ 1.052,59 (saldo +US$ 232,26). As caudas ruins não são a causa do prejuízo líquido: a assimetria stop/alvo (3% x 6%) com taxa de acerto de 30,5% quase se paga.
- **O prejuízo líquido vem das 349 saídas por "TREND virou baixa": −US$ 975,76 (131% da perda total)**, sendo bruto −482,27 e custos 493,49 (US$ 1,41 por operação). Operações com bruto positivo e líquido negativo: 21.
- O que era possível saber antes (ponto no tempo): ADX(14) de 11,1 a 43,5 (mediana 23,1; 16 das 20 já com ADX acima de 20), 18 de 20 com fechamento acima da SMA50, volume de 24 h abaixo do habitual em 13 de 20, 16 de 20 com ao menos 2 perdas seguidas anteriores (sem taxa-base calculada para esta última). Nenhum sinal isolado distingue essas 20 do restante (tabela abaixo).

### 2. Filtros pré-declarados (8; nenhum outro foi testado)
| Filtro | Taxa-base nas 429 | Piores 20 acionadas | Bloqueadas | Perdas evitadas (US$) | Ganhos eliminados (US$ / nº) | Efeito líquido (US$) | Treino: efeito / p | Teste: efeito / p | Aprovado |
|---|---|---|---|---|---|---|---|---|---|
| F1 lateral (ADX<20) | 52.7% | 4/20 (p=1.00) | 226 | 1105.05 | 812.47 / 67 | +292.58 | +117.62 / 0.87 | +174.96 / 0.46 | não |
| F2 sem vantagem (ATR%·√24 < 0,9%) | 1.9% | 0/20 (p=1.00) | 8 | 18.36 | 5.46 / 3 | +12.90 | -0.67 / 0.74 | +13.57 / 0.49 | não |
| F3 incerteza (vol. ≥ percentil 0,80) | 12.4% | 5/20 (p=0.09) | 53 | 354.89 | 183.66 / 18 | +171.22 | +109.94 / 0.19 | +61.28 / 0.34 | não |
| F4 sem confirmação (fech. ≤ SMA50) | 8.4% | 2/20 (p=0.51) | 36 | 205.27 | 75.90 / 10 | +129.37 | +79.42 / 0.23 | +49.94 / 0.30 | não |
| F5 liquidez (vol. 24 h < 0,8×) | 54.5% | 11/20 (p=0.58) | 234 | 1110.52 | 1032.59 / 81 | +77.93 | +119.94 / 0.91 | -42.01 / 0.99 | não |
| F6 horário (0–5 h UTC) | 22.4% | 3/20 (p=0.86) | 96 | 482.30 | 457.11 / 32 | +25.20 | +96.23 / 0.44 | -71.03 / 0.98 | não |
| F7 sequência (3 perdas seguidas) | 40.8% | 8/20 (p=0.62) | 175 | 914.26 | 624.84 / 58 | +289.42 | +91.38 / 0.76 | +198.05 / 0.22 | não |
| F8 exposição (outro ativo aberto) | 37.5% | 6/20 (p=0.83) | 161 | 912.63 | 556.29 / 46 | +356.34 | +139.13 / 0.56 | +217.21 / 0.12 | não |

Leitura: o "efeito líquido" é positivo para quase todos porque **o total é negativo**: bloquear QUALQUER operação "melhora" em média. Por isso a comparação válida é com o bloqueio ao acaso do mesmo tamanho (colunas p). **Nenhum filtro foi aprovado** (nenhum p ajustado < 0,00625 no teste; F5 e F6 até pioram no teste). Nenhum captura as 20 piores acima da taxa-base (menor p hipergeométrico: F3, 0,086, sem correção). Em todos há ganhos legítimos eliminados (de US$ 5 em F2 a US$ 1.033 em F5).
Conjunto (os 8 critérios juntos, descritivo, não é um 9º teste): bloqueia 410 de 429 operações (as 20 piores: 19 acionadas); perdas evitadas US$ 2.252,77, **ganhos eliminados US$ 1.571,42 (124 ganhadoras)**; sobram 19 operações com −US$ 62,16, ainda pior que o caixa (0). Contra bloqueio ao acaso: p = 0,86 (treino) e 0,37 (teste).

### 3. Resposta
- **Principal causa:** não há vantagem bruta (−US$ 135,58, indistinguível de zero) e cada operação paga ≈ 0,30% de ida e volta; com uma regra de seguimento de tendência de 1 h que vira 349 vezes (whipsaw), o custo (US$ 607,93, 81,8% da perda líquida) é determinístico e o sinal não o paga. As piores operações individuais são stops, mas são compensadas pelos alvos.
- **O que reduziria:** só há duas alavancas aritméticas: (i) menos operações, que reduz o custo, porém reduz a perda apenas na proporção do que se deixa de operar (caixa é o limite: 0); (ii) horizonte maior para diluir o custo (H-B, que exige dados novos). Nenhum filtro simples e pré-declarado separou perdas de ganhos fora da amostra. Não há evidência para ligar `nao_operar` ao pipeline.
- Limitações: janela já examinada (exploratória); 429 operações dão pouco poder (mesmo um efeito real de dezenas de dólares não seria detectado); slippage de 0,05% é premissa do simulador (NÃO VERIFICADO em mercado real); o stop do arquivo só é checado no ciclo horário.
