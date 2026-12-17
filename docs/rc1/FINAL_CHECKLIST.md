# Checklist final — Projeto S (RC 1.0, 17/12/2026)

## Três estados formalmente separados
| Estado | Significado | Situação |
|---|---|---|
| **A — Produto tecnicamente concluído** | O software funciona, é seguro, monitorado, auditável e recuperável | **Em fechamento:** itens A1–A12 abaixo |
| **B — Estratégia financeiramente validada** | Existe vantagem estatística comprovada depois dos custos, em dados novos | **Não atingido.** Nenhuma estratégia passou. |
| **C — Operação real autorizada** | Dinheiro real com autorização escrita do dono | **Não autorizado.** Dinheiro real desativado. |

**O estado A não autoriza B nem C.** B não autoriza C automaticamente. Nenhuma ordem com dinheiro real será executada sem B, sem os critérios de C e sem autorização explícita.

## A — Produto tecnicamente concluído
| # | Item | Classe | Situação | Evidência |
|---|---|---|---|---|
| A1 | Núcleo operacional (6 módulos) | indispensável | ✅ pronto na branch; ⏳ em sombra por 30 dias | `src/palacio/nucleo`; `SHADOW_CORE_COMPARISON.md` |
| A2 | Gestão de risco (motor independente, limites do dono) | indispensável | ✅ em produção, sem alteração | `config/risk_limits.yaml`; testes |
| A3 | Gestão de capital (tamanho de posição, sem acumular, sem vender a descoberto) | indispensável | ✅ | `nucleo/carteira.py`; testes da 24-J |
| A4 | Carteira simulada com reconciliação | indispensável | ✅ produção; o núcleo reconcilia a cada ciclo | testes de divergência contábil |
| A5 | Histórico de operações e dossiê | indispensável | ✅ em produção | `/api/ordens`, `/api/historico` |
| A6 | Monitoramento e alertas | indispensável | ✅ instalado em 17/12 (Telegram testado) | `infra/supervisao` |
| A7 | Auditoria encadeada e verificação diária | indispensável | ✅ | `palacio-integridade` |
| A8 | Controle administrativo (login, sessões, limites só do dono) | indispensável | ✅ em produção | `OPERATIONS_MANUAL.md` §5 |
| A9 | Botão de emergência | indispensável | ✅ em produção (Central e linha de comando) | `OPERATIONS_MANUAL.md` §4 |
| A10 | Backup e restauração provada | indispensável | ✅ restauração testada; prova semanal | `infra/rc1/testar_restauracao.sh` |
| A11 | Manual de operação, atualização e rollback | indispensável | ✅ | `OPERATIONS_MANUAL.md`, `ROLLBACK_PLAN.md` |
| A12 | Correções da 24-J e núcleo **publicados** na produção | indispensável | ⏳ **só após 15/01/2027, com autorização** | `ROLLBACK_PLAN.md` §2 |
| A13 | Chave Anthropic exposta fora de uso | indispensável (P0) | ✅ a produção usa chave nova (confirmado pelo dono em 17/12); a chave exposta foi removida do histórico da VPS; ⏳ o dono confirma a revogação da antiga no console | `SECURITY_AUDIT.md` §1 |
| A14 | Renovar a VPS antes de 14/01/2027 (dono) | indispensável | ⏳ dono; a supervisão avisa | — |
| A15 | Segredos por serviço (mínimo privilégio) | indispensável | ⏳ após o teste | `SECURITY_AUDIT.md` S2 |
| A16 | Recifrar o cofre da Testnet com uma chave mestra nova | indispensável | ⏳ após o teste | `SECURITY_AUDIT.md` S3 |
| A17 | Desligar a execução automática da Testnet no fim da janela | indispensável | ⏳ 15/01/2027, salvo confirmação do dono | regra permanente |
| A18 | Central mostrando os 6 módulos | opcional | — | sem ganho mensurável |
| A19 | Resumo diário em texto feito pela IA | opcional | — | só dentro do orçamento |
| A20 | Novos agentes, ajustes estéticos, V5, novas estratégias sobre dados já examinados, mais chamadas de IA | **desnecessária** | ❌ não fazer | diretivas 24-I, 24-J e 24-K |

**Estado A será declarado concluído quando:** A12 a A17 estiverem feitos e a sombra terminar com 0 defeitos de implementação.

## B — Estratégia financeiramente validada (critérios do PLANO_FASE_25 §6, itens 1 a 3)
| Critério | Situação em 17/12 |
|---|---|
| Aprovada por todos os critérios pré-registrados em confirmação prospectiva independente: ≥ 180 dias, ≥ 30 operações, Sharpe líquido > 1, queda ≤ 25%, profit factor > 1,3, p < 0,05 corrigido, superior ao BTC ajustado ao risco | ❌ Nenhuma. A estratégia de produção, em 21 meses de histórico, teve **−7,44%**, profit factor líquido de 0,69 e perdeu **até antes dos custos** (−US$ 135,58). V4 reprovado. B reprovada. V3 começa a confirmar em 04/01. |
| ≥ 90 dias na Arena, sem divergência entre a sombra e a produção | ❌ Ainda não começou |
| Teste oficial concluído sem falhas técnicas abertas | ⏳ Até 15/01/2027 |

## C — Operação real (PLANO_FASE_25 §6, itens 4 a 6), só depois de B
| Critério | Situação |
|---|---|
| Chave exposta rotacionada e confirmada; credenciais da corretora só com permissão de negociação, **sem saque**, restritas por IP; MFA | ⏳ / ❌ |
| Capital inicial pequeno, definido pelo dono, com limite de perda que desliga a operação automaticamente | ❌ não definido |
| Autorização explícita e por escrito do dono, depois de ler o relatório de riscos | ❌ não dada |

**Conclusão em 17/12/2026:** o produto está perto do estado A. Os estados B e C não estão atingidos, e **operação real não é recomendada.**
