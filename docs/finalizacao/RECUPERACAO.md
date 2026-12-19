> **Correção (19/12):** o ensaio de `PERDA_TOTAL.md` restaurou o dump do PostgreSQL 17 neste PC com um leitor próprio (contorno de ensaio, não substitui o `pg_restore` 17).

# Finalização — Recuperação de desastres (19/12/2026, somente simulação)

VPS lida em modo somente leitura. Nada foi alterado, reiniciado ou transferido da VPS para este PC.

## 1. Correção do que os documentos 24-X diziam

A cópia externa diária **existe**. `BACKUP_EXTERNO.md` e o item O2 de `DEFEITOS_EM_PRODUCAO.md` afirmam que não há
agendamento nem pasta neste PC; há: tarefa do Windows **"Palacio - copia dos backups"** (diária, 16:00 local), script
`%USERPROFILE%\Palacio-backups\copiar-backups.ps1` (fora do repositório) e pasta de destino `%USERPROFILE%\Palacio-backups`.
Ela é distinta de `infra/puxar_backups.ps1`, que não está agendado. Continua verdadeiro: não há backup do provedor
segundo a leitura registrada em 19/12 (API da Hostinger; não repetida aqui), e a cópia externa é **parcial**.

## 2. Auditoria dos backups

| Backup | Na VPS | No PC | Tamanho (mais recente) | Frequência / retenção |
|---|---|---|---|---|
| Dump PostgreSQL | 8 arquivos, 14 a 19/12 | os 8 | 2,0 MB (19/12 14:19 UTC) | diária / 14 na VPS, 30 dias no PC |
| Carteiras por conta e Testnet | 7, de 14 a 19/12 | 6 (**falta o de 19/12**) | 32 kB | diária / 14 |
| Preservação da pesquisa (+ manifesto) | 7 pares | 6 pares (**falta 19/12**) | 0,9 MB | diária |

* **Checksums:** o sha256 de todos os arquivos presentes no PC é idêntico ao calculado na VPS em 19/12.
* **Execuções interrompidas:** em 17/12 e 19/12 o registro `copia.log` para depois do banco, sem a linha `fim`
  (em 19/12 o código foi `0xC000013A`, processo encerrado; **causa não determinada**). O que faltou em 17/12 chegou em
  18/12; o de 19/12 deve chegar na execução de 20/12, se ela terminar.
* A tarefa só roda com o usuário conectado, não acorda o PC e não avisa quando falha.
* A limpeza do PC apaga por idade (30 dias): se a VPS continuar no ar mas parar de gerar backups, as cópias antigas
  acabam apagadas. Se a VPS sumir, a listagem falha e a limpeza não roda.
* Prova semanal na VPS (`palacio-teste-restauracao`): uma execução, 17/12, 1 s de restauração, cadeia íntegra.

### O que NÃO é copiado para fora da VPS

| Item | Onde está | Consequência da perda |
|---|---|---|
| `.env` (600, 18 variáveis, inclui `PALACIO_CREDENCIAIS_CHAVE`) | só na VPS (nenhuma cópia encontrada neste PC) | credenciais da Testnet indecifráveis; chaves e senhas a recriar |
| Cadeia prospectiva: sombra V3 (`v3/sombra/registro`, 8 kB), sombra B (8 kB), sombra do núcleo (~8 MB) | `/var/lib/palacio-*` | **irrecuperável**; invalida a confirmação prospectiva |
| Código das sombras e rotinas (`/var/lib/palacio-*/codigo*`), units systemd, cron, `/usr/local/bin/palacio-*` | VPS | parte está no Git; o instalado não foi comparado |
| Alterações locais (`Caddyfile`, `docker-compose.frontend.yml`, `configs.json`) e `frontend-build` (17 MB) | VPS | refazer à mão |
| Volume `palacio-data` fora de `contas/`: `sombra.db`, `relatorios_manha/` | VPS | histórico perdido |
| Laboratório (70 MB), estratégias, exportações, fase22 | `/var/lib` | pesquisa perdida |
| Imagens de retorno (293 MB) | `/var/lib/palacio-24k/rollback` | reconstruir a partir do Git |
| Dados de mercado das sombras e da pesquisa (~1,3 GB) | `/var/lib` | em princípio baixáveis de novo; o instantâneo exato não |
| Volume do SaveFlow | VPS | outro produto, sem cópia vista aqui |

Regeneráveis, sem necessidade de cópia: certificados do Caddy, Prometheus, modelos do Ollama, Redis, imagens base.
A **cadeia do teste oficial** está na tabela `audit` do Postgres e nas carteiras, ambas copiadas (com atraso de até ~1 dia).

## 3. Ensaio de restauração neste PC

Script: `infra/ensaio_restauracao.py` (teste: `tests/test_ensaio_restauracao.py`). Cria uma pasta nova, um Postgres
descartável em `127.0.0.1` numa porta livre com senha aleatória, restaura, confere e apaga só essa pasta.

**Achado:** o dump é do PostgreSQL 17 (formato 1.16) e o `pg_restore` 16.2 disponível aqui (`pgserver`) responde
`unsupported version (1.16)`. **Este PC sozinho não restaura o banco.** Para este ensaio, o dump **local** foi convertido
em SQL pelo `pg_restore` 17 do contêiner de produção (entrada e saída pelo SSH, sem conexão ao banco e sem gravar no
servidor) e aplicado no Postgres 16 local, retirando apenas as linhas `\restrict` e `SET transaction_timeout`.
Num desastre real a VPS não existe: é preciso o Postgres 17 (a imagem `postgres:17-alpine` do servidor novo serve).
Ter os binários 17 neste PC exige um download, que depende de autorização.

Resultado (dump de 19/12, carteiras e pesquisa de 18/12): **aprovado**.

| Verificação | Resultado |
|---|---|
| Banco: restauração com `ON_ERROR_STOP`, transação única | sem erro |
| Banco: contagens | 20 tabelas; `audit` 683, `events` 16.358, `memory` 5.055, `predictions` 242, `candles` 838, `orders` 0, `fills` 0 |
| Banco: cadeia de auditoria (`Store.verify_audit`) | íntegra |
| Carteiras: 4 (contas e Testnet), `integrity_check` e manifesto | 4 íntegras, 4 cadeias íntegras |
| Pesquisa: 18 arquivos contra `MANIFEST.json`, 2 SQLite | 0 divergentes, 2 íntegros |

`pg_restore --list` **não** foi verificado aqui pelo motivo acima (o `backup.sh` o executa na VPS antes de aceitar cada dump).
`verify_audit` não detecta corte no final da trilha.

### Tempos medidos

| Passo | Tempo |
|---|---|
| Converter o dump (ida e volta pela rede; só neste ensaio) | 63,5 s |
| Carteiras / pesquisa | 0,7 s / 0,2 s |
| `initdb` / partida | 5,7 s / 0,5 s |
| Restaurar o banco | 1,6 s |
| Contagens / cadeia | 2,1 s / 0,6 s |
| Ensaio completo (sem a conversão) | 14,9 s |

### Recuperação num servidor novo (**estimativa, não medida**)

| Passo | Estimativa |
|---|---|
| Decidir e contratar (dono) | indeterminado |
| Sistema, Docker, firewall | 15–30 min |
| Clonar, enviar cópias e `.env` | 5–15 min |
| Construir imagens | 5–20 min |
| Restaurar banco e carteiras | 5–10 min (os dados em si levam segundos) |
| systemd, cron, sombras | 20–40 min, sem roteiro ensaiado |
| DNS e conferências | 15 min a algumas horas |
| **Total ativo** | **1 a 2 horas**, somente com `.env` e o pacote da §4 em mãos; sem eles, um dia ou mais e perda definitiva |

Perda de dados no pior caso: cerca de **29 h** no banco (dump 14:19 UTC, cópia 19:00 UTC), mais enquanto o PC estiver
desligado. Antes de `§B` do roteiro 24-X, conferir o dono dos arquivos (o app escreve como UID 1000).
`infra/restore.sh` chama `docker compose` sem os `-f` de produção e não para o `telegram`: parar antes, como diz o roteiro.

## 4. Segunda cópia e o que falta copiar, sem contratar nada e sem terceiros

Situação: o PC tem só o disco C: (~340 GB livres); o Windows indica BitLocker ativado (não confirmado como
administrador). Nenhum disco externo foi visto.

Possível sem gasto: (a) o próprio PC, incluindo o que falta; (b) um pen drive ou disco que o dono já tenha;
(c) Git só para código, nunca para dados ou segredos.

Pacote complementar **preparado e não executado** (transfere segredos da VPS: exige autorização do dono). No Git Bash:

```bash
ssh -i ~/.ssh/palacio_vps root@SEU_IP 'cd / && V=var/lib/docker/volumes/palacio-quant-ai_palacio-data/_data; tar -czf - \
  opt/palacio-quant-ai/.env opt/palacio-quant-ai/infra opt/palacio-quant-ai/research/fase063/deploy/configs.json \
  opt/palacio-quant-ai/frontend-build etc/cron.d/palacio-* etc/systemd/system/palacio-* usr/local/bin/palacio-* \
  var/lib/palacio-fase24/v3/sombra/registro var/lib/palacio-fase24/v3/sombra/execucoes.log var/lib/palacio-fase24/codigo \
  var/lib/palacio-v4/sombra_b/registro var/lib/palacio-v4/sombra_b/execucoes.log var/lib/palacio-v4/codigo* \
  var/lib/palacio-24k/sombra_nucleo var/lib/palacio-24k/codigo var/lib/palacio-estrategias var/lib/palacio-exportacoes \
  $V/sombra.db* $V/relatorios_manha' > ~/Palacio-backups/complementar-$(date -u +%Y%m%d).tar.gz
gzip -t ~/Palacio-backups/complementar-*.tar.gz && sha256sum ~/Palacio-backups/complementar-*.tar.gz
```

* O arquivo contém segredos: manter só em disco cifrado; no pen drive, dentro de um 7-Zip com senha.
* `sombra.db` está em uso: a cópia por `tar` pode pegar uma escrita pela metade; conferir com `integrity_check`.
* Repetir pelo menos semanalmente, e uma última vez antes de **14/01/2027**.

Ajustes sugeridos à tarefa existente (não aplicados): registrar e avisar falha; repetir quando interrompida; rodar
também sem usuário conectado; limpar por quantidade em vez de idade.

## 5. Pontos únicos de falha

| Ponto | Efeito | Mitigação sem gasto |
|---|---|---|
| Uma única VPS, `non_renewing`, expira em 14/01/2027 (leitura registrada em 19/12) | tudo para, antes do fim do teste | decisão do dono; pacote final antes da data |
| `.env` / `PALACIO_CREDENCIAIS_CHAVE` só na VPS | credenciais da Testnet perdidas | guardar no gerenciador de senhas do dono |
| Cadeias das sombras só na VPS | evidência prospectiva perdida | pacote da §4 (são poucos MB) |
| Um único destino externo (este PC, um disco) | perda simultânea com a VPS = perda total | pen drive ou disco já existente |
| Chave SSH só neste PC | sem acesso ou cópia se o PC se perder | painel do provedor; segunda chave do dono |
| Tarefa depende do PC ligado e do usuário conectado | cópia atrasa sem aviso | conferir `copia.log` |
| Supabase (login) externo, sem exportação vista | usuários e vínculo com as carteiras | exportar usuários (decisão do dono; dados pessoais) |
| Conta Hostinger, domínio/DNS, GitHub, bot do Telegram, chave de IA | dependência de uma conta cada | 2FA e códigos de recuperação guardados pelo dono |
| Restauração exige Postgres 17 | ensaio não roda sozinho no PC | autorizar os binários 17 ou ensaiar na VPS (timer semanal) |
| SaveFlow na mesma VPS e no mesmo Caddy | restauração do Palácio depende do bloco do outro produto | remover o bloco no servidor novo |

## 6. Como repetir o ensaio

```bash
python infra/ensaio_restauracao.py --backups ~/Palacio-backups --trabalho PASTA_NOVA --pg-bin PASTA_BIN_PG17
```
Requer `psycopg`. Sem binários 17, use `--sql` com o dump convertido (e apague o `.sql` depois: ele contém dados).
