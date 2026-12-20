# Autonomia quando uma ordem fica com resultado desconhecido

Testado com corretora falsa (`tests/test_final_parada.py`). Nada disto está em produção.

| Recurso | Situação |
|---|---|
| Reconciliação automática periódica | O trabalhador procura a ordem desconhecida no máximo 1x/min, sem depender de decisão nova. |
| Consulta pelo identificador | `newClientOrderId` determinístico; consulta por ele e, se não aparecer, pelos negócios da conta. |
| Execução parcial | Só é aplicada quando os negócios somam a quantidade executada; o resto é vendido em nova tentativa. |
| Recuperação após reconexão | A próxima procura bem-sucedida registra a ordem e libera o ativo. |
| Persistência | A linha é gravada antes do envio; sobrevive a reinício. Cópia antiga restaurada é coberta pela importação do histórico. |
| Isolamento do ativo | Vendas: só o ativo afetado. Compras: todas bloqueadas (não se sabe quanto foi gasto). Reconciliação para a conta. |
| Alertas escalonados | Aviso imediato e renovado aos 5, 30 e 120 min; Telegram no máximo 1x/h por texto. |
| Proteção nativa da corretora | **Não implementada.** A Binance tem ordens `STOP_LOSS_LIMIT` e OCO, que ficam na corretora e atuam com o servidor fora do ar. Exigem novas rotas de escrita, cancelamento coordenado com as vendas do Palácio e tratamento de ordem limite não preenchida numa queda rápida. Recomendação: avaliar só na Testnet depois de 17/01; não é ajuste pequeno. |
| Nunca reenviar sem confirmação | Mantido: só a liberação humana com 2FA permite reenviar o que a corretora não mostra. |

## O que ainda precisa de você
Se a corretora nunca mostrar a ordem (ela não chegou), o stop-loss daquele ativo fica suspenso até você conferir e
liberar com 2FA. O sistema não decide isso sozinho: não há confirmação segura de que a ordem não foi executada.
