# GROK_PHASE091_HANDOFF.md
## Correção obrigatória da FASE 09

**Branch:** `grok/global-quant-research`  
**Status:** Parcialmente executada. Requisitos obrigatórios pendentes listados abaixo.  
**Não declarar concluída.**

---

## 1. Dados reais

| Símbolo | Fonte | Intervalo | n | Período | SHA256 |
|---------|-------|-----------|---|--------|--------|
| BTCUSDT | data-api.binance.vision | 1d | 1000 | 2024-03-20 a 2026-12-14 | `1d6fa158cec9657297a7167e939fc8ba2d8f6137be16e2e724896b38b62d5465` |
| ETHUSDT | data-api.binance.vision | 1d | 1000 | 2024-03-20 a 2026-12-14 | `29e755ba294dcfa57175d6f29a4b577715f54e9bc6c0f0f55f25cb1800e3015b` |

API pública gratuita. Sem chaves. Dados sintéticos restritos a testes unitários.

**Impedimento:** Não há cache histórico versionado pelo Claude na branch de pesquisa. Dados buscados diretamente da API pública.

---

## 2. Métricas corrigidas

Arquivo: `research/grok/phase09/metrics.py`

- Retorno composto: `(final / initial) - 1`
- Reconciliação: `initial_equity` e `final_equity`
- Win rate por operação encerrada
- Ordens vs operações vs turnover
- Anualização: 365 para 1d
- Sharpe / Sortino / drawdown corrigidos
- Custos separados: fee 0,10%, spread 0,10%, slippage 0,10%
- Custo de encerramento incluído (por lado)

---

## 3. Regime causal

Arquivo: `research/grok/phase09/regime.py`

`regime_oracle` excluído do ranking. Classificador causal usa apenas informação até t-1.

---

## 4. Ranking com dados reais (BTCUSDT)

| Estratégia | Composto | Final | Max DD | Sharpe | Trades | WR | Custos |
|------------|----------|-------|--------|--------|--------|----|--------|
| cash | 0.00% | 10000 | 0.0% | 0.00 | 0 | — | 0.0000 |
| regime_causal | -17.78% | 8222 | -61.8% | 0.01 | 102 | 40% | 0.6120 |
| buy_hold | -29.60% | 7040 | -65.4% | -0.04 | 1 | 0% | 0.0030 |
| momentum_20 | -45.28% | 5472 | -73.1% | -0.24 | 108 | 33% | 0.6450 |
| mean_rev_20 | -70.91% | 2909 | -72.6% | -1.83 | 142 | 35% | 0.8520 |

ETHUSDT: todas negativas; cash é a melhor opção implementável.

---

## 5. Auditoria dos 24 agentes

**Impedimento exato:** Os agentes em `src/palacio/agents/registry.py` são configurações YAML com permissões e prompts. Não há logs de sinais históricos por agente versionados nesta branch. Ablation individual exige:
- Série de sinais de cada agente em dados reais, ou
- Interface de execução isolada por agente.

Não substituí agentes oficiais por estratégias genéricas. A limitação está registrada.

---

## 6. Validação científica

| Método | Status | Impedimento |
|--------|--------|-------------|
| Walk-forward | Não executado | Exige série contínua e janelas definidas a priori |
| CPCV | Não executado | Caminhos compartilham dados; requer reconstrução explícita |
| Monte Carlo | Não executado | Disponível em `src/palacio/quant/monte_carlo.py`; não aplicado aos rankings reais |
| Block bootstrap | Não executado | — |
| Controle múltiplo | Não executado | — |
| DSR | Não aplicado ao ranking real | Módulo existe; Newey-West experimental desativado |
| Sensibilidade | Não executado | — |
| Custos adversos | Não executado | — |
| Exposição equivalente | Não executado | — |

Históricos examinados são **exploratórios**. Hipóteses para dados prospectivos devem ser registradas antes de nova coleta.

---

## 7. O que Claude precisa fornecer

1. Logs de sinais dos 24 agentes em BTCUSDT/ETHUSDT para ablation.
2. Confirmação do custo oficial (taxa/spread/slippage) no motor de risco.
3. Série contínua para walk-forward e CPCV.
4. Não promover resultados exploratórios a decisão de capital.

## Declaração

FASE 09.1 **não concluída**. Dados reais e métricas corrigidas executados. Auditoria de agentes e validação científica completa bloqueadas por impedimentos registrados. Main preservada. VPS não modificada.
