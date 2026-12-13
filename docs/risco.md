# Motor de risco

- Determinístico e separado dos agentes; limites em `config/risk_limits.yaml`.
- A corretora simulada consulta o motor antes de cada ordem. Não existe "token de aprovação" a forjar.
- Falha fechada: sem cotação recente ou volatilidade, a compra é recusada.
- Limites de perda, drawdown, circuit breaker e HALT bloqueiam **compras**.
  Vendas e fechamentos (sem venda a descoberto) continuam permitidos.

## Limitações a resolver antes de qualquer testnet

1. Carteira, HALT, circuit breaker e IDs já executados ficam só em memória: reiniciar apaga tudo.
2. O isolamento é por convenção dentro do mesmo processo Python. Para execução real,
   o motor e as chaves precisam rodar em serviço separado.
3. O dia e o pico só são atualizados quando há ciclo ou ordem; perdas entre ciclos não são vistas.
4. O ciclo de demonstração cuida de um ativo por carteira.
5. A auditoria detecta alteração no meio da trilha, mas não o corte dos registros finais.
6. Não há filtros de corretora (lote mínimo, tick), execução parcial nem latência.
7. Os valores dos limites são provisórios e precisam ser definidos pelo proprietário.
