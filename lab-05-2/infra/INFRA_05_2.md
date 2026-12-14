# INFRA_05_2 — Infraestrutura contínua (P09) — Fase 05.2

Data: 13/12/2026. Trabalhador W4 — Quant Research Lab, Palácio Quant AI.
Usuário: Isaac Ariel (Palácio Digital, GitHub `zaacariel222`).

## 0. Declaração explícita

**Nada foi contratado, acessado ou alterado.** Nenhuma VPS foi
contratada, nenhum servidor foi acessado (nem por SSH, nem por painel),
nenhum serviço pago foi ativado, nenhum ficheiro foi instalado ou
modificado fora de `~/workspace/quant-research-lab/lab/infra/`, nenhum
código do repositório foi executado. Todos os artefactos abaixo são
**apenas documentação e ficheiros de configuração de EXEMPLO**, criados
localmente neste laboratório. Qualquer implantação real exige aprovação
explícita do proprietário, passo a passo, e revisão dos segredos,
antes de qualquer comando num servidor.

## 1. Arquitetura proposta — Hostinger VPS KVM 4, Ubuntu 24.04 LTS

Alvo proposto (a confirmar no painel do proprietário antes de
qualquer contratação — as características exactas do plano KVM 4
não foram verificadas neste laboratório; não as afirmar como facto):

```
Internet (HTTPS/WSS, via proxy reverso com TLS)
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Hostinger VPS KVM 4 — Ubuntu 24.04 LTS (proposto)       │
│                                                         │
│  proxy reverso (TLS) ──► api (FastAPI, 1 processo*)     │
│  worker (ciclos de análise) ──► filas Redis (AOF)       │
│  api/worker ──► PostgreSQL 16 (volume persistente)      │
│  api/worker ──► Redis 7 (filas + cache, volume /data)   │
│  Prometheus + Alertmanager (perfil monitoring, opcional)│
│  backup diário cifrado ──► armazenamento externo        │
│  logs estruturados JSON (ficheiro, rotação 10 MB × 5)   │
└─────────────────────────────────────────────────────────┘
  * Um único processo opera a carteira (trava no banco),
    conforme docs/risco.md — escalar a API além de um processo
    exige limite de chamadas partilhado (PROJECT_STATUS.md).
```

Serviços no `docker-compose.yml` de exemplo: `api`, `worker`,
`postgres`, `redis` (+ `prometheus` comentado, perfil `monitoring`).

### 1.1 Dimensionamento (proposta, não medição)

Os documentos do projeto relatam medições de 12/12/2026 para
2 ativos e candles de 1 h (48 reuniões/dia), com memória por processo
e CPU por reunião — valores **relatados, não reproduzidos aqui**.
Por isso, os limites abaixo são uma proposta conservadora de
partida, a calibrar com medições reais antes de qualquer decisão:

| Serviço | Limite de memória (exemplo) | CPU (exemplo) |
|---|---|---|
| api | 1 G (reserva 512 M) | 1,0 |
| worker | 2 G (reserva 1 G) | 2,0 |
| postgres | 1 G | 1,0 |
| redis | 512 M (maxmemory 400 M no `redis.conf`) | 0,5 |

Total de limites: 4,5 G — cabe com folga num servidor da classe
KVM 4, deixando margem para o sistema, o proxy e o Prometheus.
Se as medições reais mostrarem outro perfil, os limites mudam —
nunca o contrário. Disco: prever crescimento por reunião/dia
(medição relatada nos documentos) + retenção de logs e backups;
o alerta `DiscoQuaseCheio` (85%) é o guarda.

### 1.2 Rede e segurança (exemplo)

- Só o proxy reverso expõe portas públicas (443/80); API (8000),
  PostgreSQL (5432) e Redis (6379) ligados a `127.0.0.1` no exemplo.
- Autenticação por chave SSH preferida a senha (docs/IMPLANTACAO.md).
- Segredos (`POSTGRES_PASSWORD`, tokens, chaves de IA) só no `.env`
  do servidor, nunca no Git, nunca neste laboratório.
- Sem dinheiro real, sem caminho de ordem real; só simulação.
- Atualizações de segurança do sistema aplicadas automaticamente
  (conforme o guia de implantação).

## 2. Artefactos entregues

| Ficheiro | Conteúdo |
|---|---|
| `docker-compose.yml` | Exemplo: api, worker, postgres, redis; restart `unless-stopped`; limites de memória/CPU; healthchecks; logging `json-file` com rotação. |
| `postgres/init.sql` | Init de exemplo: extensão `pgcrypto`, tabelas de exemplo (`audit_log_exemplo`, `processamento_exemplo`), índices. Não representa o esquema real. |
| `redis.conf` | Exemplo: `bind 127.0.0.1`, AOF + RDB, `maxmemory 400mb`, `maxmemory-policy noeviction`. |
| `monitoring/prometheus.yml` | Exemplo: scrape de api, worker, postgres/redis/node exporters. |
| `monitoring/alerts.yml` | Exemplo: API/worker/Postgres em baixo, memória > 85%, disco > 85%, fila Redis, reinícios frequentes. |
| `backup/backup.py` | Script de exemplo (stdlib): dump → cifra de EXEMPLO → retenção → restauro com verificação. Ver §5. |
| `backup/data-exemplo/` | Dados sintéticos locais usados no teste (saldo virtual de teste, eventos de teste). |
| `backup/backups-test/` | Backup de exemplo gerado no teste (1 ficheiro `.bak`). |
| `backup/restored-test/` | Restauro de exemplo gerado no teste (idêntico ao original). |

Validação de sintaxe real, 13/12/2026: `python3 -c` com PyYAML
carregou `docker-compose.yml`, `monitoring/prometheus.yml` e
`monitoring/alerts.yml` sem erro (`YAML OK`).

## 3. Filas persistentes

- Redis com AOF (`appendfsync everysec`) + RDB periódico e volume
  Docker `/data`: a fila sobrevive ao reinício do contentor.
- `maxmemory-policy noeviction`: quando a memória chega ao limite,
  o Redis recusa novas escritas em vez de apagar tarefas da fila
  silenciosamente. O alerta de memória tem de disparar antes.
- O worker retoma do ponto registado (cursor/ledger na base), sem
  reprocessar nem duplicar — o mesmo princípio do motor de cobertura
  (P08): idempotência por id/hash e ledger append-only.
- Sem confirmação de consumo, não se apaga tarefa da fila.

## 4. Controlo de memória

- Limites por contentor no compose (`deploy.resources.limits`) e
  `maxmemory` no Redis; reservas para garantir o mínimo a cada serviço.
- Alertas: memória > 85% durante 5 min; disco > 85%.
- Se o worker for o maior consumidor, a primeira medida é reduzir a
  concorrência/limitar o lote por ciclo, não aumentar o limite às cegas.

## 5. Backup diário criptografado — script de exemplo e teste real

### 5.1 O que o script faz (`backup/backup.py`)

- `backup --src <dir> --dest <dir> --key <chave> --retention N`:
  empacota os ficheiros com SHA-256 por ficheiro, cifra, grava
  `backup-AAAAMMDD-HHMMSS.bak` com hash do conteúdo em claro no
  cabeçalho, e aplica retenção (mantém os N mais recentes).
- `restore --file <backup> --out <dir> --key <chave>`: decifra,
  verifica o hash do conteúdo e o SHA-256 de cada ficheiro restaurado.
- `test`: teste local completo com dados sintéticos temporários.

### 5.2 AVISO — cifra de EXEMPLO, não de produção

A cifra é XOR simples com chave derivada por SHA-256, só com stdlib,
para demonstrar o fluxo. **Não é criptografia de produção e nunca
deve proteger dados reais.** Em produção: ferramenta estabelecida
(ex.: age, GPG, ou backup cifrado do provedor de armazenamento),
chave fora do servidor, rotação de chaves, e teste de restauro
regular. Isto está declarado no cabeçalho do script e aqui.

### 5.3 Resultado real do teste (13/12/2026)

Comando:

```bash
cd lab/infra/backup
python3 backup.py test
```

Resultado final: **TESTE DE BACKUP/RESTAURO OK, exit 0.**

- 3 backups criados com retenção 2 → 2 mantidos, o mais antigo
  apagado (retenção comprovada).
- Restauro do backup mais recente: **2 ficheiros verificados**
  (hash SHA-256 por ficheiro confere).
- Restauro com chave errada: **rejeitado** (`ValueError`, hash não
  confere) — comprovado.

Fluxo manual repetido em seguida, com os mesmos dados sintéticos
em `data-exemplo/` (2 ficheiros):

```bash
python3 backup.py backup --src data-exemplo --dest backups-test --key chave-de-exemplo --retention 7
# backup criado: backups-test/backup-20261213-135941.bak (584 bytes)
python3 backup.py restore --file backups-test/backup-20261213-135941.bak --out restored-test --key chave-de-exemplo
# restauro OK: 2 ficheiros verificados
diff -r data-exemplo restored-test   # DIFF OK: restaurado idêntico ao original
```

### 5.4 Defeito encontrado pelo teste e corrigido

A primeira execução de `python3 backup.py test` **falhou**
(exit 1): a retenção ordenava os backups por nome (ordem
lexicográfica), e backups criados no mesmo segundo ganham sufixo
`-1`, `-2`, que ordena antes do primeiro — a retenção apagava o
backup errado. O teste detectou o defeito; a correção ordena por
data de modificação (`st_mtime_ns`, nome como desempate). Após a
correção, o teste passou (exit 0) e o fluxo manual foi repetido.
Este defeito é exemplo do porquê de o teste de restauro existir:
retenção errada apaga o backup errado.

### 5.5 Backup em produção (proposta, não executada)

- Frequência: diária (ex.: 03:00 UTC, fora dos ciclos de pico).
- Destino: armazenamento externo configurável (`--dest`); cópia
  fora do servidor, semanal no mínimo (docs/IMPLANTACAO.md).
- Retenção configurável (`--retention`, exemplo: 7 diários).
- Teste de restauro: regular, documentado; um backup sem teste de
  restauro não conta como backup.
- O que entra no backup: base de dados (dump), volumes de dados,
  `.env` **não** — segredos por cofre/gestão de chaves, nunca no backup
  versionado ou enviado sem cifra de produção.

## 6. Logs estruturados (JSON)

- API e worker: `LOG_FORMAT=json` (variável de exemplo) — cada linha
  um objecto JSON com, no mínimo: `timestamp`, `level`, `service`,
  `event`, `request_id`/`trace_id` quando aplicável. Nunca registar
  segredos, tokens ou chaves.
- Contentores: driver `json-file`, rotação `max-size 10m`,
  `max-file 5` (50 MB por serviço, no máximo).
- O Redis regista em texto; a recolha central converte para JSON.
- Logs são evidência de auditoria: rotação apaga o mais antigo;
  arquivo externo antes disso, se a auditoria o exigir.

## 7. Monitorização e alertas

- Prometheus (exemplo) com os alvos em `monitoring/prometheus.yml`
  e as regras em `monitoring/alerts.yml`.
- **Pendência conhecida (não inventada):** segundo
  `PROJECT_STATUS.md`, os alertas do Prometheus hoje só aparecem
  nele — o envio (Alertmanager: e-mail/chat) **não está configurado
  aqui** e é pendência do proprietário. Não afirmar que os alertas
  chegam a alguém.
- Métricas mínimas a expor pela API/worker antes de ligar isto:
  `/metrics` com saúde, latência, erros, profundidade da fila,
  uso de memória.

## 8. Reinicialização automática e recuperação de falhas

- `restart: unless-stopped` em todos os serviços do exemplo.
- Healthchecks: API (`/health`), PostgreSQL (`pg_isready`),
  Redis (`PING`); `depends_on: service_healthy` impede arranques
  fora de ordem.
- Recuperação: ao reiniciar, o worker retoma do cursor/ledger
  persistido (PostgreSQL/Redis AOF); a API recalcula caixa e
  posições a partir das execuções e divergência aciona paragem
  (docs/risco.md); o stop simulado depende do sistema ligado.
- Regresso a versão anterior: backup antes de atualizar, atualizar
  só a `main` depois de aprovada, reconstruir, reverter se necessário
  (docs/IMPLANTACAO.md). Nunca fazer operações destrutivas sem
  backup testado.
- O teste de reinício do PROJECT_STATUS.md (trabalhador terminado
  à força voltou em 28 s, sem repetir reunião nem mudar a carteira)
  é **relatado no documento, não reproduzido aqui**.

## 9. O que NÃO foi feito / pendências

- Nada contratado, acessado ou alterado (ver §0).
- Nenhum teste de carga, nenhuma medição de recursos, nenhuma
  chamada à Binance, nenhuma verificação de VPS.
- Características exactas do plano KVM 4 não verificadas — confirmar
  no painel do proprietário antes de contratar.
- Alertmanager / envio de alertas: por configurar (pendência).
- Gestão de chaves de backup de produção: por decidir (age/GPG/
  provedor) — a cifra deste laboratório é só exemplo.
- Imagem Docker `palacio-quant-ai:exemplo` não existe / não foi
  construída; o comando do worker é de exemplo.
- Antes de qualquer implantação real: rever este documento e todos
  os ficheiros de exemplo com o proprietário, definir segredos no
  servidor, e testar o restauro no ambiente real.
