# Continuação da FASE 10 — Automação para Claude

**Branch:** `grok/global-quant-research`  
**Commits:** `45a22c5`, `a5eec9c`

---

## Comandos para execução independente

```bash
cd research/grok/phase09

# Bootstrap 10.000 (lotes de 100, retomável)
PYTHONPATH=. python batch_runner.py --task bootstrap --n 10000 --batch 100

# Monte Carlo 10.000 (lotes de 100, retomável)
PYTHONPATH=. python batch_runner.py --task montecarlo --n 10000 --batch 100

# Retomar após interrupção
PYTHONPATH=. python batch_runner.py --task bootstrap --resume
PYTHONPATH=. python batch_runner.py --task montecarlo --resume

# Walk-forward
PYTHONPATH=. python walk_forward.py
```

Checkpoint em `data/checkpoint_{task}.json`. Sementes independentes por lote.

---

## Walk-forward executado (parâmetros congelados 20/50)

### BTCUSDT (5 folds)
| Fold | Return | DD | Trades |
|------|--------|----|--------|
| 0 | -1.6% | -15.1% | 2 |
| 1 | -31.1% | -35.2% | 1 |
| 2 | -0.1% | -10.5% | 2 |
| 3 | +10.1% | -13.2% | 2 |
| 4 | -2.2% | -10.7% | 1 |
| **Média** | **-5.0%** | | |

### ETHUSDT (5 folds)
| Fold | Return | DD | Trades |
|------|--------|----|--------|
| 0 | +18.1% | -19.8% | 1 |
| 1 | -30.6% | -36.1% | 1 |
| 2 | -2.7% | -14.6% | 1 |
| 3 | +29.8% | -5.6% | 1 |
| 4 | -4.4% | -14.1% | 1 |
| **Média** | **+2.0%** | | |

---

## Classificação

| Ativo | Walk-forward | Status |
|-------|--------------|--------|
| BTC | -5.0% média | INCONCLUSIVO |
| ETH | +2.0% média | INCONCLUSIVO |

Nenhum CANDIDATO A TESTE PROSPECTIVO. Resultados exploratórios.

---

## Impedimentos

- Bootstrap/Monte Carlo 10.000: automação pronta, não executada nesta sessão.
- Histórico desde 2018: não buscado (Binance Vision mensal).
- Seletor adaptativo: não implementado.
- Controle de risco: não testado.

## Declaração

Automação entregue para execução independente. Walk-forward executado. Nenhuma estratégia aprovada. Main preservada. VPS não modificada.
