# GROK_PHASE09_HANDOFF.md
## Handoff para Claude Code — FASE 09

**Branch:** `grok/global-quant-research`  
**Data:** 2026-12-14  
**Status:** Laboratório. Não altera main, VPS ou motor de risco.

---

## O que foi entregue

| Arquivo | Conteúdo |
|---------|----------|
| `research/grok/phase09/lab.py` | Laboratório executável: estratégias, métricas líquidas, investigação de prejuízos, ablation WAIT |
| `research/grok/phase09/run_experiments.py` | Runner que produz ranking |

## Como executar

```bash
cd research/grok/phase09
PYTHONPATH=. python run_experiments.py
```

Semente fixa (42). Custos: 0,30% por mudança de posição.

## Prioridades cobertas

### P1 — Investigação dos prejuízos
- Entrada atrasada: sinal defasado 5 períodos.
- Excesso de operações: flips aleatórios de 15%.
- Dependência de WAIT: ablation sparse vs full.
- Por regime: métricas condicionais.

### P2 — Desempenho dos agentes
Não há logs individuais dos 24 agentes nesta branch de pesquisa.  
O laboratório fornece o framework de ablation. Contribuição marginal deve ser medida com dados reais de sinais quando disponíveis.

### P3 — Estratégias adaptativas
Comparadas (simulação com regimes):
- buy_hold, cash, momentum_20, mean_rev_20, breakout_20, vol_filter, regime_oracle.

### P4 — Validação
- Newey-West: revisão anterior (`ffa376b`) marca combinação SR_HAC + T_eff como **experimental** e desativada por padrão. Evita correção duplicada.
- DSR clássico recomendado. Lo η(q) estável.
- CPCV/PBO permanece separado; caminhos compartilham dados.

### P5 — Ranking executivo
O runner produz: retorno bruto/líquido, drawdown, acerto, profit factor, expectativa, Sharpe, Sortino, custos, trades, exposição.

## Declaração

Em simulação com regimes sintéticos e custos de 0,30%, **nenhuma estratégia simples superou consistentemente buy-and-hold líquido** na semente de referência. O oracle de regime é um limite superior, não uma estratégia implementável.

Resultados negativos são preservados. Não há evidência de vantagem líquida nesta fase.

## O que Claude precisa integrar

1. Apontar `lab.py` para dados históricos reais (quando disponíveis, sem APIs pagas).
2. Conectar sinais dos 24 agentes para ablation real.
3. Manter Newey-West experimental desativado por padrão.
4. Não promover resultados de simulação a decisão de capital.

## Limitações

- Dados sintéticos com regimes conhecidos (não são históricos reais).
- Sem logs individuais dos 24 agentes.
- Walk-forward e CPCV completos exigem série real contínua.
- Tudo em simulação. Main preservada. VPS não modificada.
