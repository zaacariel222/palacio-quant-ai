# GROK_PHASE10_HANDOFF.md
## Laboratório reproduzível

**Comando único:**
```bash
cd research/grok/phase09
PYTHONPATH=. python run_all.py
```

**Semente:** 42  
**Custos:** backtest (0.16%/lado)  
**Commit:** `c6ee9b9`

---

## Diagnóstico do bootstrap

O bootstrap anterior (-96.7%) reamostrava **preços** diretamente, criando descontinuidades artificiais entre blocos. Isso destruía a estrutura de tendência que a SMA explora.

**Correção:** reamostrar **retornos** e reconstruir preços por acumulação. Resultado: média -4.5% (intervalo amplo).

---

## Resultados reproduzíveis

| Ativo | SMA | Buy-hold | DD | Trades |
|-------|-----|----------|----|--------|
| BTCUSDT | +3.0% | -31.9% | -33.8% | 11 |
| ETHUSDT | +36.9% | -59.7% | -42.2% | 8 |
| SOLUSDT | -61.1% | -70.7% | -67.0% | 11 |
| BNBUSDT | -5.5% | -21.3% | -59.8% | 10 |

### Validação BTC

| Método | n | Média | p5 | p95 |
|--------|---|--------|----|-----|
| Bootstrap (retornos) | 50 | -4.5% | -65.8% | +103.9% |
| Monte Carlo | 200 | -15.1% | -59.8% | +46.1% |

---

## Classificação

| Ativo | Status |
|-------|--------|
| BTC | INCONCLUSIVO (intervalo amplo) |
| ETH | INCONCLUSIVO |
| SOL | REJEITADO |
| BNB | INCONCLUSIVO |

Nenhum CANDIDATO A TESTE PROSPECTIVO.

---

## Impedimentos

- Walk-forward: não executado (exige janelas a priori).
- Monte Carlo 10.000: reduzido a 200 por tempo; mecanismo de continuação não implementado.
- Histórico desde 2018: não buscado.
- Seletor adaptativo: não implementado.

## Declaração

Laboratório reproduzível entregue. Bootstrap corrigido. Nenhuma estratégia aprovada. Main preservada. VPS não modificada.
