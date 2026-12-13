# Motor de Simulação e Carteira Virtual

## Carteira

- Saldo inicial: **10.000 USDT virtuais**. Nenhum dinheiro real é utilizado.
- Persistência em SQLite (`data/wallet.db`): reiniciar o serviço não perde histórico.
- Taxas de 0,1% e slippage de 0,05% por operação (configuráveis), aplicados ao preço de preenchimento.

## Ledger registrado

| Registro | Descrição |
|---|---|
| Saldo inicial / atualizado | Caixa e equity (caixa + posições a mercado) |
| Capital comprometido | Valor de mercado das posições abertas |
| Lucro realizado / não realizado | Por operação fechada e por posição aberta |
| Taxas e slippage | Acumulados e por operação |
| Drawdown | Pico histórico de equity vs. equity atual |
| Histórico de operações | Tabela `trades` com estratégia, ciclo e IDs únicos |
| Desempenho por ativo / estratégia | `performance_by("symbol" \| "strategy")` |
| Custos de IA | `ai_cost_usd` acumulado (0 com LLM simulado) |
| Curva de equity | `equity_history` a cada ciclo |

## Execução

- Apenas decisões aprovadas pelo motor de risco chegam ao EXECUTOR.
- Tamanho padrão da posição: 5% do equity (MAGNUS), limitado a 15% por ativo pelo risco.
- IDs de cliente únicos impedem execução duplicada, inclusive após reinício.
- Trava de integridade: dados velhos ou conexão caída = nenhuma operação nova.

## Avaliação (`src/evaluation/`)

Relatórios de 1h, 24h, 7d e 30d com retorno líquido após custos, win rate, drawdown máximo, comparação com buy-and-hold e cruzamento de EMAs, divergências entre agentes e desempenho por ativo/estratégia. Estratégias experimentais **não** são promovidas automaticamente.
