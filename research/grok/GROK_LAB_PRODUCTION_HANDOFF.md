# GROK_LAB_PRODUCTION_HANDOFF.md
## Laboratório pronto para execução independente

**Branch:** `grok/global-quant-research`  
**Commits:** `8f61d23`, `2bae318`, `7080c66`, `58702d0`

---

## Execução

```bash
cd research/grok/phase09

# Docker
docker build -t quant-lab .
docker run --cpus=2 --memory=2g quant-lab

# Direto
PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --n 10000 --batch 100
PYTHONPATH=. python batch_runner.py --task montecarlo --symbol BTCUSDT --n 10000 --batch 100
PYTHONPATH=. python walk_forward.py
```

Checkpoint isolado: `data/checkpoint_{task}_{symbol}.json`

---

## Seletor adaptativo (experimental)

| Ativo | Adaptativo | Buy-hold | DD | Exposição |
|-------|------------|----------|----|-----------|
| BTCUSDT | -13.3% | -31.9% | -23.3% | 16% |
| ETHUSDT | -12.3% | -59.6% | -14.6% | 2% |

Reduz drawdown, mas permanece negativo. Permanece em caixa na maior parte do tempo.

---

## Walk-forward (executado)

| Ativo | Média | Status |
|-------|-------|--------|
| BTC | -5.0% | INCONCLUSIVO |
| ETH | +2.0% | INCONCLUSIVO |

---

## Classificação final

| Estratégia | Status |
|------------|--------|
| SMA 20/50 | INCONCLUSIVO |
| Seletor adaptativo | INCONCLUSIVO |
| Buy-hold | REJEITADO (período) |

Nenhum CANDIDATO A TESTE PROSPECTIVO. Nenhuma estratégia comprovadamente lucrativa.

---

## Impedimentos

- Bootstrap/Monte Carlo 10.000: automação pronta, não executada.
- Histórico desde 2018: não buscado (Binance Vision).
- Proteção patrimonial adicional: seletor reduz DD, mas não elimina prejuízo.

## Declaração

Laboratório pronto para execução independente. Nenhuma estratégia aprovada. Main preservada. VPS não modificada. Sem dinheiro real.
