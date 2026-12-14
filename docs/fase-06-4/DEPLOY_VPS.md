# Implantação 24/7 no VPS — diagnóstico e plano para aprovação (14/12/2026)

**Estado:** só leitura no servidor. Única alteração feita, autorizada pelo proprietário: cadastro de uma chave SSH pública ed25519 dedicada no usuário root, pelo conector oficial da Hostinger.

Nada foi instalado, nenhum contêiner foi criado, DNS, firewall e SSH não foram alterados, e nada foi publicado.

IP, hostname e chaves ficam fora deste repositório público.

## 1. Diagnóstico (lido por SSH em 14/12 às 13:57 UTC)

**Servidor e acesso**

| Item | Valor |
|---|---|
| Identidade | Chave ed25519 do servidor conferida: a impressão apresentada na conexão é igual à de `/etc/ssh/ssh_host_ed25519_key.pub` lida no próprio servidor |
| Plano / local | Hostinger KVM 2, data center Campinas (BR) |
| CPU | 2 vCPU AMD EPYC 9355P, virtualização completa |
| Memória | 7,8 GiB no total, 7,3 GiB disponíveis; **sem swap** |
| Disco | 96 GB, 1,5 GB usados |
| Sistema | Ubuntu 24.04.5 LTS, kernel 6.8.0-155, relógio sincronizado (UTC) |
| Docker | 29.10.2 e Compose v5.8.1, já instalados; `docker` e `containerd` sobem no boot; nenhum contêiner nem volume |
| Git | 2.43.0 |

**Serviços e segurança**

| Item | Valor |
|---|---|
| Serviços rodando | sshd, Docker, cron, unattended-upgrades (sem reinício automático), qemu-guest-agent, monarx-agent (antimalware da Hostinger, só em 127.0.0.1) |
| Portas abertas | só 22 (SSH) |
| Firewall | `ufw` inativo; iptables com INPUT aceitando tudo |
| SSH | `PermitRootLogin yes` e **`PasswordAuthentication yes`**: senha aceita para root, alvo comum de força bruta |
| Pendências | 9 pacotes para atualizar |

**Rede (GET públicos a partir do VPS)**

| Destino | Resultado |
|---|---|
| api.binance.com | 200 (0,7 s) |
| data-api.binance.vision | 200 |
| JWKS do Supabase oficial | 200 |
| alternative.me (Fear & Greed) | 200 |
| mempool.space | 200 |
| federalreserve.gov | 200 |
| github.com | 200 |
| DNS de `api.quant.palaciododigital.com.br` | **sem registro** |

## 2. Dimensionamento para 8 GB

O compose atual não define limites para a pilha principal. Proposta, a confirmar medindo de verdade nas primeiras 24 h:

| Serviço | Limite | Observação |
|---|---|---|
| api | 1 GB / 1 CPU | FastAPI + WebSocket; não opera a carteira |
| worker | 1 GB / 1 CPU | Único que opera a carteira simulada e as carteiras por conta |
| postgres | 1,5 GB | `shared_buffers=384MB`, `max_connections=50` |
| redis | 128 MB | Já roda com `--maxmemory 64mb` e sem persistência |
| proxy (Caddy) | 256 MB | HTTPS/WSS automático |
| backup | 256 MB | `pg_dump` diário + carteiras por conta (commit `3c0c9e5`) |
| trabalhador de pesquisa (Fase 06.3) | 1 GB / 1 CPU | Compose próprio, já com limites |
| prometheus (perfil `monitor`, opcional) | 512 MB | Retenção de 15 dias |
| **Soma dos limites** | **≈ 5,6 GB** | Sobram cerca de 2 GB para o sistema e o cache de disco |

Também a criar: **swap de 2 GB** (arquivo), para um pico não derrubar o PostgreSQL por falta de memória.

## 3. Plano de implantação (cada passo depende de autorização)

| # | Passo | Tipo de alteração |
|---|---|---|
| 1 | Endurecer o acesso: desligar `PasswordAuthentication`, deixar root só com chave (`PermitRootLogin prohibit-password`), `ufw` liberando só 22/80/443, `apt upgrade` dos 9 pacotes | Configuração do servidor |
| 2 | Swap de 2 GB e `live-restore: true` no Docker (contêineres sobrevivem a reinício do daemon) | Configuração do servidor |
| 3 | `git clone` do repositório público no commit aprovado; `.env` criado **no servidor** (lista abaixo) | Arquivos no servidor |
| 4 | `docker compose up -d --build` **sem** o perfil `publico`: a API fica só em 127.0.0.1, validada por túnel SSH | Contêineres |
| 5 | Trabalhador de pesquisa: `docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml up -d --build`, restaurando o estado preservado com `restaurar_na_vps.sh` | Contêineres |
| 6 | DNS: registro A `api.quant` apontando para o IPv4 do VPS (e AAAA para o IPv6, se quiser) | **DNS: decisão do proprietário** |
| 7 | `docker compose --profile publico up -d`: Caddy emite o certificado e passa a servir HTTPS e WSS | Exposição pública |
| 8 | Frontend Lovable com `VITE_PALACIO_API_URL=https://api.quant.palaciododigital.com.br` | **Produção do site: decisão do proprietário** |

**`.env` no servidor**

Valores:
- `POSTGRES_PASSWORD`: gerada lá com `openssl rand -base64 32`, nunca neste repositório.
- `SUPABASE_URL=https://oixtjkcognixmnlqncrr.supabase.co`.
- `PALACIO_DOMAIN=api.quant.palaciododigital.com.br`.
- `PALACIO_CORS_ORIGINS`: domínio onde o frontend for publicado.
- `PALACIO_REQUIRE_MFA=1`, `PALACIO_SESSION_MAX_HOURS=12`.
- `PALACIO_RULES_FALLBACK=0`, `PALACIO_PUBLIC_SOURCES=1`, `PALACIO_STREAM=1`.
- `PALACIO_AI_MAX_DAILY_USD=0`.

Deixar de fora:
- **sem** `PALACIO_ACESSO_CLIENTES`: clientes fechados até a decisão do proprietário;
- **sem** chaves de IA paga;
- **sem** credencial de corretora: só simulação.

## 4. Funcionamento 24/7, recuperação e monitoramento

**Recuperação automática**
- Todos os serviços com `restart: unless-stopped`; Docker sobe no boot.
- Healthchecks já existentes: api e worker com `palacio healthcheck`, postgres com `pg_isready`, redis com `ping`.
- O trabalhador de pesquisa espera pelo relógio de parede (`bb02c62`) e retoma do checkpoint sem duplicar. Isso foi testado na beta local, inclusive depois de suspensão.

**Backups**
- `backup` do compose: `pg_dump` validado com `pg_restore --list` e carteiras por conta, 14 cópias.
- Timer do trabalhador de pesquisa: 14 cópias.
- Snapshots semanais da Hostinger: confirmar no painel.
- **Recomendado:** cópia fora do VPS (o proprietário escolhe o destino; nada contratado).

**Monitoramento**
- Perfil `monitor` (Prometheus + `infra/alerts.yml`); `/metrics` bloqueado no proxy público.
- `heartbeat.json` e `status.json` do trabalhador.
- Webhook de alerta opcional (`PALACIO_ALERTA_WEBHOOK`), definido pelo proprietário.

**Logs**
- Rotação em 10 MB × 5 por contêiner. O journald hoje ocupa 8 MB.

**Verificação depois de subir**
- Na hora: `/health` ok, 24 agentes em `/api/office`, primeira reunião após o fechamento da hora.
- Em 24 h: 24 ciclos por ativo com 0 duplicações.
- Depois, `reboot` do VPS e retomada sem duplicar: o mesmo teste da beta local.

## 5. Compatibilidade backend × frontend × Supabase oficial

| Ponto | Situação |
|---|---|
| Login | Frontend (`claude/integracao-backend-063`) e backend usam o mesmo projeto oficial; o backend valida o JWT pelo JWKS, alcançável do VPS (200) |
| Papéis | `app_metadata.palacio_role`. As duas contas beta são `operador`, nenhum `proprietario` |
| Lovable Cloud (`rsckkvgx…`) | Tokens **não** aceitos pelo backend; é outro sistema de papéis. Quem entra pelo site do Lovable não vê dados do backend |
| CORS | `PALACIO_CORS_ORIGINS` precisa do domínio final do frontend; hoje só a beta local está liberada |
| WebSocket | Passa pelo Caddy (`reverse_proxy` encaminha `Upgrade`); validar com o domínio real (passo 7) |
| Carteira por conta | Com PostgreSQL agora funciona (`3c0c9e5`); antes falhava fechada |
| Pendências reais | Validação autenticada da conta 1 e da conta 2 (aguarda login); decisão sobre domínio e publicação |

## Decisões que só o proprietário pode tomar

1. Autorizar os passos 1–5: servidor e contêineres, ainda sem exposição pública.
2. Criar o DNS `api.quant` (passo 6) e autorizar a exposição pública (passo 7).
3. Definir o domínio do frontend e publicar pelo Lovable (passo 8).
4. Destino da cópia de backup fora do VPS.
5. Abrir ou não o acesso a clientes (`PALACIO_ACESSO_CLIENTES`). Recomendação: só depois da validação das duas contas.
