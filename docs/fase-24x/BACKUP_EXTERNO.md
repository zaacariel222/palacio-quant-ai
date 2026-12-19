# 24-X — Backup externo (sem contratar nada)

## O que já existe
| Item | Onde | Situação |
|---|---|---|
| Dump diário do PostgreSQL | `/opt/palacio-quant-ai/backups` (14 mais recentes) | funcionando (dumps de 17, 18 e 19/12) |
| Carteiras por conta e Testnet | `backups/contas/contas-*.tar.gz` | funcionando (17 e 18/12) |
| Pacote da pesquisa | volume `deploy_backups` | funcionando (19/12) |
| Prova semanal de restauração do banco | timer `palacio-teste-restauracao` | 1 prova em 17/12: cadeia íntegra |
| Cópia para o PC | `infra/puxar_backups.ps1` | testada na Fase 07; **sem agendamento nem pasta encontrados** neste PC |
| Backup do provedor | Hostinger | **nenhum** (lista vazia em 19/12) |

Tudo que existe está **na própria VPS**. Se ela expirar ou for perdida, perde-se tudo.

## 1. Diário: banco, carteiras e pesquisa (no PC do dono)
Use a versão do script desta branch (a anterior falha em checkout Windows).
```powershell
powershell -File infra\puxar_backups.ps1 -Servidor root@SEU_IP -Chave $HOME\.ssh\palacio_vps -Destino D:\PalacioBackups
```
O script confere o sha256 e grava `conferencia.jsonl` (evidência do critério T5). Cria uma pasta temporária em `/root`
no servidor e a remove no fim. Para agendar, use o Agendador de Tarefas do Windows (diário, com o PC ligado).

## 2. Semanal, e obrigatório antes de 14/01: o que o script NÃO copia
`.env` (inclui `PALACIO_CREDENCIAIS_CHAVE`, sem a qual as credenciais da Testnet não se decifram), fonte do frontend,
alterações locais, cron, unidades systemd, registros das sombras V3, B e do núcleo, integridade, laboratório,
exportações e imagens de retorno.

No **Git Bash** (não redirecione binário pelo PowerShell 5.1). Só lê o servidor:
```bash
ssh -i ~/.ssh/palacio_vps root@SEU_IP 'cd / && tar -czf - \
  opt/palacio-quant-ai/.env opt/palacio-quant-ai/infra opt/palacio-quant-ai/research/fase063/deploy/configs.json \
  opt/palacio-quant-ai/frontend-build etc/cron.d/palacio-* etc/systemd/system/palacio-* usr/local/bin/palacio-* \
  var/lib/palacio-fase24/v3 var/lib/palacio-v4 var/lib/palacio-24k var/lib/palacio-laboratorio \
  var/lib/palacio-estrategias var/lib/palacio-exportacoes var/lib/palacio-fase22' > palacio-completo-AAAAMMDD.tar.gz
gzip -t palacio-completo-AAAAMMDD.tar.gz && sha256sum palacio-completo-AAAAMMDD.tar.gz
```
Ordem de grandeza: até 2 GB antes da compressão. **O comando ainda não foi executado.**

## Cuidados
- O pacote contém segredos: guarde em disco cifrado (BitLocker) ou num arquivo 7-Zip com senha. Nunca no Git.
- Uma segunda cópia num disco externo ou pen drive que você já tenha cobre a perda do PC.
- Os registros das sombras são encadeados: copiar não altera nada, mas perdê-los invalida a confirmação prospectiva.
