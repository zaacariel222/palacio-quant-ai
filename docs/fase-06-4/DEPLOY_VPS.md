# Implantação 24/7 no VPS — preparada, NÃO executada (14/12/2026)

**Nada foi instalado, contratado nem alterado no VPS.** Este documento é o plano para o proprietário autorizar.

O ambiente continua somente simulação: sem dinheiro real e com as APIs pagas desligadas (`PALACIO_AI_MAX_DAILY_USD=0`).

## O que já existe (consultado só para leitura pelo conector da Hostinger)

| Campo | Valor |
|---|---|
| VPS | `srv2274722.hstgr.cloud`, id 2274722 |
| Plano | KVM 2: 2 vCPU, 8 GB de RAM, 100 GB de disco |
| Estado | **`initial`**: comprado, sem sistema instalado e sem IP |
| Criado em | 2026-12-14T13:24:55Z |

**Recursos:** a pilha (API, trabalhador, PostgreSQL, Redis, Caddy e backup) cabe com folga.

## Escolhas recomendadas

| Item | Escolha | Por quê |
|---|---|---|
| Sistema | Modelo **1121 — Ubuntu 24.04 with Docker** | O `docker-compose.yml` do projeto já passa no CI (jobs `docker` e `pesquisa-docker`) |
| Data center | **22 — Campinas (BR)** | Latência para o público. Evita data center nos EUA, onde a Binance.com restringe o acesso |
| Acesso | **Chave SSH pública** do proprietário. A senha fica aleatória, gerada pela Hostinger e não exibida | Não digito nem guardo senhas |
| Backups semanais da Hostinger | Ligados (padrão do provedor) | Além do backup diário do próprio compose |
| Monarx | Opcional | — |

## Passos (cada um depende de autorização explícita)

### 1. Instalar o VPS
É a chamada `vps_virtual-machines_setup` com `template_id=1121`, `data_center_id=22` e a chave SSH pública. **Isso reinstala o sistema do VPS: é a primeira alteração real em infraestrutura.**

### 2. DNS
Registro A de `api.quant.palaciododigital.com.br` apontando para o IPv4 do VPS. Esse é o domínio do `.env.example`; confirme se é o certo.

### 3. Firewall
Abrir só 22 (SSH, de preferência restrito), 80 e 443. A API escuta apenas em `127.0.0.1:8000`, atrás do Caddy.

### 4. No servidor
```sh
git clone https://github.com/zaacariel222/palacio-quant-ai.git && cd palacio-quant-ai
git checkout <commit aprovado>       # hoje: research/fase-06-4 + claude/correcoes-beta-064, após revisão
cp .env.example .env                 # preencher conforme a lista abaixo
docker compose --profile publico up -d --build
docker compose ps && curl -s https://api.quant.palaciododigital.com.br/health
```

### 5. Variáveis do `.env`

**Sem segredo no repositório:**
- `POSTGRES_PASSWORD`: gerada no próprio servidor (`openssl rand -base64 32`).
- `SUPABASE_URL=https://oixtjkcognixmnlqncrr.supabase.co`.
- `PALACIO_CORS_ORIGINS`: domínio do frontend publicado.
- `PALACIO_DOMAIN=api.quant.palaciododigital.com.br`.
- `PALACIO_REQUIRE_MFA=1`.
- `PALACIO_RULES_FALLBACK=0`. A auditoria de 5 anos mostrou modo de regras com líquido negativo.
- `PALACIO_PUBLIC_SOURCES=1`, `PALACIO_STREAM=1`.
- `PALACIO_AI_MAX_DAILY_USD=0`, chaves de IA vazias.
- `PALACIO_ACESSO_CLIENTES`: **não definir**. Clientes ficam fechados até a decisão do proprietário.

**Não usar:** `PALACIO_API_TOKEN` só para uso administrativo, nunca no frontend.

**Carteira por conta:** o compose já define `PALACIO_CONTAS_DIR=/app/data/contas` (correção `3c0c9e5`), e o backup diário inclui as carteiras.

### 6. Frontend
Publicar pelo Lovable com:
- `VITE_PALACIO_API_URL=https://api.quant.palaciododigital.com.br`;
- `VITE_PALACIO_SUPABASE_URL` e `VITE_PALACIO_SUPABASE_PUBLISHABLE_KEY` do projeto oficial.

Isso é uma **alteração de produção do site** e cabe ao proprietário. A `main` do frontend não foi alterada.

### 7. Verificação depois de subir

**Na hora:**
- `/health` responde ok;
- `docker compose ps` mostra todos `healthy`;
- os 24 agentes aparecem no `/api/office`;
- a primeira reunião sai depois do fechamento da hora;
- o backup aparece em `./backups`;
- `/metrics` **não** é acessível pela internet (o proxy bloqueia).

**Em 24 h:**
- 24 ciclos por ativo, 0 duplicações, sinais de vida ok;
- reinício do servidor (`sudo reboot`) seguido de retomada sem duplicar (o mesmo teste da beta local).

## O que a beta local mostrou e o VPS resolve
- O PC suspendeu e ficou 5 h sem análise. Servidor não suspende.
- O CI não mede disponibilidade contínua. O VPS deve ser medido do mesmo jeito que a beta local (`BETA_ENVIRONMENT.md`).
