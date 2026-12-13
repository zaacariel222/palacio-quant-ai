# Motor de risco

- Determinístico e separado dos agentes; limites em `config/risk_limits.yaml` (provisórios, só simulação).
- A corretora simulada consulta o motor antes de cada ordem; não existe aprovação a forjar.
- Cotação e horário são renovados depois da análise. Sem cotação recente ou volatilidade: veto.
- Perda diária, drawdown, sequência de perdas e HALT bloqueiam **compras**; vender e fechar continua
  permitido, sem venda a descoberto.
- Carteira, ordens executadas e parada de emergência sobrevivem a reinícios (SQLite).

## Limitações
1. **Não há stop-loss**: nenhuma posição é fechada automaticamente por preço.
2. A exposição é calculada ao preço de cotação; o slippage pode excedê-la em fração de ponto.
3. Perdas são vistas a cada coleta (padrão 60 s), não entre elas.
4. Isolamento por convenção no mesmo processo. Execução real exigiria serviço separado.
5. A auditoria detecta alteração no meio da trilha, não o corte do final.
6. Sem filtros de corretora (lote, tick) nem execução parcial na simulação ao vivo.
7. Um processo por banco de dados. Não rode `python -m palacio cycle` com o serviço ligado.
