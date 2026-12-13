# Motor de risco

Determinístico e separado dos agentes. Limites em `config/risk_limits.yaml` (provisórios, só simulação).

## Caminho de uma ordem
1. **Duplicidade**: recusa o mesmo `decision_id` ou a mesma chave `ativo:intervalo:candle:ação`, inclusive após reinício.
2. **Motor** (`risk/engine.py`): cotação recente, volatilidade, exposição projetada com taxas, perda diária,
   drawdown, sequência de perdas, HALT.
3. **Projeção**: calcula a carteira depois da ordem, sem alterar a atual.
4. **Verificação independente** (`risk/verifier.py`): recalcula os limites sobre o resultado e confere se a
   aprovação é desta decisão, recente e sem alteração. Um defeito no motor não basta para a ordem passar.
5. **Gravação** de ordem, execução, carteira, auditoria e eventos em uma só transação.

## Saídas automáticas
- Stop-loss de 3% e take profit de 6% sobre o custo médio, gravados na abertura da posição.
- Monitor a cada 5 s (`PALACIO_MONITOR_SECONDS`) com preço do fluxo em tempo real ou REST. Funciona em HALT.
- A execução usa o preço disponível: num salto, a perda pode passar de 3%.
- Cotação com mais de 60 s nunca dispara saída; sem preço, sai um `system_halted` e a posição continua aberta.

## Paradas e recuperação
- `POST /api/risk/emergency-stop` ou `python -m palacio halt [--liquidate]` bloqueiam compras. Vender continua permitido.
- Retomar só no servidor: `python -m palacio resume`, que se recusa se a carteira não fechar com as execuções.
- Ao iniciar, caixa e posições são recalculados a partir das execuções; divergência aciona HALT.
- Só um processo opera a carteira (trava de 30 s no banco). Se ele cair, outro assume.

## Limitações
1. Sem filtros de lote/tick nem execução parcial na simulação ao vivo.
2. Motor e verificador rodam no mesmo processo. Execução real exigiria serviço separado.
3. A auditoria detecta alteração no meio da trilha, não o corte do final.
4. O stop simulado depende do sistema ligado; não há ordem registrada em corretora.
