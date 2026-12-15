# ADAPTIVE_ENGINE.md
## Motor adaptativo experimental — FASE 12

---

## Implementação existente

`research/grok/phase09/adaptive.py`

- Causal: usa apenas dados até t-1.
- Permanece em caixa se vol alta ou sem tendência.
- Spot-only (não opera short).

---

## Resultados (Fase 09.5)

| Ativo | Adaptativo | Buy-hold | DD | Exposição |
|-------|------------|----------|----|-----------|
| BTC | -13.3% | -31.9% | -23.3% | 16% |
| ETH | -12.3% | -59.6% | -14.6% | 2% |

Reduz DD, mas negativo. Fase 11: rejeitado em BTC/SOL/BNB; inconclusivo em ETH.

---

## Classificação

**INCONCLUSIVO.** Não aprovado para produção.
