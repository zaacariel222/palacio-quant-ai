# STRATEGY_DISCOVERY.md
## Investigação das estratégias — FASE 12

**Fonte:** Fase 11 (320.000 simulações, histórico 2017-2026)

---

## Resultados da Fase 11 (Holm, 16 comparações)

| Estratégia | BTC | ETH | SOL | BNB | Classificação |
|------------|-----|-----|-----|-----|---------------|
| SMA 50/200 | Rejeitada | Rejeitada | Rejeitada | Rejeitada | REJEITADA |
| Adaptativa Grok | Rejeitada | Inconclusiva | Rejeitada | Rejeitada | REJEITADA |
| SMA 20/50 | Inconclusiva | Inconclusiva | Inconclusiva | Inconclusiva | INCONCLUSIVA |
| SMA 10/30 | — | Candidata | Candidata | — | INCONCLUSIVA |

**SMA 10/30:** candidata em ETH/SOL, mas walk-forward perdeu para buy-and-hold em BTC, SOL, BNB com DD de -54% a -83%.

---

## Por que funciona em alguns ativos

- ETH: tendências mais persistentes no período.
- SOL: alta volatilidade; SMA captura swings, mas DD alto.
- BTC: mais eficiente; edge menor.
- BNB: correlacionado com BTC; sem edge independente.

---

## Conclusão

Nenhuma estratégia aprovada. SMA 10/30 é a única candidata, mas evidência insuficiente. Walk-forward não confirma vantagem sobre buy-and-hold.
