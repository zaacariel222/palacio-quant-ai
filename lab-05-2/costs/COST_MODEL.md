# COST MODEL — Modelo Unificado de Custos (Fase 05.2, W3)

**Quant Research Lab — Palácio Quant AI** · Isaac Ariel (Palácio Digital) · 13/12/2026
**Código:** `lab/costs/` · **Testes:** `python3 -m unittest test_costs` — **14 testes, OK**
(python 3.12, 13/12/2026; ver §6). Python puro, stdlib apenas. Sem rede,
sem credenciais, sem dinheiro real. Nenhum resultado aqui é promessa de
rentabilidade.

## 1. Por que unificar

A auditoria estática da Fase 05 (`LOSS_INVESTIGATION.md` H5/H7/H18/H19/H26)
encontrou **três modelos de custo diferentes** no sistema auditado, que
garantem divergência entre simulação e backtest mesmo sem erro:

| Motor | Taxa | Slippage | Spread | Teto de volume | Stop/take |
|---|---|---|---|---|---|
| Simulação (`broker.py`) | 0,1% | 0,05% | **não modelado** | não há | 3% / 6% |
| Backtest (`engine.py`) | 0,1% | 0,05% | metade (0,01%) | 1% do volume | não há |
| Scorecard (`evaluation.py`) | **retorno bruto, sem custos** | — | — | — | — |

Consequência prática (H18): a ida-e-volta custa ~0,3% sem spread e ~0,32%
com spread; uma operação precisa ganhar mais do que isso só para empatar.
E quem lê o `scorecard` como "rentabilidade" sobrestima o resultado (H10).

Este modelo fixa **uma** definição de custo e **uma** decomposição, usadas
por simulação, backtest, scorecard, Quant Arena e avaliação de agentes.
As diferenças restantes entre motores (preço de execução, stop/take,
risco) passam a ser explícitas — não mais custos escondidos.

## 2. Escolha de adaptação (arena v1 → v2)

- Os arquivos da Fase 05 em `quant-arena/` **não foram editados**: são a
  linha de base congelada (31 testes, OK).
- `lab/costs/engine_v2.py` é uma **nova versão versionada (v2)**: cópia
  documentada da lógica de `quant-arena/arena.py` — mesma regra de
  execução (o sinal do período `i` executa no preço de fechamento de
  `i+1`, sem look-ahead; posição aberta no fim é liquidada ao preço
  final) — estendida com o `CostModel` unificado.
- As **estratégias da Fase 05 são reutilizadas sem cópia**:
  `lab/costs/adapter.py` importa `quant-arena/strategies.py` por caminho
  e roda os sinais no motor v2. Só o motor foi versionado.
- Verificação: com `CostModel.arena_v1()` (mesmos custos da v1), a v2
  reproduz a v1 **exatamente** (diferença 0,0 de equity final, mesmo nº
  de trades) nas 9 estratégias × 3 períodos sintéticos da Fase 05 —
  teste `test_v2_with_v1_costs_reproduces_v1`.

## 3. Fórmulas

### 3.1 Custo de uma perna

Para uma perna (compra ou venda) com nocional `N` (USDT) e participação
`p = qty / volume_do_candle` (0 quando não há volume informado):

```
fee       = N × fee_rate
slippage  = N × slippage_rate
spread    = N × half_spread_rate        # metade do spread, por perna
impact    = N × impact_coeff × p        # impacto de liquidez
compute   = compute_cost_per_leg        # USDT fixo por perna (0 por defeito)
custo_perna = fee + slippage + spread + impact + compute
```

Padrão (`CostModel()`): `fee_rate=0,001`, `slippage_rate=0,0005`,
`half_spread_rate=0,0001` (spread total de 0,02%, como no backtest),
`impact_coeff=0`, `max_volume_fraction=0,01`, `compute_cost_per_leg=0`.
Ou seja, **0,16% do nocional por perna** no padrão — 0,32% por ida-e-volta.

Configurações nomeadas (reproduzem os motores antigos):
- `CostModel.arena_v1()` / `.simulation()`: taxa + slippage, sem spread,
  sem teto, sem impacto — 0,15% por perna.
- `CostModel.backtest()`: o padrão acima (com spread e teto de 1%).
- `CostModel.full()`: todos os componentes ligados (`impact_coeff=0,01`,
  valor de **exemplo, não calibrado** — calibrar contra execução real
  antes de usar como referência).

### 3.2 Contabilidade da execução

Compra com caixa `C` comprometido, taxa proporcional total `r`:
```
custo = C × r + compute
unidades = (C − custo) / preço
caixa_gasto = unidades × preço + custo     # exato, por construção
```
Venda de `q` unidades ao preço `P`:
```
bruto = q × P
custo = bruto × r + compute
caixa_recebido = bruto − custo
```

### 3.3 PnL e reconciliação

```
pnl_gross(trade) = variação de preço sobre o capital investido
pnl_net(trade)   = pnl_gross − custo_total(trade)
custo_total(trade) = soma dos custos de TODAS as pernas (compras e
                     vendas, parciais incluídas)
```

**Invariante de reconciliação** (testado — o teste FALHA se não fechar):
```
equity_final − equity_inicial = Σ pnl_net
                              = Σ pnl_gross − Σ custos
```
Vale para runs totalmente liquidados. Com posição residual não liquidada
por teto de volume no último período, vale a forma geral por fills:
```
equity_final = caixa_inicial − Σ caixa_gasto(compras)
               + Σ caixa_recebido_líquido(vendas)
               + unidades_residuais × preço_final
```
O residual é reportado em `residual_units` — nunca inventada execução.

### 3.4 Execuções parciais (liquidez)

Com volumes informados e `max_volume_fraction` definido (padrão 1% do
volume do candle, como o backtest), uma perna acima do teto executa só
até o teto (`partial=True` no fill). O restante fica em caixa (compra)
ou em posição (venda) e pode ser executado nos períodos seguintes, se o
sinal persistir. Sem volumes informados, não há teto. A liquidação final
também respeita o teto: se não couber, o restante fica como residual
a mercado — e o invariante usa a forma geral do §3.3.

### 3.5 Custo computacional

`compute_cost_per_leg` (USDT por perna) é um parâmetro **explícito, 0 por
defeito, documentado**. Só deve ser diferente de zero quando houver
**medição real** do custo computacional (ex.: custo de inferência de IA
ou de chamadas de API por operação). Nunca inventar um valor: um valor
inventado distorce a comparação exatamente como um custo omitido.

## 4. O que muda face à Fase 05 (H26)

| Dimensão | v1 (Fase 05) | v2 (este modelo) |
|---|---|---|
| Spread | não modelado | metade do spread por perna (0,01%) |
| Impacto de liquidez | não modelado | `impact_coeff × participação` |
| Teto de volume | não há | 1% do volume do candle (parcial) |
| Custo computacional | não há | parâmetro explícito, 0 por defeito |
| PnL por trade | só líquido | bruto e líquido, com decomposição |
| Livro de fills | não há | um fill por perna, com custos decompostos |
| Reconciliação | não testada | invariante testado (falha se não fechar) |

## 5. Exemplos numéricos (calculados pelos testes / scripts, não à mão)

### Exemplo 1 — buy-and-hold à mão (teste `test_buy_and_hold_cost_math`)

Capital 10.000 USDT; preços 100 → 105 → 110; sinais `[1, 1, 1]`.
O sinal de `i=0` executa no fechamento de `i+1` (105); liquidação a 110.
Modelo padrão (0,16% por perna):

| Passo | Cálculo | Valor |
|---|---|---|
| Custo da compra | 10.000 × 0,0016 | 16,000000 USDT |
| Capital investido | 10.000 − 16 | 9.984,000000 USDT |
| Unidades | 9.984 / 105 | 95,085714 |
| Bruto da venda | 95,085714 × 110 | 10.459,428571 USDT |
| Custo da venda | 10.459,428571 × 0,0016 | 16,735086 USDT |
| Caixa final | 10.459,428571 − 16,735086 | **10.442,693486 USDT** |
| Custo total | 16 + 16,735086 | 32,735086 USDT |
| pnl_gross | 95,085714 × (110 − 105) | 475,428571 USDT |
| pnl_net | 475,428571 − 32,735086 | **442,693486 USDT** |

Reconciliação: 10.442,693486 − 10.000 = 442,693486 = Σ pnl_net ✓.

### Exemplo 2 — decomposição de uma perna (teste `test_decomposition_sums_to_total`)

Nocional 10.000; fee 0,1%, slippage 0,05%, spread 0,01%,
`impact_coeff=0,01`, participação 0,5, compute 2,00 USDT:
fee 10,00 + slippage 5,00 + spread 1,00 + impacto 50,00 + compute 2,00
= **68,00 USDT**.

### Exemplo 3 — choque de custos (período B-regimes, tendência SMA 10/30)

Série sintética `generate_regime_prices(252, seed=7)`, volumes `seed=11`,
capital 10.000 USDT (7 trades nas quatro primeiras linhas; 8 na última,
porque a dinâmica de enchimento parcial muda com os custos — os sinais
são os mesmos, o fracionamento não):

| Configuração | Equity final | Custo total |
|---|---:|---:|
| Padrão (0,16%/perna) | 8.029,38 | 253,33 |
| Sem spread (0,15%/perna) | 8.043,66 | 237,59 |
| Custos dobrados (0,32%/perna) | 7.802,47 | 503,46 |
| Com impacto (`full`) | 8.015,39 | 268,75 |
| Compute 5 USDT/perna | 7.435,90 | 899,14 |

Leitura: o spread (0,01% por perna) custa 15,74 USDT a mais neste run;
dobrar os custos tira 226,91 USDT da equity; um custo computacional
inventado de 5 USDT por perna dominaria o custo total (899,14) — por
isso o §3.5 proíbe inventar esse valor.

### Exemplo 4 — execução parcial por teto de volume

Preços 100→129 (30 períodos), volumes 100/candle (teto = 1 unidade por
período), sinais `[1]×15 + [0]×15`: 30 fills, 29 parciais, 1 trade,
equity final 10.218,45, custo total 5,55 USDT, residual 0. A
reconciliação fecha mesmo com 29 pernas parciais (teste
`test_partial_fill_cap_binds_and_reconciles`).

## 6. Testes

```
cd lab/costs && python3 -m unittest test_costs -v
```
Resultado em 13/12/2026: **14 testes, OK (2,6 s)**. Cobertura:
- `test_reconciliation_explicit` — o teste de reconciliação explícito:
  falha se `equity_final − equity_inicial ≠ Σ pnl_net` ou
  `≠ Σ pnl_gross − Σ custos`, em 4 modelos de custo × 5 estratégias e
  em 5 séries de sinais aleatórios (seed 123).
- Valores à mão (§5, exemplos 1–2), custo computacional, spread,
  caixa sem operações, parâmetros inválidos, configurações nomeadas.
- Execuções parciais (teto) com reconciliação.
- Reprodução v1 × v2: 9 estratégias × 3 períodos, diferença 0,0.

## 7. Limites e não-verificados

- Os parâmetros padrão (taxa 0,1%, slippage 0,05%, spread 0,02%) são
  os do sistema auditado — **não calibrados contra execução real**,
  porque não há corretora real nem fills reais lidos (H7).
- O `impact_coeff` de exemplo (0,01) **não é calibração**.
- O modelo não inclui: financiamento, juros sobre caixa (o caixa não
  rende — mesma convenção da v1), impostos, nem custos de dados.
- Nada aqui afirma rentabilidade de qualquer estratégia.
