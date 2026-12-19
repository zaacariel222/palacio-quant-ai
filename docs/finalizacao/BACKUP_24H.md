# Backup externo 24 horas, sem o PC do fundador (19/12/2026, somente simulação)

**Preparado, não instalado.** Nada foi contratado, transferido ou alterado na VPS (só leitura de tamanhos e nomes).
Arquivos: `infra/backup_externo_vps.sh` e `tests/test_backup_externo_vps.py`. Complementa a cópia para o PC
(`BACKUP_AUTONOMO.md`), que continua como segunda cópia.

## 1. Como funciona

```
VPS: fontes (só leitura) -> cópia temporária -> tar.gz -> gpg com a chave PÚBLICA -> destino externo
                                                         credencial só de gravação + retenção imutável
monitor externo <- aviso de início, sucesso e falha (e alarma se o aviso NÃO chegar)
```

| Requisito | Como |
|---|---|
| Cifragem no cliente | OpenPGP (o `gpg` 2.4.4 já está na VPS; `age` não está). A chave privada nunca vai à VPS; o script recusa rodar se receber uma |
| Bancos em uso | SQLite copiado pela API de backup, com `integrity_check`; o PostgreSQL usa o dump diário já existente |
| Integridade | `MANIFEST.sha256` dentro de cada pacote; índice externo com o sha256 de cada arquivo cifrado, enviado por último |
| Conjunto incompleto | índice marcado `incompleto` ou ausente: a restauração ignora |
| Fontes ausentes ou velhas | falha e alerta; o que existe ainda é enviado |
| Retomada | repete de 3 em 3 h; não refaz se houve envio completo há menos de 20 h; trava de processo morto é reaproveitada |
| Retenção | **o script não apaga nada**; a retenção é regra do balde |
| Segredos | `.env`, `*.env`, `*chave*`, `*.key`, `*.pem` ficam de fora, salvo `INCLUIR_SEGREDOS=1` (autorização do dono) |
| Alerta de falha | `ALERTA_CMD` e `HC_URL/fail` |
| Alerta de ausência | `HC_URL`: o monitor externo avisa se não houver sucesso em 26 h (cobre VPS desligada ou expirada) |

## 2. O que entra (tamanhos medidos na VPS em 19/12, antes da compressão)

| Grupo | Conteúdo | Tamanho | Frequência |
|---|---|---|---|
| `banco` | dump mais recente do PostgreSQL | ~2 MB | diária |
| `contas` | carteiras por conta e Testnet | ~32 kB | diária |
| `pesquisa` | pacote de preservação e manifesto | ~1 MB | diária |
| `sombras` | registros V3 e B, sombra do núcleo, códigos congelados | ~10 MB | diária |
| `historico` | estratégias, último export (11 MB), laboratório (37 MB), `sombra.db`, relatórios, integridade | ~60 MB | diária |
| `config` | units systemd, cron, scripts, compose, `infra/` (inclui Caddyfile), `configs.json`, `frontend-build` | ~20 MB | diária |
| `segredos` | `.env`, chaves em `/root`, scripts da Testnet | < 100 kB | só se autorizado |
| `mercado` | dados de mercado das sombras e da pesquisa, fase22 | ~1,4 GB | mensal, à parte |

**Estimativa, não medida:** 20 a 40 MB comprimidos por dia; 90 dias ficam entre 2 e 4 GB, mais até ~3 GB para duas
cópias de `mercado`. Deve caber em 10 GB, com pouca folga se a compressão for pior. Conferir após a primeira semana.

Fora: imagens Docker (reconstruir), modelos do Ollama (1,8 GB, baixáveis), Redis, Prometheus, certificados, SaveFlow.

## 3. Alternativas

Consulta às páginas oficiais em **19/12/2026**. Preços em moeda estrangeira, sem impostos nem IOF.

| Opção | Custo / capacidade | Proteção contra apagamento | Limitações |
|---|---|---|---|
| **Backblaze B2** (recomendado) | 10 GB grátis; depois US$ 6,95/TB/mês; transferência de saída grátis até 3x o armazenado | Object Lock sem custo extra; chave só com `writeFiles` | terceiro; exige `rclone` na VPS; chave só de gravação com `rclone` **NÃO TESTADA** |
| Cloudflare R2 | 10 GB-mês grátis; US$ 0,0185/GB (US$ 0,015 para assinaturas antigas até 15/03/2027); saída grátis | trava de balde contra apagar e sobrescrever | token só de gravação **NÃO VERIFICADO** |
| Oracle Object Storage | Always Free: 20 GB (conta só gratuita) e 50 mil requisições/mês | **NÃO VERIFICADA** | cadastro costuma pedir cartão (NÃO VERIFICADO); acima de 20 GB ao fim do teste, a Oracle apaga os objetos |
| Hetzner Storage Box BX11 | € 3,20/mês, 1 TB, 10 instantâneos; há taxa de instalação (valor não informado na página) | só instantâneos; a credencial SFTP pode apagar | exige ajuste para SFTP (via `rclone`) |
| AWS S3 | preço por GB **NÃO VERIFICADO**; contas novas têm créditos limitados no tempo | Object Lock (NÃO VERIFICADO nesta consulta) | configuração mais complexa |
| Backup do provedor (Hostinger) | semanal automático segundo o artigo de suporte; diário pago (preço **NÃO VERIFICADO**); até 4 cópias | nenhuma independência: mesma conta | a leitura registrada em 19/12 não mostrou backup: **conferir no painel** |
| Monitor Healthchecks.io | grátis: 20 verificações; pago a partir de US$ 20/mês | — | terceiro; recebe só o aviso, nunca dados |
| GitHub | — | — | **não usar** para dados ou segredos (repositório público) |

Fontes: backblaze.com/cloud-storage/pricing, backblaze.com/docs (application keys e Object Lock),
developers.cloudflare.com/r2 (pricing e bucket locks), docs.oracle.com (Always Free),
hetzner.com/storage/storage-box, healthchecks.io/pricing, hostinger.com/support/1583232.

**Custo esperado da recomendação: US$ 0** dentro de 10 GB; conta pode exigir forma de pagamento (NÃO VERIFICADO).

## 4. Retenção e controle de acesso

* Balde privado com Object Lock ligado **na criação**, retenção padrão de 30 dias. Começar em modo *governance*; só
  passar a *compliance* depois de uma restauração real (nesse modo ninguém desfaz, nem o dono).
* Regra de ciclo de vida do balde: apagar com 90 dias; manter à parte os conjuntos do fim do teste oficial (baixar e
  guardar). Se o envio parar, a regra de idade continua apagando: o alerta de ausência não pode ser ignorado.
* Chave da VPS: restrita ao balde, só `writeFiles`, sem ler, listar, apagar ou mudar retenção. Confirmar testando.
* Chave de leitura: outra, fora da VPS, usada só para restaurar. Conta com 2FA e códigos de recuperação guardados.
* Na VPS: `/etc/palacio-backup.conf`, `rclone.conf` e a URL do monitor com dono root e modo 600.
* Quem invadir a VPS vê os dados em claro que já estão nela, mas não apaga nem lê os backups enviados. Pode enviar
  lixo: por isso a restauração periódica.

## 5. Recuperação de credenciais, sem transferir nada agora

| Segredo | Onde guardar (ação do dono) | Se perder |
|---|---|---|
| `PALACIO_CREDENCIAIS_CHAVE` e `/root/palacio-credenciais.chave` | gerenciador de senhas, digitado ou copiado pelo próprio dono | credenciais da Testnet indecifráveis (recriar chaves na Testnet) |
| Resto do `.env` (18 variáveis) | idem, como nota segura | recriar senhas, token do Telegram, chave de IA |
| Chave SSH | gerar uma segunda chave e cadastrar no painel | acesso só pelo painel |
| Chave **privada** do backup e sua senha | gerenciador de senhas **e** um pen drive guardado em outro lugar | **todos os backups ficam ilegíveis** |
| Chave de leitura do balde, 2FA das contas | gerenciador de senhas | recuperar pela conta |

Alternativa automática (depois, com autorização): `INCLUIR_SEGREDOS=1` envia esses arquivos cifrados com a chave
pública. Risco: quem obtiver a chave privada e o balde obtém tudo. O passo manual acima é o recomendado primeiro.

## 6. Instalação (NÃO executada; exige autorização)

1. **No aparelho do dono**, gerar o par com senha e exportar só a pública:
   ```bash
   gpg --quick-gen-key "Backup Palacio" rsa4096 encr never
   gpg --armor --export "Backup Palacio" > palacio-backup-publica.asc
   gpg --armor --export-secret-keys "Backup Palacio" > palacio-backup-PRIVADA.asc   # guardar fora; apagar o arquivo
   ```
2. No provedor: balde, Object Lock, ciclo de vida, chave só de gravação. No monitor: duas verificações (envio:
   período 1 dia, tolerância 2 h; restauração: período 35 dias).
3. Na VPS: instalar `rclone` (pacote da distribuição), copiar o script e a chave pública para `/opt/palacio-backup/`
   (fora do repositório de produção, sem tocar em imagem ou contêiner).
4. `/etc/palacio-backup.conf` (600):
   ```bash
   DESTINO=rclone:palacio-b2:NOME-DO-BALDE/vps
   CHAVE_PUBLICA=/opt/palacio-backup/palacio-backup-publica.asc
   HC_URL=https://hc-ping.com/UUID
   PULAR_HORAS=20
   ```
   Para alerta no Telegram, `ALERTA_CMD` precisa de um pequeno invólucro sobre `infra/supervisao/enviar_telegram.py`
   (o `infra/alertas.sh --enviar` só registra em arquivo se `/root/palacio-alertas.env` não existir, e ele não apareceu
   na leitura). O aviso do monitor externo por e-mail já cobre falha e ausência sem isso.
5. `/etc/systemd/system/palacio-backup-externo.service` e `.timer`:
   ```ini
   [Service]
   Type=oneshot
   ExecStart=/usr/bin/bash /opt/palacio-backup/backup_externo_vps.sh
   Nice=15
   TimeoutStartSec=1h
   ```
   ```ini
   [Timer]
   OnCalendar=*-*-* 00/3:40:00
   Persistent=true
   [Install]
   WantedBy=timers.target
   ```
   Mensal (`mercado`): outra unit com `Environment=PALACIO_BKP_CONF=/etc/palacio-backup-mercado.conf`, e nesse arquivo
   `GRUPOS=mercado`, `PULAR_HORAS=0`, `ESTADO_DIR=/var/lib/palacio-backup-mercado`, sem `HC_URL` (ou com uma verificação
   própria de 31 dias). O grupo usa temporariamente ~3 GB de disco (há 77 GB livres).
6. Rodar uma vez, baixar com a chave de leitura e restaurar antes de confiar.

## 7. Teste periódico de restauração

Mensal, **fora da VPS** (só assim a chave privada não vai para ela); leva poucos minutos:

```bash
rclone copy palacio-leitura:NOME-DO-BALDE/vps ./baixado --max-age 2d
HC_URL_RESTAURO=https://hc-ping.com/UUID2 bash infra/backup_externo_vps.sh restaurar ./baixado ./restaurado
python infra/ensaio_restauracao.py --backups ./restaurado --trabalho PASTA_NOVA --pg-bin PASTA_BIN_PG17
```

O primeiro comando confere índice, decifra, confere cada arquivo e cada SQLite; o segundo restaura o PostgreSQL
(exige binários 17). Se não for feito em 35 dias, o monitor avisa. Apagar `restaurado` ao fim.
É a única tarefa que continua exigindo uma pessoa. A prova semanal do dump na VPS (`palacio-teste-restauracao`) segue.

## 8. Testado e não testado

`tests/test_backup_externo_vps.py` (7 casos, destino em pasta, chave descartável; passou neste PC com o `gpg` do Git
para Windows; roda no CI Linux, sem pulo): cifragem, restauração, SQLite com WAL, segredos excluídos e incluídos,
fonte velha ou ausente, destino quebrado, processo morto, arquivo cifrado alterado, chave privada recusada.

**Não testado:** `rclone` e qualquer provedor real, chave só de gravação, monitor externo, systemd, execução na VPS
e consumo de CPU e disco nela. `rclone` confere o hash no envio, mas o script não relê o remoto. Arquivos que mudam
durante a cópia (logs) entram como estavam no instante da leitura.
