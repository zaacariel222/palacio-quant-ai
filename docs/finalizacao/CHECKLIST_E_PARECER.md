# Checklist definitivo e parecer (19/12/2026)

Plataforma de **simulação**. Nada desta rodada foi implantado. Produção do backend = commit `82f58e3`.
Frontend no ar, inferido pelos textos do código público: Lovable = `main` (`be4afcf`); VPS = `b6d9d48`, 9 commits à frente. O build não informa o commit.

Legenda: **S** sim · **N** não · **P** parcial · **NV** não verificado. "Publicada" e "Produção" referem-se à **versão corrigida**, quando há correção.
"Auditada" = passou por revisor separado (subagente do mesmo modelo de IA: independente de contexto, não de natureza).

## Operação e segurança
| Funcionalidade | Implem. | Testada | Auditada | Publicada | Em produção | Pendência | Criticidade |
|---|---|---|---|---|---|---|---|
| Parada pela API (carteira do sistema) | S | S | S | S | S (lido no código; não acionada) | só se retoma no servidor | — |
| Botão "Parar sistema" do topo | S | S | S | **N** | **N: só para o navegador** | publicar o frontend | **Crítica** |
| Parada nas carteiras de conta e Testnet | S | S | S | N | **N** | publicar o backend após o teste | **Crítica** |
| Liquidação da Testnet pela parada do sistema | N | S | S | N | N | decisão do dono (contrato define por conta) | Alta |
| Stop-loss do sistema | S | S | S | S | P | roda pelo trabalhador | — |
| Stop-loss de contas e Testnet (reenvio, isolamento) | S | S | S (M1/M2 corrigidos depois, **sem nova revisão**) | N | **N** | publicar | **Alta** |
| Permissões por rota | S | S | S | S (chat pago sem 2FA: N) | S | publicar a exigência de 2FA no chat | Média |
| Motor de risco independente | S | S | S | S | S | nenhuma; não foi alterado | — |

## Telas
| Funcionalidade | Implem. | Testada | Auditada | Publicada | Em produção | Pendência | Criticidade |
|---|---|---|---|---|---|---|---|
| Estado do sistema (sem afirmar dado velho; celular) | S | S | S (G1 corrigido depois, sem nova revisão) | N | N | publicar; conferir telas em computador | Alta |
| Carteira parada ≠ sistema parado | S | S | achado do revisor | N | N | publicar | Alta |
| Aviso do que a parada não alcança | S | S (parcial) | achado do revisor | N | N | — | Alta |
| Ordens executadas x rejeitadas | S | S | S | N | N | publicar | Média |
| Login, telas autenticadas com conta real | S | **NV** | NV | S | NV | teste do dono | Alta |
| Demais itens de tela | ver `FRONTEND.md` | | | | | | Baixa/Média |

## Recuperação
| Funcionalidade | Implem. | Testada | Auditada | Publicada | Em produção | Pendência | Criticidade |
|---|---|---|---|---|---|---|---|
| Backup diário na VPS | S | S | P | S | S | — | — |
| Cópia para o PC (16:00) | S | S | P | S | **P**: hoje e 17/12 pararam depois do banco | investigar; avisar quando falhar | **Alta** |
| `.env` (inclui chave que cifra credenciais) fora da VPS | N | N | — | — | N | dono guardar | **Crítica** |
| Registros das sombras fora da VPS | N | N | — | — | N | autorizar pacote complementar | Alta |
| Restauração de banco e carteiras | S | S (no PC) | P (ensaio com dump real não repetido) | N | — | o PC só restaura o banco com binários do PostgreSQL 17 | Alta |
| Recuperação em servidor novo | P | N | NV | — | — | estimada em 1–2 h, não medida | Alta |
| Continuidade do servidor | — | — | — | — | — | **VPS expira 14/01/2027 13:24 UTC** | **Crítica** |

## Prontidão
| Dimensão | Parecer |
|---|---|
| **Técnica** | Correções prontas em branches, **não publicadas**. Não pronta. |
| **Operacional** | **Não pronta**: VPS expirando, `.env` só na VPS, botão de parada inoperante no ar. |
| **Cognitiva** | Não demonstrada: nenhum dos 24 agentes com contribuição comprovada; aprendizado não provado; piloto A/E aguarda execução. |
| **Financeira** | **Não pronta**: nenhuma estratégia aprovada. Dinheiro real não é autorizado nem recomendado. |

**A plataforma não está pronta para ser declarada concluída.**

## Decisões e ações do fundador, em ordem
1. Renovar a VPS.
2. Guardar o `.env` fora da VPS e revogar a chave antiga.
3. Decidir a publicação do frontend. Levar `claude/integracao-parada` à `main` publica no Lovable as Fases 15 a 24 inteiras, não só a correção; o site da VPS exige implantação à parte.
4. Depois do fim do teste oficial (15/01), autorizar a publicação do backend.
5. Autorizar o pacote complementar de backup (contém segredos).
6. Decidir se a parada do sistema deve liquidar a Testnet.

Detalhes: `FRONTEND.md`, `PARADA_E_BACKEND.md`, `RECUPERACAO.md`, `REVISAO.md`.
Correções a documentos anteriores: a cópia externa **existe** (o item O2 de `docs/fase-24x/DEFEITOS_EM_PRODUCAO.md` e `BACKUP_EXTERNO.md` diziam que não); `REVISAO.md` descreve o estado **antes** das correções de G1, M1, M2 e M3.
