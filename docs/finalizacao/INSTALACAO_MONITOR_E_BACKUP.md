# Vigia externo e backup fora do servidor: instalação e desinstalação (20/12/2026)

**Nada disto foi executado.** Não exige implantar o código novo nem tocar na imagem, nos contêineres ou no banco da
produção. Os passos de instalação estão em `MONITORAMENTO.md` §4 e `BACKUP_24H.md` §6; aqui ficam as autorizações,
os custos e como desfazer.

## Autorizações que faltam

| # | Autorização | Quem faz | Custo |
|---|---|---|---|
| A1 | Criar conta no Healthchecks.io (terceiro recebe só o aviso de vida) | dono | US$ 0 (plano gratuito: 20 verificações) |
| A2 | Instalar `batimento.py` e o timer na VPS | executor, com "sim" do dono | US$ 0 |
| A3 | Criar conta no Backblaze B2 (terceiro recebe os backups **cifrados**) | dono | US$ 0 até 10 GB; acima, US$ 6,95/TB/mês. Se a conta exige cartão: **NÃO VERIFICADO** |
| A4 | Gerar o par de chaves do backup e guardar a privada | dono, no próprio aparelho | US$ 0 |
| A5 | Instalar `rclone`, o script e o timer de backup na VPS | executor, com "sim" do dono | US$ 0 |
| A6 | Incluir `.env` e chaves no backup (opcional; padrão: não) | dono | US$ 0 |

Preços consultados em 19/12/2026 nas páginas oficiais, sem impostos nem IOF. Valor em reais: **NÃO VERIFICADO**.
Não depende de A1-A6: renovar a VPS (compra do dono, até 10/01/2027).

## Antes de instalar

1. Anotar `docker compose ps` e `systemctl list-timers` (estado de partida).
2. Confirmar espaço livre e que `/opt/palacio-monitor` e `/opt/palacio-backup` não existem.

## Desfazer o vigia

```bash
systemctl disable --now palacio-batimento.timer
rm /etc/systemd/system/palacio-batimento.service /etc/systemd/system/palacio-batimento.timer
rm /etc/palacio-batimento.conf
rm -r /opt/palacio-monitor
systemctl daemon-reload
```
Depois, no painel do Healthchecks.io, pausar ou apagar as 4 verificações (senão chega alarme de ausência).

## Desfazer o backup

```bash
systemctl disable --now palacio-backup-externo.timer
rm /etc/systemd/system/palacio-backup-externo.service /etc/systemd/system/palacio-backup-externo.timer
rm /etc/palacio-backup.conf
rm -r /opt/palacio-backup /var/lib/palacio-backup
systemctl daemon-reload
```
Se `rclone` foi instalado só para isto: `apt-get remove rclone` e apagar o `rclone.conf`. Revogar a chave de gravação
no provedor. **Os arquivos já enviados não são apagados** (com Object Lock não podem ser antes de 30 dias) e a chave
privada continua necessária para lê-los: não a descarte. Se instalou o backup mensal, repetir para a unit dele.

## Conferência depois de desfazer

Comparar com o estado de partida: os mesmos contêineres saudáveis e os mesmos timers.
