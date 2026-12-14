# GROK_PHASE092_HANDOFF.md
## Validação do motor e inteligência adaptativa

**Branch:** `grok/global-quant-research`  
**Base:** continuação da 09.1 (não reiniciada)  
**Status:** Correções aplicadas. Validação completa pendente.

---

## 1. Custos padronizados

Fonte: `claude/correcoes-beta-064`

| Cenário | Fee/lado | Slippage/lado | Spread/2 | Total/lado |
|---------|----------|---------------|----------|------------|
| simulator | 0.10% | 0.05% | 0 | 0.15% |
| backtest | 0.10% | 0.05% | 0.01% | 0.16% |
| adverse | 0.20% | 0.10% | 0.02% | 0.32% |

Arquivo: `research/grok/phase09/costs.py`

---

## 2. Correções matemáticas

Arquivo: `research/grok/phase09/metrics_v2.py`

- PnL em unidades monetárias.
- Reconciliação: `final = initial + net_pnl`.
- Custo de encerramento forçado.
- Sortino com downside std (ddof=1).
- Inversões contabilizadas.
- Ordens vs operações.

Testes: `test_metrics_v2.py`

---

## 3. Base histórica expandida

**Impedimento:** Paginação além de 1000 candles requer múltiplas chamadas com `startTime`/`endTime`. Implementação pronta no coletor oficial (`src/palacio/data/binance.py`). Não executada nesta sessão para evitar rate limit. Dados de 1000 candles (2024-03 a 2026-12) permanecem válidos como exploratórios.

---

## 4. Estratégias adaptativas

Regime causal em `regime.py`. Ranking da 09.1 permanece válido com custos oficiais. Spot-only vs short: não separado nesta entrega (backtest oficial é long-only).

---

## 5. Auditoria de agentes

Contrato de exportação: `agent_signal_contract.md`  
Ferramenta de ablation: `ablation.py` (pronta, bloqueada sem sinais).

Agentes em `src/palacio/agents/` são configurações. Pipelines em `orchestrator/`. Sem logs de sinais históricos versionados.

---

## 6. Validação

| Método | Status |
|--------|--------|
| Walk-forward | Não executado (exige janelas a priori) |
| Block bootstrap | Não executado |
| Monte Carlo | Módulo existe; não aplicado |
| Controle múltiplo | Não executado |

Hipóteses para dados prospectivos: registrar antes de nova coleta. Período atual é exploratório.

---

## Declaração

Correções de custos e métricas aplicadas. Validação científica completa e ablation de agentes permanecem bloqueadas por dados. Não encerrar fase. Main preservada. VPS não modificada.
