# Manual de operação — Palácio Quant AI (RC 1.0)

> Somente simulação. Dinheiro real **desativado**. Este manual não autoriza nenhuma operação real.
> Comandos marcados com 🔒 alteram o sistema e só devem ser usados pelo dono, ou com autorização dele.

## 1. Mapa do sistema
| Parte | Onde fica | Função |
|---|---|---|
| Produção | `/opt/palacio-quant-ai` (commit 82f58e3), contêineres `palacio-quant-ai-*` | API, trabalhador (reunião por hora), bot do Telegram, frontend, Postgres, Redis, proxy, backups |
| Teste oficial | 16/12/2026 a 15/01/2027 | Avaliação não antes de 15/01; com menos de 20 operações, o resultado é inconclusivo |
| Sombra V3 | timer `palacio-v3-sombra` (00:20 UTC) | Pesquisa congelada; confirmação a partir de 04/01 |
| Observação B | timer `palacio-v4-sombra-b` (02:10 UTC) | Só descritiva; a hipótese B segue reprovada |
| Integridade | timer `palacio-integridade` (04:30 UTC) | Cadeia de auditoria, custos de IA, registros, códigos congelados e dados |
| Sombra do núcleo | timers `palacio-sombra-nucleo` (de hora em hora, :07) e `palacio-comparar-nucleo` (05:00 UTC) | Ver `SHADOW_CORE_COMPARISON.md` |
| Supervisão | timer `palacio-supervisao` (a cada 5 min) | Alertas no Telegram |
| Monitor antigo | cron `alertas.sh` (a cada 5 min) | Saúde da API, dos contêineres, das reuniões, do disco, da memória e dos backups |
| Teste de restauração | timer `palacio-teste-restauracao` (domingo, 06:00 UTC) | Prova que o backup restaura |

## 2. Rotina diária (5 minutos, só leitura)
1. **Telegram:** sem alerta novo, está tudo normal. Cada alerta chega uma vez, e a resolução chega como "✅ Resolvido".
2. **Central** (painel): reuniões da última hora, carteira simulada, custos de IA (≤ US$ 0,50 por dia; ≤ US$ 5 por mês).
3. Se quiser conferir na VPS:
   ```bash
   cat /var/lib/palacio-24k/supervisao/estado.json
   ls -1 /var/lib/palacio-v4/integridade/ | tail -2
   cat /var/lib/palacio-24k/sombra_nucleo/comparacao/ultimo.json | head -30
   systemctl list-timers --no-pager | grep palacio
   ```

## 3. O que cada alerta significa e o que fazer
| Alerta | Primeiro passo (só leitura) | Ação (🔒) |
|---|---|---|
| FALHA de integridade | Abrir o JSON do dia em `/var/lib/palacio-v4/integridade` e ver qual verificação falhou | Não corrigir dados à mão. Registrar o incidente e decidir com o dono. |
| Dados atrasados | `docker logs --tail 50 palacio-quant-ai-worker-1` | Se a Binance estiver fora, esperar: o sistema fica em WAIT sozinho |
| Rotina ou contêiner com falha | `systemctl status <unidade>` ou `docker ps` | `systemctl restart <unidade>` ou `docker compose up -d <serviço>` |
| Possível ordem duplicada | Consultar a tabela `fills` pela `decision_id` | 🔒 Parada de emergência e investigar |
| Divergência contábil | Evento `reconciliation_failed` na auditoria; o sistema já se para sozinho | 🔒 Investigar antes de retomar |
| Parada de emergência ATIVA | Ver o motivo na auditoria | 🔒 Retomar só depois de entender a causa |
| Exposição acima do limite | Carteira na Central | O motor de risco já impede novas entradas. 🔒 Parada se persistir. |
| Custo de IA a 80% | Central, aba de custos | Nada: o limite corta as chamadas sozinho. Não aumentar o limite. |
| Sombra do núcleo com falha ou defeito | `tail -1 /var/lib/palacio-24k/sombra_nucleo/estado/registro.jsonl` | Registrar. A produção não é afetada. |
| VPS vence em N dias | Painel da Hostinger | Dono renova. Depois, atualizar `VPS_VENCE` em `supervisao.py`. |

## 4. Botão de emergência
- **Central:** botão "Parada de emergência" (`POST /api/parada-emergencia`). Para entradas novas, sobrevive a reinícios e fica registrado na auditoria.
- **Pela VPS:** 🔒 `cd /opt/palacio-quant-ai && docker compose exec worker python -m palacio halt`
- **Retomar:** 🔒 botão "Retomar" na Central, ou `docker compose exec worker python -m palacio resume`
- O **Telegram não para nem retoma** nada (regra permanente).

## 5. Controle administrativo
- Login na Central com a conta do dono. Sessões listadas em `/api/auth/sessions`, com revogação.
- Limites de risco: `config/risk_limits.yaml`. **Os agentes não conseguem alterá-los.** Não aumentar limites (regra permanente).
- Orçamento de IA: US$ 0,50 por dia e US$ 5 por mês. Não aumentar.
- Execução automática na Testnet: ligada só durante a janela de 30 dias. **Desligar ao fim**, salvo confirmação do dono.

## 6. Backups e restauração
- **Banco:** o contêiner `palacio-quant-ai-backup-1` grava `pg_dump` periódicos em `/opt/palacio-quant-ai/backups` (só root). O `alertas.sh` avisa se o backup tiver mais de 26 h.
- **Contas da Testnet:** `backups/contas/` (cifrado).
- **Prova semanal:** `testar_restauracao.sh` restaura o dump mais recente num Postgres descartável e sem rede, e confere tabelas e a cadeia de auditoria. Última prova (17/12): 412 registros de auditoria, cadeia íntegra, restauração em cerca de 1 s.
- **Cópia fora da VPS:** `infra/puxar_backups.ps1` (no PC do dono).
- **Restaurar na produção** (🔒, substitui os dados atuais): `sh infra/restore.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump`

## 7. Histórico de operações e auditoria
- Ordens e execuções: Central (`/api/ordens`, `/api/execucoes`, `/api/historico`).
- Reuniões e decisões, com dossiê: `/api/meetings` e `/api/decisions/{id}/dossie`.
- Trilha encadeada: tabela `audit`. A verificação diária recalcula toda a cadeia desde 16/12.

## 8. Atualização (depois do teste, com autorização)
Ver `ROLLBACK_PLAN.md`, seção 2: branch → testes → imagem com tag nova → manter a imagem anterior → subir → verificar → acompanhar 24 h.

## 9. O que nunca fazer
Ligar dinheiro real; colar chaves no terminal; aumentar limites ou orçamento; alterar o V3, a B ou o código congelado da sombra durante a janela; dar merge na `main` sem autorização; force-push; apagar backups.
