# GROK_PHASE095_HANDOFF.md
## Inteligência adaptativa e proteção patrimonial

**Branch:** `grok/global-quant-research`  
**Comando único:** `PYTHONPATH=. python research/grok/phase09/lab_real.py`

---

## Correções

1. `lab_real.py` agora usa `metrics_v3`.
2. Cenários `fixed` e `reinvest` separados. `official` = `reinvest` (motor usa patrimônio corrente).
3. Solana: SMA perde menos que buy-hold (-61% vs -71%), mas ambos negativos. Não é vantagem.

---

## Ranking (reinvest, custos oficiais, n=1000)

| Ativo | SMA | Buy-hold | Delta | DD | Classificação |
|-------|-----|----------|-------|-----|---------------|
| BTCUSDT | +3.0% | -31.9% | +34.9% | -33.8% | INCONCLUSIVO |
| ETHUSDT | +36.9% | -59.7% | +96.5% | -42.2% | INCONCLUSIVO |
| SOLUSDT | -61.1% | -70.7% | +9.6% | -67.0% | REJEITADO |
| BNBUSDT | -5.5% | -21.4% | +15.9% | -59.8% | INCONCLUSIVO |

---

## Validação executada (BTC)

| Método | n | Média | p5 | p95 |
|--------|---|--------|----|-----|
| Block bootstrap | 100 | -96.7% | -99.5% | -88.5% |
| Monte Carlo | 1000 | -17.8% | -59.4% | +40.5% |

Bootstrap destrói o edge. Monte Carlo mostra intervalo amplo incluindo prejuízo.

---

## Impedimentos

- Histórico desde 2018: não buscado (rate limit).
- Walk-forward completo: não executado.
- Monte Carlo 10.000: reduzido a 1000 por tempo.
- Seletor adaptativo: não implementado.
- Proteção patrimonial: não testada.

## Declaração

Nenhuma estratégia classificada como CANDIDATO A TESTE PROSPECTIVO. Bootstrap indica fragilidade do edge. Main preservada. VPS não modificada.
