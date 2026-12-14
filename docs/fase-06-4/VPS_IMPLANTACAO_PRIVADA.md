# Implantação privada no VPS — passos 1 a 5 executados (14/12/2026)

Autorizada pelo proprietário: passos 1–5 do `DEPLOY_VPS.md` e os testes privados.

**Fora desta etapa:** DNS, publicação, serviços pagos, APIs pagas, dinheiro real, redução de limites de risco, exclusão de histórico e reinstalação.

**SOMENTE SIMULAÇÃO.** `/health` responde `{"status":"ok","mode":"simulacao","real_money":false}`.

IP, hostname, chaves e senhas ficam fora deste repositório público. As credenciais estão só no servidor (`.env` com permissão 600; senha do PostgreSQL gerada lá).

## Commit implantado

| Pilha | Commit | Branch | CI completo |
|---|---|---|---|
| Principal: api, worker, postgres, redis, backup, backup-contas, prometheus | `0503b32` | `claude/correcoes-beta-064` (também em `research/fase-06-4-correcoes` para o CI rodar) | Run **49306761095**: `test` (com PostgreSQL e Redis), `docker` e `pesquisa-docker`, todos verdes |
| Pesquisa: trabalhador, backup, vigia | `0503b32` | idem | idem |

A `main` não foi alterada.

## Passo 1 — segurança

**SSH**
- Antes de desligar a senha, a chave foi validada em conexões separadas. Logo depois, uma conexão nova por chave confirmou o acesso, e o login por senha foi recusado (`Permission denied (publickey)`).
- Configuração: `PermitRootLogin prohibit-password`, `PasswordAuthentication no` e `KbdInteractiveAuthentication no`, em `/etc/ssh/sshd_config.d/00-palacio.conf`.

**Firewall e atualizações**
- `ufw` ativo: entrada negada por padrão; só 22, 80 e 443 liberadas.
- Portas efetivamente abertas: só a 22. API (8000) e Prometheus (9090) escutam em 127.0.0.1; PostgreSQL e Redis não têm porta publicada.
- 9 pacotes atualizados; nenhum reinício pendente.

**Recuperação sem SSH:** terminal web do painel e o modo de recuperação da Hostinger (`vps_recovery_start`, disco de resgate com senha temporária). **Não foram acionados**, porque o modo de recuperação reinicia o VPS. A Hostinger ainda não tem backup semanal do VPS (lista vazia; o servidor é recém-criado).

## Passo 2 — sistema
- Swap de 2 GB em `/swapfile`, persistente no `fstab`, com `vm.swappiness=10`.
- Docker com `live-restore: true` e logs `json-file` de 10 MB × 3. Os `default-address-pools` da Hostinger foram preservados: ficaram fora numa primeira gravação e foram restaurados antes de existir qualquer rede.
- Docker e containerd sobem no boot; todos os serviços com `restart: unless-stopped`.

## Passo 3 — código e configuração
- `git clone` do repositório público em `/opt/palacio-quant-ai`, no commit aprovado.
- `.env` criado no servidor:
  - `SUPABASE_URL` oficial;
  - `PALACIO_REQUIRE_MFA=1`, `PALACIO_SESSION_MAX_HOURS=12`;
  - `PALACIO_RULES_FALLBACK=0`, `PALACIO_PUBLIC_SOURCES=1`, `PALACIO_STREAM=1`;
  - `PALACIO_AI_MAX_DAILY_USD=0`;
  - sem chaves de IA, sem credencial de corretora e sem `PALACIO_ACESSO_CLIENTES` (clientes fechados).

## Passo 4 — pilha principal e monitoramento

```
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml up -d --build
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml --profile monitor up -d prometheus
```

Sem o perfil `publico`: nenhum Caddy, nenhuma porta 80/443 em uso, nenhum DNS.

**Limites de memória em vigor**, conferidos em `docker stats`:

| Serviço | Limite |
|---|---|
| api, worker, trabalhador de pesquisa | 1 GB cada |
| postgres | 1,5 GB (`shared_buffers=384MB`, `max_connections=50`, conferidos com `SHOW`) |
| prometheus, backup da pesquisa | 512 MB cada |
| backup, backup-contas | 256 MB cada |
| redis, vigia | 128 MB cada |

**Consumo real com tudo rodando**, medido às 14:25 UTC: **915 MB de 7,9 GB** de memória, swap 0, carga 0,01 e disco em 6%. Maiores consumidores: api 87 MB, worker 80 MB e postgres 47 MB.

**Monitoramento**
- Prometheus coletando a API (`palacio up`), só em 127.0.0.1.
- `/usr/local/bin/palacio-recursos`, via `cron` a cada 10 min: memória, swap, disco, carga, `/health`, estado e **contagem de reinícios** de cada contêiner, em `/var/log/palacio-recursos.jsonl` (`logrotate` semanal, 8 semanas).

## Backups consistentes e restauração testada em ambiente separado

| Dado | Como | Teste de restauração |
|---|---|---|
| PostgreSQL | `pg_dump` diário validado com `pg_restore --list`, 14 cópias | Restaurado num PostgreSQL **descartável e sem rede**. Contagens idênticas às de produção: agent_state 24, audit 4, candles 598, events 134, memory 42, state 7 |
| Carteiras por conta (SQLite) | **Novo** serviço `backup-contas` (`0503b32`): API de backup do SQLite, `integrity_check` e manifesto sha256 por carteira. O `tar` de arquivos em uso foi descartado por não ser consistente | Testes automatizados: escrita em andamento, pacote adulterado recusado, destino ocupado não sobrescrito, restauração com as mesmas ordens. No VPS ainda não há carteira, porque nenhuma conta entrou |
| Pesquisa prospectiva | `backup_pesquisa.py` diário no formato verificável de `preservacao.py`, 14 cópias | Pacote verificado (17 arquivos) e restaurado num contêiner descartável: 6 previsões |

## Passo 5 — pesquisa restaurada, sem processamento simultâneo

| Etapa | Horário (UTC) | Detalhe |
|---|---|---|
| Worker local parado | **14:20:55** | Estava ocioso: ciclo das 14:00 concluído, fila vazia |
| Pacote de preservação | 14:21:24 | `palacio-preservacao-20261214T142124Z`, sha256 `84fca687…1e3d`, conferido nos dois lados |
| Restauração no VPS | — | `restaurar_na_vps.sh`, que recusa volume que não esteja vazio |
| Estado restaurado = estado local | — | fila 12, passos 5, candles 19.234, previsões 6, resultados 2, mesmo checkpoint, 23 linhas de auditoria |
| Trabalhador do VPS iniciado | 14:22 | Retomou o checkpoint (`checkpoint_carteiras: 2`) |

**Sem simultaneidade:** o worker local de pesquisa não roda mais no PC.

A **beta local** (API no PC) continua de pé **só** para a validação das contas no navegador do app. Ela tem banco próprio e não compartilha estado com o VPS; seus ciclos não entram nos registros do VPS.

## Reinício controlado (14:24:16 UTC)

`restart` de api, worker e trabalhador de pesquisa. O trabalhador registrou `parada` (SIGTERM tratado) e depois `inicio` com o checkpoint.

| | Antes (14:24:08) | Depois (14:25:33) |
|---|---|---|
| Reuniões / ciclos distintos / repetidas por ativo e hora | 2 / 2 / 0 | 2 / 2 / **0** |
| Checkpoint BTC e ETH | `1797253200000` | `1797253200000` |
| Ordens / execuções / memória | 0 / 0 / 42 | 0 / 0 / 42 |
| Pesquisa: fila feita / passos / previsões / repetidos | 12 / 5 / 6 / 0 | 12 / 5 / 6 / **0** |

Evidências em `docs/fase-06-4/evidencia-vps/`.

## Agentes no VPS (reuniões de 14:05 UTC, BTC e ETH)

**20 de 24 analisando dados reais**: ATLAS, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, GUARDIAN, CAPITAL, SHIELD, SENTINEL, **ORACLE** (11 manchetes em 24 h), PULSE (Fear & Greed 6/100), EXECUTOR e AUDITOR.

**Correção do que foi dito antes:** o ORACLE não depende de IA para funcionar. Na beta local ele falhava porque a Cointelegraph não resolvia no DNS daquela rede e a CoinDesk respondia 429. No VPS as manchetes chegam.

**4 desconectados — dependem de IA paga, desligada por decisão do proprietário:**
- SUPERVISOR;
- CHALLENGER;
- STRATEGIST;
- MAGNUS, que decide. Sem ele, a decisão é sempre WAIT e nenhuma ordem é criada.

**Memória:** só grava quem termina com "ok". 2 reuniões × (20 agentes + coletiva) = 42 registros, iguais antes e depois do reinício.

## Estimativa de custo da IA (não ativada)

Fonte: preços de `config/models.yaml`, conferidos com a tabela de preços da Anthropic em 14/12/2026:
- Sonnet 5.5: US$ 2 (entrada) e US$ 10 (saída) por milhão de tokens;
- Haiku 5.5: US$ 0,10 e US$ 0,50.

Volume: 48 reuniões por dia (24 h × 2 ativos). Entrada máxima de 24.000 caracteres, cerca de 6 mil tokens; saída máxima de 700 tokens.

| Agente | Modelo | Teto diário de tokens | Pior caso por dia | Pior caso por mês |
|---|---|---|---|---|
| CHALLENGER | Sonnet 5.5 | 150 mil | US$ 0,42 | US$ 12,60 |
| STRATEGIST | Sonnet 5.5 | 100 mil | US$ 0,28 | US$ 8,40 |
| MAGNUS | Sonnet 5.5 | 120 mil | US$ 0,34 | US$ 10,08 |
| SUPERVISOR | Haiku 5.5 | 150 mil | US$ 0,02 | US$ 0,63 |
| **Soma** | | 520 mil | **≈ US$ 1,06** | **≈ US$ 32** |

O pior caso assume 90% dos tokens de entrada e 10% de saída, até o teto diário de cada agente. O teto do painel, `daily_cost_budget_usd: 2.00`, limita tudo a no máximo US$ 60 por mês.

**Ponto de atenção:** com entrada máxima, cada reunião usa cerca de 6,7 mil tokens por agente, e 48 reuniões dariam cerca de 320 mil por agente por dia. **Os tetos atuais (100–150 mil) cobrem só cerca de 15–22 reuniões por dia por agente.** Depois disso o agente volta a "desconectado" e a decisão a WAIT.

O consumo real por chamada ainda não foi medido. A ativação deve começar com 1 dia de medição em `ai_calls`, antes de ajustar tetos. **Nada foi ativado e nada foi gasto.**

## Pendências desta etapa
- Ciclo das 15:00 UTC no VPS (registrado na seção seguinte, quando concluir).
- Validação autenticada das contas 1 e 2: depende de login. A API do VPS só será acessível ao frontend depois de DNS e publicação, que **não foram autorizados**.
- Cópia de backup fora do VPS: destino a definir pelo proprietário.
- Decisões do proprietário: DNS, publicação, ativação de IA paga e abertura a clientes.
