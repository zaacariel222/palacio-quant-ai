# FASE 09 — Resultados observados

**Semente:** 42  
**n:** 1000  
**Custo:** 0,30% por mudança de posição  
**Data:** 2026-12-14

## Ranking (retorno líquido)

| Estratégia | Líquido | Bruto | Max DD | Sharpe | Trades | Exposição | Custos |
|------------|---------|-------|--------|--------|--------|-----------|--------|
| regime_oracle | +0.5293 | +0.5413 | -12.02% | 1.00 | 4 | 50.00% | 0.0120 |
| cash | 0.0000 | 0.0000 | 0.00% | 0.00 | 0 | 0.00% | 0.0000 |
| buy_hold | -0.2602 | -0.2572 | -53.75% | -0.27 | 1 | 99.90% | 0.0030 |
| breakout_20 | -0.5010 | +0.2520 | -50.64% | -0.96 | 251 | 26.90% | 0.7530 |
| vol_filter | -0.6338 | -0.1838 | -60.35% | -0.89 | 150 | 78.30% | 0.4500 |
| momentum_20 | -0.6979 | -0.2389 | -61.92% | -0.71 | 153 | 97.90% | 0.4590 |
| mean_rev_20 | -1.2703 | -0.3703 | -72.74% | -2.68 | 300 | 17.20% | 0.9000 |

## Investigação de prejuízos

| Condição | Líquido | Trades |
|----------|---------|--------|
| baseline momentum | -0.6979 | 153 |
| entrada atrasada (+5) | -1.0249 | 153 |
| excesso de operações (15% flip) | -2.2379 | 581 |

## Ablation WAIT

| Variante | Líquido | Trades |
|----------|---------|--------|
| full | -0.6979 | 153 |
| sparse_wait (50% zeros forçados) | -2.0651 | 525 |

## Interpretação

- Apenas o **regime_oracle** (conhecimento perfeito de regime) foi positivo. Não é implementável.
- **Caixa** foi a segunda melhor opção (retorno zero, risco zero).
- Todas as estratégias reais foram negativas após custos.
- Breakout teve retorno bruto positivo, mas custos (251 trades) consumiram o edge.
- Entrada atrasada e excesso de operações pioraram o resultado.
- Mais WAIT não ajudou nesta simulação (aumentou ruído).

## Declaração

Nenhuma estratégia implementável demonstrou vantagem líquida sobre caixa ou buy-and-hold nesta simulação. Resultados negativos preservados.
