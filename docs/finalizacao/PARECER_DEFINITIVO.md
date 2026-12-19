# Parecer definitivo (19/12/2026)

**A plataforma não está concluída.** Nada foi implantado, juntado à `main` ou acionado em produção. Somente simulação.
`CHECKLIST_E_PARECER.md` continua valendo para a tabela por funcionalidade; este documento atualiza as pendências.

## Resolvível agora (não altera o teste oficial)
| # | Pendência | Quem | Criticidade |
|---|---|---|---|
| 1 | Renovar a VPS (expira 14/01/2027 13:24 UTC, antes do fim do teste) | dono | Crítica |
| 2 | Guardar o `.env` fora da VPS; revogar a chave antiga | dono | Crítica |
| 3 | Instalar a cópia externa nova (`BACKUP_AUTONOMO.md`); ainda não testada contra a VPS real | dono autoriza | Alta |
| 4 | Autorizar o pacote complementar (sombras, `sombra.db`, configurações) | dono | Alta |
| 5 | Decidir destino do backup sem depender do PC (preços não verificados) | dono | Alta |
| 6 | Revisar a última correção do reenvio da Testnet (feita depois da terceira revisão) | revisor | Alta |
| 7 | Frontend: revisar o PR, decidir se vai à `main` e se publica no Lovable | dono | Alta |
| 8 | Mostrar o commit no rodapé; conferir telas autenticadas com conta real | técnico / dono | Média |
| 9 | Recusa antes do envio não alerta; `CLOSE` do conselho não confere venda perdida | técnico | Média |
| 10 | Decidir se a parada do sistema deve liquidar a Testnet | dono | Média |
| 11 | Localizar onde o SaveFlow roda (não está na VPS do Palácio) | dono | Média |

## Depende do fim do teste oficial (15/01/2027)
| # | Pendência |
|---|---|
| 12 | Implantar o backend (`PACOTE_IMPLANTACAO.md`): até lá a produção mantém os defeitos de parada e stop-loss |
| 13 | Construir o frontend da VPS a partir da `main` (só a tela, mas os campos novos dependem do backend novo) |
| 14 | Avaliar o teste oficial (com menos de 20 operações, o resultado é inconclusivo) e a sombra V3 |
| 15 | Ensaiar recuperação em servidor novo de verdade e medir o tempo |

## Limites conhecidos que não se resolvem com código
- Consulta e lista de negócios atrasadas ao mesmo tempo ainda permitem venda dupla na Testnet.
- Nenhuma estratégia aprovada e nenhum agente com contribuição comprovada. Dinheiro real não é autorizado nem recomendado.
