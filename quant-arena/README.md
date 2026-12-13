# Quant Arena — README

Ambiente de comparação de estratégias do **QUANT RESEARCH LAB — Palácio Quant AI** (Isaac Ariel, Palácio Digital).

Python puro, **somente biblioteca padrão (stdlib)**. Sem dependências externas, sem rede, sem credenciais, sem dinheiro real. Todos os dados usados aqui são **sintéticos e determinísticos** (seed fixo), apenas para exemplo e teste do motor.

## Arquivos

| Arquivo | Papel |
|---|---|
| `arena.py` | Motor: carteira virtual de 10.000 USDT, execução com custos, registro de trades, métricas. |
| `strategies.py` | 9 estratégias: `buy_and_hold`, `trend_following` (`sma_crossover`), `mean_reversion`, `breakout`, `momentum`, `volatility`, `volume`, `combined`, `wait_only`. |
| `metrics.py` | Retorno líquido, drawdown, taxa de acerto, expectativa, Sharpe, Sortino, Profit Factor, IC por bootstrap. |
| `data.py` | Gerador de dados sintéticos determinísticos (seed fixo), incl. volumes sintéticos. **Não é dado real.** |
| `test_arena.py` | Testes unitários (`unittest`, stdlib). |
| `run_experiment.py` | Experimento da FASE 05: 3 períodos sintéticos, OOS, walk-forward, choque de custos. Gera os números de `../STRATEGY_COMPARISON.md`. |

## Como usar

```python
from arena import Arena
from data import generate_prices
from strategies import sma_crossover, buy_and_hold, wait_only

prices = generate_prices(252, seed=42)  # sintético, só para exemplo

for name, fn in [("buy_and_hold", buy_and_hold),
                 ("sma_crossover", sma_crossover),
                 ("wait_only", wait_only)]:
    result = Arena(prices).run(fn(prices))
    print(name, result["metrics"])
```

Custos são configuráveis por experimento (padrão: taxa 0,1% + slippage 0,05% por operação):

```python
result = Arena(prices, fee_rate=0.001, slippage_rate=0.0005).run(signals)
```

## Como rodar os testes

A partir deste diretório:

```bash
python3 -m unittest -v
```

Resultado verificado em 13/12/2026 (FASE 05): **31 testes, todos passaram (OK, 0,580 s)** — eram 23 na fase anterior; 8 novos cobrem rompimento, momentum, volatilidade, volume, combinada e volumes sintéticos. Na fase anterior, a primeira execução teve 22/23: a única falha era a expectativa escrita no próprio teste de drawdown (110→80 = 27,27%, não 20% como constava); o código estava correto.

## Experimento comparativo (FASE 05)

```bash
python3 run_experiment.py
```

Calcula as 9 estratégias em 3 períodos sintéticos distintos (alta, regimes, queda), fora da amostra (últimos 30%), walk-forward (4 janelas) e choque de custos. Os números são transcritos em `../STRATEGY_COMPARISON.md`. Conclusão do experimento: **nenhuma estratégia mostrou vantagem estatística após custos; a arena não tem vencedor nesta rodada.**

## Regras da arena (resumo)

- Carteira virtual independente de **10.000 USDT por experimento**, mesmas condições e mesmos dados para todos.
- Posição 0 (caixa) ou 1 (100% comprado). Sem alavancagem, sem short.
- O sinal do período `i` executa no preço de `i+1` — sem look-ahead.
- O caixa não rende. Posição aberta no fim é liquidada ao preço final, com custo normal de venda.
- O vencedor **não** é escolhido só pelo maior lucro histórico. Ver `../QUANT_ARENA.md` e `../SCIENTIFIC_VALIDATION.md`.

## Limitações (leia antes de concluir qualquer coisa)

- Os dados sintéticos não representam o mercado real; nenhum resultado aqui é evidência de rentabilidade.
- Custos padrão são arbitrários e devem ser calibrados com custos reais antes de qualquer avaliação séria.
- O motor não modela liquidez, impacto de mercado, gaps, falhas de execução, nem latência.
- Sharpe/Sortino sem anualização por padrão (`periods_per_year=1`); informe o valor correto ao anualizar.
- Bootstrap com 1.000 reamostragens é ilustrativo; amostras pequenas produzem intervalos largos e pouco informativos.
- Nada aqui autoriza uso de dinheiro real. Ver o checklist de validação em `../SCIENTIFIC_VALIDATION.md` antes de qualquer conclusão.
