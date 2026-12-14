# VALIDATION 05.2 — Validação Avançada (W3)

**Quant Research Lab — Palácio Quant AI** · Isaac Ariel (Palácio Digital) · 13/12/2026
**Código:** `lab/validation/` (`walk_forward.py`, `monte_carlo.py`,
`run_validation.py`) · **Testes:** `python3 -m unittest test_validation`
— **17 testes, OK** · **Resultados exatos:** `results_validation.json`
**Dados:** reais (`lab/data/datasets/`, `source=real_binance`) e sintéticos
(Fase 05) — sempre em tabelas separadas, nunca misturados.
**Custos:** modelo unificado v2 (`lab/costs`), 0,16% por perna, sem teto
de volume na avaliação (ver §2). Capital 10.000 USDT por experimento.
**Execução:** `python3 run_validation.py` — ~30 min (10.000 cenários de
Monte Carlo × 5 estratégias × 13 datasets), exit 0, 13/12/2026.

> Nenhum resultado aqui é promessa de rentabilidade. A validação diz
> apenas se o resultado observado sobreviveu às tentativas de refutação
> listadas — nunca que uma estratégia "funciona".

## 1. Protocolo (congelado antes de rodar)

- **Divisão temporal:** cada série é dividida em treino (60%) /
  validação (20%) / **teste final (20%, reserva inédita)**. O teste
  final nunca foi usado para escolher parâmetros, estratégias ou regras;
  foi tocado uma única vez, na avaliação final, com o procedimento
  congelado. Os parâmetros das estratégias são os padrões da Fase 05,
  fixados antes dos experimentos (SMA 10/30, reversão 20/0,5, Donchian
  20, momentum 20, volume 1,5×) — nenhuma otimização foi feita no
  teste final.
- **Walk-forward:** 4 janelas sequenciais sobre treino+validação; em
  cada janela, a primeira metade é treino (o grid de tendência —
  (5,15), (10,30), (20,50) — é escolhido SÓ no treino) e a segunda
  metade é teste. O teste final não entra no walk-forward.
- **Monte Carlo:** 10.000 cenários por estratégia, seed fixo 20261213,
  block bootstrap (bloco 10) dos retornos log dos últimos 252 fechos
  do segmento de teste; a referência (buy-and-hold) roda no MESMO
  cenário. Reportam-se percentis 5/50/95 do retorno final e do
  drawdown, fração com prejuízo e fração pior que buy-and-hold e que
  o caixa.
- **Incerteza:** IC 95% da média dos retornos por bootstrap em blocos
  (bloco 10, 2.000 reamostras, versão rápida por médias de bloco —
  ver `monte_carlo.py`, testada contra a versão exata em
  `test_fast_matches_exact`); p-valor bootstrap unilateral para
  H0: média ≤ 0 (fração de médias reamostradas ≤ 0).
- **Múltiplas comparações:** Holm-Bonferroni sobre as 9 estratégias,
  alfa 0,05, por dataset. Sem correção, 9 testes a 5% dariam ~37% de
  chance de ao menos um falso positivo.
- **Sensibilidade:** cada parâmetro variado ×0,5 / ×0,8 / ×1,0 / ×1,2 /
  ×1,5 em torno da base, sobre treino+validação.
- **Estresse:** pior trecho de queda, trecho mais lateral e trecho mais
  volátil (janela = 1/3 da série de teste), com custos padrão e dobrados.
- **Regime:** classificação pré-fixada (SMA 50: alta/baixa/lateral),
  retorno por regime no segmento de teste.
- **Referências:** `buy_and_hold` e `wait_only` (caixa) em todas as
  tabelas, nas mesmas condições.

## 2. Decisões de método (registradas)

1. **Teto de volume:** a avaliação usa `CostModel(max_volume_fraction=None)`.
   O teto de 1% é um teste de liquidez, não de estratégia — e nos
   volumes sintéticos da Fase 05 (ordem de 1.000 unidades arbitrárias)
   ele impede o fecho de posições (na rodada `--quick`, `buy_and_hold`
   ficou com 0 trades fechados no período sintético C por não conseguir
   liquidar), distorcendo a comparação com a Fase 05. Nos dados reais
   o teto não ata (volumes reais >> posição de 10.000 USDT). O efeito
   do teto é medido à parte em `lab/costs` (execuções parciais,
   reconciliação — `COST_MODEL.md` §5, exemplo 4).
2. **Monte Carlo sem volumes:** os cenários reamostrados não têm volumes;
   a estratégia de volume não entra no Monte Carlo (ficaria em caixa
   por desenho). As 5 estratégias do Monte Carlo são tendência,
   reversão, combinada, buy-and-hold e momentum.
3. **Teste sintético curto:** os períodos sintéticos têm n=252; o teste
   final tem 51 períodos. O Monte Carlo sintético usa esses 51 fechos
   (não 252) e a classificação por regime fica degenerada (49 dos 51
   períodos "indefinidos", janela 50) — é um teste de robustez do
   motor, não de estratégia real.
4. **p-valor bootstrap, não teste-t:** os retornos por período são
   autocorrelacionados e não-normais; o p-valor é a fração de médias
   bootstrap (blocos) ≤ 0. Não é p-valor de teste-t nem probabilidade
   de a estratégia funcionar.

## 3. Resultados — dados reais (Binance Spot, `real_binance`)

O teste final de 1h cobre os últimos 1.000 candles (~41 dias, nov–dez/2026)
e o de 1d cobre os últimos 400 dias — ambos caem num mercado em queda
forte (buy-and-hold OOS entre −35% e −67% nos 10 datasets). Os resultados
OOS são condicionais a esse regime; não são uma avaliação "em todos os
regimes" (ver §7).

### 3.1 OOS no teste final (reserva inédita) — retorno líquido

| Estratégia | BTC 1h | BTC 1d | ETH 1h | ETH 1d | SOL 1h | SOL 1d | BNB 1h | BNB 1d | XRP 1h | XRP 1d |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| buy_and_hold | −39,08% | −54,67% | −35,12% | −59,43% | −39,43% | −65,40% | −36,88% | −55,01% | −37,45% | −67,24% |
| tendência (SMA 10/30) | −17,22% | −19,98% | −16,38% | −28,18% | −21,32% | −8,40% | −18,64% | −24,32% | −22,26% | −38,45% |
| reversão à média | −40,55% | −54,73% | −35,34% | −53,79% | −36,83% | −57,74% | −37,09% | −47,63% | −39,85% | −62,52% |
| rompimento (Donchian 20) | −11,23% | **+9,97%** | −11,42% | **+21,09%** | −19,53% | −9,86% | −12,41% | −1,63% | −9,84% | −30,83% |
| momentum (20) | −23,36% | −5,76% | −23,33% | −16,37% | −22,20% | −2,93% | −30,77% | −1,70% | −19,21% | −26,30% |
| volatilidade | −47,73% | −25,03% | −40,51% | −8,95% | −52,28% | −28,47% | −38,96% | −26,56% | −46,69% | −49,87% |
| volume | −40,68% | −10,68% | **+2,14%** | −54,57% | −23,44% | −62,97% | −20,92% | −35,84% | −40,57% | **+8,28%** |
| combinada (2 de 3) | −16,33% | **+2,03%** | −9,33% | −17,86% | −12,89% | −8,47% | −23,23% | −3,61% | −12,34% | −34,98% |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% |

Só 5 das 90 células estratégia×dataset são positivas (em negrito). O
caixa (0,00%) supera **todas** as estratégias ativas em 9 dos 10
datasets; a exceção parcial é ETH 1d, onde rompimento (+21,09%) supera
o caixa — sem significância (ver §3.1.1). Nenhuma estratégia supera
caixa **e** buy-and-hold em todos os datasets.

#### 3.1.1 Os 5 casos positivos — nenhum é significativo

| Caso | Ret. OOS | IC 95% (blocos) | p-valor | Holm (alfa 0,05) |
|---|---:|---|---|---|
| Rompimento, BTC 1d | +9,97% | [−0,0011; +0,0019] | 0,357 | não rejeita |
| Combinada, BTC 1d | +2,03% | [−0,0011; +0,0015] | 0,449 | não rejeita |
| Rompimento, ETH 1d | +21,09% | [−0,0013; +0,0029] | 0,276 | não rejeita |
| Volume, ETH 1h | +2,14% | [−0,0003; +0,0003] | 0,429 | não rejeita |
| Volume, XRP 1d | +8,28% | [−0,0019; +0,0031] | 0,413 | não rejeita |

Todos os ICs incluem zero; todos os p-valores são > 0,25. **Holm-Bonferroni:
0 rejeições de H0 em 10 datasets × 9 estratégias (0/90).** Em
contrapartida, há casos de desvantagem significativa (IC inteiramente
negativo): tendência XRP 1d [−0,0019; −0,0005] (p=1,000), reversão
BNB 1h [−0,0008; −0,0001] (p=0,998), volatilidade BTC 1h
[−0,0010; −0,0003] (p=1,000) — estratégias significativamente **piores**
que zero, não melhores.

Custos OOS (exemplos, teste final): tendência BTC 1h pagou 1.243,54 USDT
em 43 trades; momentum XRP 1h, 1.270,12 USDT em 45 trades; volatilidade
ETH 1h, 1.151,75 USDT em 47 trades. O giro é o imposto: as estratégias
de maior giro são as que mais pagam — e nenhuma delas lucra no OOS.

### 3.2 Walk-forward (treino+validação, 4 janelas)

Média do retorno nas janelas de teste, janelas positivas e degradação
média treino→teste (positiva = o treino foi melhor que o teste).

| Dataset | Tendência: média / pos. / degr. | Combinada: média / pos. / degr. | Buy-and-hold: média / pos. / degr. |
|---|---|---|---|
| BNB 1d | +4,53% / 3/4 / +29,86% | +1,00% / 1/4 / +44,10% | −4,51% / 1/4 / +68,01% |
| BNB 1h | −2,24% / 1/4 / +0,94% | −3,15% / 1/4 / +2,07% | +1,25% / 2/4 / +0,22% |
| BTC 1d | −11,96% / 0/4 / +38,59% | −20,01% / 0/4 / +61,79% | −3,79% / 2/4 / +57,69% |
| BTC 1h | −6,07% / 1/4 / +5,74% | −9,59% / 0/4 / +8,89% | −2,29% / 1/4 / +5,39% |
| ETH 1d | −0,05% / 2/4 / +31,82% | −9,94% / 1/4 / +38,59% | +8,25% / 2/4 / +27,20% |
| ETH 1h | −8,76% / 0/4 / +8,54% | −3,97% / 2/4 / +5,04% | −1,51% / 2/4 / +6,15% |
| SOL 1d | **+9,70% / 4/4 / +230,75%** | −7,59% / 1/4 / +248,51% | −22,38% / 2/4 / +299,88% |
| SOL 1h | −1,25% / 2/4 / −0,15% | −0,68% / 2/4 / −0,68% | +1,13% / 2/4 / +2,33% |
| XRP 1d | +5,73% / 2/4 / +88,61% | −4,58% / 2/4 / +82,33% | −2,48% / 2/4 / +85,61% |
| XRP 1h | −5,51% / 1/4 / +9,35% | −3,62% / 2/4 / +1,88% | −6,10% / 1/4 / +10,92% |

Leitura: nenhuma estratégia é positiva na maioria das janelas em todos
os datasets. O único 4/4 é tendência em SOL 1d (+9,70% média) — mas com
**degradação de +230,75%**: o treino rendia ~240% em média (bull market
in-sample) e o teste ~10%. É o sinal clássico de sobreajuste/colapso
treino→teste, não de robustez — e o OOS do teste final para a mesma
estratégia/dataset é −8,40% (p=0,582). A degradação é sistematicamente
positiva e grande em 1d (bull market no treino) e pequena em 1h.

### 3.3 Monte Carlo (10.000 cenários, seed 20261213)

Retorno final: percentis 5/50/95; fração de cenários com prejuízo.
Últimos 252 fechos do segmento de teste, block bootstrap (bloco 10).

**Intervalo 1h** (teste final, 252 fechos):

| Dataset / estratégia | p5 | p50 | p95 | Fração com prejuízo |
|---|---|---:|---:|---:|
| BTC 1h — tendência | −16,74% | −6,28% | +6,33% | 81,60% |
| BTC 1h — reversão | −31,41% | −8,07% | +12,53% | 72,06% |
| BTC 1h — combinada | −20,66% | −8,10% | +8,31% | 82,11% |
| BTC 1h — buy-and-hold | −38,24% | −14,18% | +13,81% | 80,38% |
| BTC 1h — momentum | −23,03% | −9,88% | +7,70% | 84,44% |
| ETH 1h — tendência | −17,06% | −5,59% | +9,55% | 76,18% |
| ETH 1h — combinada | −20,22% | −6,18% | +13,42% | 72,42% |
| ETH 1h — buy-and-hold | −30,89% | −6,35% | +22,49% | 64,77% |
| SOL 1h — tendência | −13,90% | −4,49% | +8,09% | 76,28% |
| SOL 1h — combinada | −18,58% | −6,71% | +10,00% | 78,17% |
| SOL 1h — buy-and-hold | −38,49% | −14,42% | +14,11% | 80,71% |
| BNB 1h — tendência | −15,10% | −5,81% | +4,19% | 85,33% |
| BNB 1h — combinada | −19,47% | −7,79% | +5,59% | 85,02% |
| BNB 1h — buy-and-hold | −38,31% | −14,91% | +8,87% | 85,03% |
| XRP 1h — tendência | −15,84% | −6,73% | +3,89% | 87,30% |
| XRP 1h — combinada | −17,44% | −7,29% | +5,75% | 83,77% |
| XRP 1h — buy-and-hold | −32,12% | −12,86% | +8,92% | 83,96% |

**Intervalo 1d** (teste final, 252 fechos):

| Dataset / estratégia | p5 | p50 | p95 | Fração com prejuízo |
|---|---|---:|---:|---:|
| BTC 1d — tendência | −24,89% | −5,58% | +30,55% | 66,38% |
| BTC 1d — combinada | −36,94% | −10,16% | +33,69% | 71,02% |
| BTC 1d — buy-and-hold | −69,33% | −34,51% | +36,60% | 83,44% |
| ETH 1d — tendência | −25,32% | −6,13% | +37,73% | 65,12% |
| ETH 1d — combinada | −36,63% | −10,95% | +43,87% | 69,51% |
| ETH 1d — buy-and-hold | −71,34% | −36,35% | +48,19% | 81,93% |
| SOL 1d — tendência | −29,11% | −4,70% | +52,18% | 59,15% |
| SOL 1d — combinada | −39,19% | −8,02% | +67,11% | 61,74% |
| SOL 1d — buy-and-hold | −71,55% | −29,81% | +79,92% | 74,05% |
| BNB 1d — tendência | −38,28% | −13,98% | +14,81% | 81,47% |
| BNB 1d — combinada | −44,15% | −17,13% | +22,68% | 79,18% |
| BNB 1d — buy-and-hold | −61,87% | −25,43% | +37,00% | 78,30% |
| XRP 1d — tendência | −30,86% | −11,55% | +30,20% | 78,82% |
| XRP 1d — combinada | −40,75% | −15,93% | +38,23% | 77,06% |
| XRP 1d — buy-and-hold | −76,19% | −44,47% | +47,64% | 84,69% |

Leitura: em **todos** os datasets reais, a mediana (p50) de **todas** as
estratégias é negativa e a fração de cenários com prejuízo é de 59% a
88%. Nenhuma estratégia tem p50 positivo em nenhum dataset real. O
p95 positivo existe (a cauda de alta), mas a mediana negativa mostra
que o cenário típico reamostrado é de perda — o oposto de vantagem.
Drawdown p95 (detalhe no JSON): 16%–79% conforme dataset/estratégia.

### 3.4 Sensibilidade (±20–50% nos parâmetros, treino+validação)

Variação do retorno ao multiplicar cada parâmetro por 0,5 / 0,8 / 1,0 /
1,2 / 1,5. "Amplitude" = melhor − pior; "inversões" = nº de variações
que trocam o sinal do retorno base.

| Dataset | Tendência fast: base / pior / melhor / inversões | Tendência slow: base / pior / melhor / inversões | Reversão window: base / pior / melhor / inversões |
|---|---|---|---|
| BNB 1d | +41,49% / +37,29% / +147,40% / 0 | +41,49% / +11,92% / +64,40% / 0 | +10,61% / −33,84% / +10,61% / 4 |
| BNB 1h | −44,36% / −53,44% / −31,34% / 0 | −44,36% / −55,22% / −44,36% / 0 | −45,90% / −49,80% / −32,91% / 0 |
| BTC 1d | +7,96% / +7,96% / +18,65% / 0 | +7,96% / +1,33% / +37,27% / 0 | +19,97% / −7,57% / +49,46% / 2 |
| BTC 1h | −48,82% / −62,55% / −38,04% / 0 | −48,82% / −55,28% / −43,41% / 0 | −35,69% / −52,01% / −35,69% / 0 |
| ETH 1d | +120,57% / +63,88% / +172,03% / 0 | +120,57% / +5,28% / +120,57% / 0 | −6,23% / −17,88% / +2,27% / 1 |
| ETH 1h | −40,00% / −61,43% / −26,23% / 0 | −40,00% / −56,89% / −40,00% / 0 | −32,77% / −55,09% / −32,77% / 0 |
| SOL 1d | +4.513,32% / +576,48% / +4.513,32% / 0 | +4.513,32% / +905,77% / +4.513,32% / 0 | −44,81% / −78,84% / −44,81% / 0 |
| SOL 1h | −44,22% / −64,50% / −26,31% / 0 | −44,22% / −47,74% / −42,82% / 0 | −33,62% / −48,71% / −31,60% / 0 |
| XRP 1d | +430,06% / +104,78% / +430,06% / 0 | +430,06% / +330,99% / +481,19% / 0 | +15,92% / −25,29% / +16,51% / 2 |
| XRP 1h | −36,64% / −49,83% / −13,69% / 0 | −36,64% / −46,29% / −36,64% / 0 | −54,14% / −54,79% / −43,56% / 0 |

Leitura: a sensibilidade é **extrema** em 1d e moderada em 1h — mas sempre
no sentido de instabilidade, não de robustez. Exemplos: tendência BNB 1d
varia de +37% a +147% só mudando a janela rápida (amplitude 110 p.p.);
tendência ETH 1d (slow) varia de +5% a +121%; tendência SOL 1d varia de
+576% a +4.513% (amplitude ~3.937 p.p. — o valor base é artefato do bull
market in-sample com reinvestimento total, não um resultado utilizável).
A reversão à média inverte o sinal em 4 de 5 variações em BNB 1d e em 2
de 5 em BTC 1d e XRP 1d: o resultado depende do valor exato do parâmetro.
Uma estratégia cujo resultado muda 100+ p.p. com ±20% no parâmetro está
sobreajustada ao valor exato — critério de falha de `SCIENTIFIC_VALIDATION.md` §5.

### 3.5 Estresse e regime (segmento de teste)

**Estresse:** retorno no pior trecho de queda / trecho lateral / trecho
mais volátil (janela = 1/3 do teste), com custos padrão e dobrados.
Números de tendência (SMA 10/30); o padrão repete-se nas demais
estratégias (detalhe no JSON).

| Dataset | Queda: base / dobrado | Lateral: base / dobrado | Volátil: base / dobrado |
|---|---|---|---|
| BNB 1d | −8,35% / −9,52% | −13,98% / −16,16% | −15,87% / −18,52% |
| BNB 1h | −10,46% / −14,39% | −10,84% / −16,11% | 0,00% / −3,46% |
| BTC 1d | −13,12% / −14,23% | +0,63% / −0,97% | −9,01% / −10,17% |
| BTC 1h | −9,60% / −13,57% | −10,54% / −15,01% | −1,51% / −5,84% |
| ETH 1d | −3,04% / −4,89% | −4,64% / −7,65% | −20,58% / −21,59% |
| ETH 1h | −11,55% / −14,62% | −6,86% / −11,23% | −3,82% / −6,56% |
| SOL 1d | −15,07% / −17,22% | +17,11% / +14,51% | −4,49% / −5,41% |
| SOL 1h | −8,32% / −10,93% | −2,00% / −6,31% | −4,13% / −8,05% |
| XRP 1d | −18,08% / −18,86% | −9,43% / −10,29% | −14,50% / −15,32% |
| XRP 1h | −7,08% / −10,02% | −10,37% / −15,13% | −1,87% / −5,57% |

Dobrar os custos tira 1–5 p.p. em quase todos os cenários (a exceção
BNB 1h volátil: 0,00% → −3,46%, porque a estratégia fica fora do
mercado no cenário base e o custo dobrado aparece ao entrar). Nenhum
cenário de estresse inverte o quadro: os retornos continuam negativos
em 27 dos 30 cenários de tendência; os 3 positivos (BTC 1d lateral
+0,63%, SOL 1d lateral +17,11%, BNB 1h volátil 0,00%) são pontuais e
não se repetem com custos dobrados (o primeiro vira −0,97%).

**Regime** (retorno da tendência por regime no teste final; o padrão
repete-se nas demais estratégias): as perdas concentram-se em
**baixa** — ex.: BTC 1h: alta −3,73% (241 períodos), baixa −10,59%
(554 períodos), lateral −3,43%; ETH 1h: baixa −13,77% (539 períodos);
XRP 1h: baixa −12,31% (524 períodos); SOL 1h: baixa −14,63% (528
períodos). A reversão à média é pior: baixa entre −36,96% (ETH 1h) e
−69,64% (SOL 1d). Em **alta**, buy-and-hold supera a tendência em
todos os datasets 1h (ex.: BTC 1h: +17,77% vs. −3,73%) — a tendência
não captura a alta melhor que "comprar e segurar". Detalhe por regime
e por estratégia no JSON.

## 4. Resultados — dados sintéticos (Fase 05)

### 4.1 OOS no teste final (reserva inédita, 51 períodos)

| Estratégia | A-alta | B-regimes | C-queda |
|---|---:|---:|---:|
| buy_and_hold | +2,90% | +5,64% | −18,66% |
| tendência (SMA 10/30) | −5,37% | −11,94% | 0,00% |
| reversão à média | −2,23% | **+9,54%** | −10,74% |
| rompimento (Donchian 20) | −10,81% | −8,28% | 0,00% |
| momentum (20) | −5,43% | −4,27% | 0,00% |
| volatilidade | −3,91% | −2,71% | **+2,29%** |
| volume | 0,00% | 0,00% | **+1,62%** |
| combinada (2 de 3) | −6,15% | −7,50% | 0,00% |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% |

Só 3 células positivas em 27; os dois menores p-valores são reversão
em B (p=0,084, IC [0,0000; 0,0044]) e volatilidade em C (p=0,084, IC
[0,0000; 0,0009]) — ambos com o limite inferior do IC em zero e
**sem rejeitar H0 após Holm (0/27)**. O caixa empata ou supera todas
as ativas em A e C.

### 4.2 Walk-forward, Monte Carlo, sensibilidade, estresse

- **Walk-forward:** nenhuma estratégia é positiva na maioria das
  janelas nos três períodos. Buy-and-hold é 4/4 em B (+4,74% média)
  por artefato do drift do gerador; tendência é 0/4 em B e C.
- **Monte Carlo (10.000 cenários, 51 fechos):** p50 negativo para
  tendência em A (−1,67%) e C (0,00% com 15,30% de cenários com
  prejuízo); reversão tem p50 positivo em A (+2,31%) e B (+2,07%),
  mas fração com prejuízo de 26,81% e 19,77% e pior que buy-and-hold
  em 57,37% e 72,55% dos cenários. Buy-and-hold em C: p50 −18,67%,
  99,36% de cenários com prejuízo — o período sintético de queda
  pune quem segura; as ativas "vencem" C ficando fora do mercado
  (0,00%), isto é, empatando com o caixa.
- **Sensibilidade:** tendência em A varia de +11,35% a +55,21% com
  ±50% nas janelas; reversão em B inverte o sinal ao variar a janela
  (pior −10,55%, melhor +13,20%).
- **Estresse/regime sintético:** degenerado pelo tamanho do teste
  (51 períodos, 49 "indefinidos" na classificação por regime; 0 trades
  de tendência nos cenários de estresse). Registrado como limitação,
  não como resultado.

## 5. Declaração — houve vantagem estatística após custos?

**Não. Nenhuma estratégia mostrou vantagem estatística após custos,
nem nos dados reais nem nos sintéticos.**

Aplicando a regra do vencedor (`QUANT_ARENA.md` §8):

1. **Superar caixa e buy-and-hold fora da amostra em todos os
   datasets:** nenhuma. Nos 10 datasets reais, o caixa (0,00%) supera
   todas as ativas em 9; em ETH 1d, rompimento (+21,09%) supera o caixa
   mas não é significativo (p=0,276, IC inclui zero). Buy-and-hold é
   negativo nos 10 testes reais.
2. **IC 95% que não inclua zero (a favor):** nenhum, em nenhum dos 13
   datasets. Os únicos ICs que excluem zero são **contra** a estratégia
   (desvantagem significativa).
3. **Drawdown fora da amostra compatível com o limite pré-fixado:**
   não avaliável como "passou" — os drawdowns OOS chegam a 70,88%
   (buy-and-hold XRP 1d) e 52,80% (reversão BNB 1d); nenhuma estratégia
   ativa fica abaixo de 13% em todos os datasets.
4. **Consistência entre janelas:** nenhuma estratégia é positiva na
   maioria das janelas em todos os datasets (real ou sintético).
5. **Robustez a Monte Carlo, estresse e choque de custos:** a mediana
   de Monte Carlo é negativa para todas as estratégias em todos os
   datasets reais; o estresse é negativo em 27/30 cenários de
   tendência; dobrar os custos piora 1–5 p.p. em quase tudo.
6. **Checklist de validação:** completo (§6).

**Holm-Bonferroni: 0 rejeições de H0 em 117 testes** (9 estratégias ×
13 datasets). **Portanto, a arena continua sem vencedor nesta rodada
— agora também com dados reais da Binance.** O resultado mais robusto
é negativo: as estratégias ativas testadas não demonstraram vantagem
sobre o caixa depois de custos, nem em dados sintéticos nem em 5,5
anos de dados reais. Os retornos positivos de série completa em 1d
(§3.2 de `DATA_ACQUISITION.md`) são in-sample e dominados pelo bull
market 2021–2025; no teste final fora da amostra, as mesmas
estratégias perdem.

## 6. Checklist de validação (SCIENTIFIC_VALIDATION.md §9)

- [x] Protocolo congelado (§1)
- [x] Sem vazamento (divisão temporal; parâmetros só no treino)
- [x] Referências incluídas (buy_and_hold e wait_only em todas as tabelas)
- [x] Custos contabilizados (modelo unificado v2; choque de custos no estresse)
- [x] Out-of-sample (teste final separado; degradação quantificada no walk-forward)
- [x] Walk-forward (por janela, §3.2/§4.2)
- [x] Monte Carlo (10.000 cenários, percentis 5/50/95, fração com prejuízo)
- [x] Estresse (regimes adversos + choque de parâmetros + custos dobrados)
- [x] Incerteza quantificada (IC 95% em blocos; nº de trades ao lado de cada métrica)
- [x] Múltiplas comparações tratadas (Holm-Bonferroni, 9 estratégias)
- [x] Reserva inédita (teste final 20%, tocado uma única vez)
- [x] Regra do vencedor (QUANT_ARENA.md §8) aplicada no §5
- [x] Reprodutibilidade (`run_validation.py`, seeds fixos, `results_validation.json`)

## 7. Limites e não-verificados

- Os períodos sintéticos têm n=252 (teste final de 51 períodos) — o
  Monte Carlo sintético e a análise por regime sintética são fracos
  por construção (§2, item 3).
- O teste final real de 1h cobre ~41 dias (2026-11–12) e o de 1d cobre
  400 dias — ambos caem num mercado em queda forte (ver
  `DATA_ACQUISITION.md` §2). Os resultados OOS são condicionais a esse
  regime; não são uma avaliação "em todos os regimes".
- O p-valor bootstrap depende do bloco (10) e da janela; outro bloco
  muda o número, não o método.
- A sensibilidade foi medida sobre treino+validação (in-sample para
  os parâmetros); a fragilidade que ela mostra é, por isso,
  conservadora — no teste final a instabilidade tende a ser maior.
- Nada aqui afirma rentabilidade futura de qualquer estratégia.
