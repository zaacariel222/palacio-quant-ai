# Validação Operacional — Fase 03

Suíte reproduzível em `tests/test_operational_validation.py` (cenários controlados, sem forçar operações no ciclo normal de mercado). Execução: `pytest -q` → 58 testes passando.

| # | Cenário | Resultado |
|---|---|---|
| 1 | Compra simulada | Ordem preenchida, posição aberta registrada |
| 2 | Venda simulada | PnL realizado calculado com taxas/slippage |
| 3 | Ordem recusada | Drawdown de 20% ⇒ risco reprova a proposta |
| 4 | Fechamento de posição | Posição zerada, perda registrada |
| 5 | Execução parcial | Liquidez insuficiente ⇒ `PARTIALLY_FILLED` na quantidade possível |
| 6 | Ordem duplicada | Mesmo `client_order_id` rejeitado |
| 7 | Perda de conexão | Fonte real indisponível ⇒ WAIT, zero ordens |
| 8 | Reinicialização | Nova instância enxerga trades, posição e reconciliação íntegra |
| 9 | Stop de emergência | `EMERGENCY_STOP` ⇒ decisão WAIT com justificativa de emergência |
| 10 | Dados desatualizados | Candle velho reprova no frescor |
| 11 | Falha do modelo de IA | Sem credencial/orçamento ⇒ chamada bloqueada e registrada |
| 12 | Divergência de saldo | Reconciliação recomputa o caixa do ledger e detecta adulteração |

## Reuniões extraordinárias

Gatilhos avaliados após cada ciclo (cooldown de 30 min): divergência entre departamentos, notícia de alta relevância, spread > 0,1% (liquidez), anomalia de integridade e mudança de regime de volatilidade. No primeiro ciclo da Fase 03, os gatilhos de divergência e notícia relevante dispararam e a reunião extraordinária foi executada e registrada em log.

## Comprovação de funcionamento (12/12/2026, 22:51 America/Bahia)

- Processo: PID 5103 (`service.runner`), iniciado às 01:50:33Z, WebSocket saudável.
- Último ciclo: 01:51:51Z, decisão WAIT, integridade aprovada (desvio de relógio 0,89 s).
- Histórico: 21+ ciclos registrados no histórico dos agentes desde 22:34.
- Persistência: serviço reiniciado duas vezes durante a Fase 03; carteira (10.000 USDT), histórico e auditoria preservados.
- Verificação horária: agendamento `palacio-quant-ciclos` ativo, que reinicia o serviço se ele cair e reporta decisão e carteira.
- Limitação do ambiente: esta máquina é um ambiente de trabalho temporário (pode ser substituído em atualizações). **Não há garantia de funcionamento permanente**; a verificação horária é a rede de segurança atual, e o Docker está pronto para uma VPS.
