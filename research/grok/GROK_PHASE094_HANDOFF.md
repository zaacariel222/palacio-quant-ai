# GROK_PHASE094_HANDOFF.md
## Validação da SMA 20/50

**Branch:** `grok/global-quant-research`  
**Status:** Métricas corrigidas. Ranking recalculado. Não aprovada.

---

## Por que o buy-and-hold mudou

| Relatório | BTC buy-hold | Causa |
|-----------|--------------|-------|
| 09.1 | -29.60% | Métrica antiga (aproximada) |
| 09.3 | -4.56% | **Erro:** `pos * r * initial_equity` não compõe corretamente |
| 09.4 | **-31.72%** | Reconciliado: qty = capital / (preço_entrada × 1.0016) |

Reconciliação BTC: entrada 67840.51 → saída 46468.23, custos 0.16%/lado, qty=0.147, net=-3172.

---

## Ranking corrigido (reinvest, custos oficiais, n=1000)

| Ativo | Buy-hold | SMA reinvest | SMA fixed | DD SMA |
|-------|----------|--------------|-----------|--------|
| BTCUSDT | -31.72% | +3.0% | +14.6% | -33.8% |
| ETHUSDT | -59.58% | +36.9% | +52.9% | -42.2% |
| SOLUSDT | -70.60% | -61.1% | -63.5% | -67.0% |
| BNBUSDT | -21.24% | -5.5% | +14.3% | -59.8% |

---

## Observações

- SMA 20/50 supera buy-hold em BTC e ETH neste período, mas perde em SOL.
- Drawdown permanece acima de 30% em todos os casos.
- Resultado é exploratório (período único, sem walk-forward).
- Parâmetros congelados: fast=20, slow=50.

---

## Impedimentos

- Histórico desde 2018: não buscado (rate limit / paginação).
- Walk-forward: não executado.
- Bootstrap / Monte Carlo 10.000: não executado.
- Resultados mensais/anuais: não gerados.

## Declaração

SMA 20/50 **não aprovada**. Evidência fora da amostra e validação prospectiva ausentes. Main preservada. VPS não modificada.
