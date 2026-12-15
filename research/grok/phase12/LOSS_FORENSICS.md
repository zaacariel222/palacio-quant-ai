# LOSS_FORENSICS.md
## Investigação de prejuízos — FASE 12

---

## Fatores identificados

| Fator | Evidência | Impacto |
|-------|-----------|--------|
| Excesso de operações | Fase 09: 15% flip → -2.24 vs -0.70 | Alto |
| Entrada atrasada | Fase 09: +5 períodos → -1.02 vs -0.70 | Médio |
| Custos | 0.16%/lado; 100+ trades consomem edge | Alto |
| Drawdown | SMA: -33% a -67%; walk-forward: -54% a -83% | Alto |
| Regime | SMA perde em range e alta vol | Médio |

---

## Diferenciação correlação/causalidade

- Excesso de trades **causa** prejuízo (custos diretos).
- Entrada atrasada **correlaciona** com pior resultado (pode ser regime).
- SMA 10/30 **correlaciona** com retorno em ETH/SOL, mas não **causa** (walk-forward não confirma).

---

## Recomendação

Reduzir frequência. Permanecer em caixa quando sem edge. Não afrouxar proteções.
