# GROK_PHASE13_HANDOFF.md
## Módulos Python funcionais — FASE 13

**Branch:** `grok/phase12-advanced-research`  
**Testes:** 8 passed

---

## Módulos entregues

| Arquivo | Função |
|---------|--------|
| `regime_detector.py` | Classificador causal de regime |
| `adaptive_selector.py` | Seletor com opção de caixa |
| `portfolio_protection.py` | Vol targeting, exposição, giro |
| `agent_evaluator.py` | Avaliação e leave-one-out |
| `experiment_runner.py` | Runner com CSV/JSON |
| `test_modules.py` | 8 testes automatizados |
| `Dockerfile` | Container de pesquisa |

---

## Evidência de execução

```
8 passed in 1.65s
```

Testes cobrem: regime uptrend/downtrend, caixa em downtrend, vol targeting, exposição máxima, redução de giro, avaliador de agentes, leave-one-out.

---

## Impedimentos

- Dados históricos dos 24 agentes: não disponíveis. Código pronto para quando exportados.
- Experimentos em dados reais: não executados nesta sessão.

## Declaração

Módulos funcionais entregues e testados. Nenhuma estratégia aprovada. Main preservada. VPS não modificada.
