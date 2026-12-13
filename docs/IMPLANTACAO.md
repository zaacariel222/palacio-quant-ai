# Guia de implantação (para quem está começando)

Este guia coloca o PALÁCIO QUANT AI no ar em `https://api.quant.palaciododigital.com.br`.
Tudo continua **só em simulação**: o sistema não tem como enviar ordens reais.

Você vai precisar de: um servidor (pago, cerca de 1 hora de configuração), acesso ao DNS do domínio
`palaciododigital.com.br`, um projeto Supabase (há plano gratuito) e, se quiser IA, uma chave de API.

Os comandos `bash` deste guia são digitados **no servidor**, depois de entrar nele por SSH (passo 2).

---

## 1. Qual servidor contratar

Um **VPS Linux** (servidor virtual) com **Ubuntu 24.04 LTS**. Qualquer provedor sério serve, por exemplo
Hetzner, DigitalOcean ou Hostinger. Compare preço, forma de pagamento e suporte em português.

| | Mínimo | Recomendado |
|---|---|---|
| CPU | 2 vCPU | 2 a 4 vCPU |
| Memória | 2 GB | 4 GB |
| Disco | 40 GB SSD | 80 GB SSD |
| Sistema | Ubuntu 24.04 LTS | Ubuntu 24.04 LTS |
| Local | Europa ou Brasil | Europa ou Brasil |

Por que estes números (medidos em 12/12/2026, 2 ativos, candles de 1 h):
- **Memória:** cada processo Python (API e trabalhador) chegou a cerca de 100 MB. PostgreSQL, Redis e proxy somam
  algumas centenas de MB, e o Prometheus mais uns 200 MB. Com 1 GB a montagem da imagem pode falhar; 2 GB funcionam e
  4 GB deixam folga.
- **CPU:** cada reunião dos 24 agentes usa poucos segundos de processador, uma vez por hora por ativo. Os
  agentes de IA rodam nos servidores do provedor de IA, não no seu.
- **Disco:** cerca de 135 KB por reunião, ou uns 6,5 MB por dia, o que dá 2 a 5 GB por ano somando o banco e os
  backups. Os 40 GB sobram por anos.
- **Local:** evite servidores nos Estados Unidos, onde a Binance restringe acessos. Depois de instalar, o
  passo 9 confirma se a Binance responde.

Ao contratar, escolha **autenticação por chave SSH** e não por senha, se o provedor oferecer. Anote o **IP público**.

## 2. Primeiro acesso e segurança básica

No seu computador (Windows: PowerShell; Mac/Linux: Terminal):

```bash
ssh root@IP_DO_SERVIDOR
```

No servidor:

```bash
apt update && apt upgrade -y
apt install -y git ufw unattended-upgrades
ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw --force enable   # libera só SSH e o site
curl -fsSL https://get.docker.com | sh                                       # instala o Docker
```

## 3. Domínio (DNS)

No painel onde o DNS de `palaciododigital.com.br` é administrado (Registro.br, Cloudflare ou a sua hospedagem),
crie:

| Tipo | Nome | Valor |
|---|---|---|
| A | `api.quant` | IP público do servidor |

Se usar Cloudflare, deixe a nuvem **cinza** ("DNS only") até o certificado HTTPS ser emitido.
A propagação leva de minutos a algumas horas. Para conferir, no seu computador:

```bash
nslookup api.quant.palaciododigital.com.br     # deve mostrar o IP do servidor
```

## 4. Supabase (login)

1. Em <https://supabase.com>, crie um projeto (ou use o mesmo que o Lovable já usa).
2. **Authentication → Providers:** deixe "Email" ativo.
3. **Authentication → Multi-Factor:** confirme que TOTP (aplicativo autenticador) está habilitado.
4. **Authentication → URL Configuration:** em "Site URL" e "Redirect URLs" coloque o endereço do app no Lovable.
   É para onde vai o link de recuperação de senha.
5. **Project Settings → JWT Keys:** o ideal é usar chaves assimétricas (ES256 ou RS256). Se o projeto tiver só a
   chave antiga compartilhada ("Legacy JWT secret"), copie-a para `SUPABASE_JWT_SECRET` no passo 6.
6. Anote a **Project URL** (`https://xxxx.supabase.co`).

Nunca copie a chave `service_role` (ou "secret") para o Lovable nem para este servidor: ela não é necessária.

## 5. Baixar o sistema

```bash
cd /opt
git clone https://github.com/zaacariel222/palacio-quant-ai.git palacio
cd palacio
git checkout main          # depois que o PR for aprovado; antes disso: integration/palacio-quant-official
cp .env.example .env
```

## 6. Configurar o `.env`

```bash
openssl rand -hex 24       # rode duas vezes: uma senha para o banco e um token para o painel
nano .env                  # editar; Ctrl+O salva, Ctrl+X sai
```

Preencha:

| Variável | Valor |
|---|---|
| `POSTGRES_PASSWORD` | o primeiro valor gerado |
| `PALACIO_API_TOKEN` | o segundo valor gerado. É a chave mestra do painel: guarde num gerenciador de senhas |
| `SUPABASE_URL` | a Project URL do passo 4 |
| `SUPABASE_JWT_SECRET` | só se o projeto usar a chave antiga |
| `PALACIO_CORS_ORIGINS` | endereço exato do app no Lovable, ex.: `https://meuapp.lovable.app` (mais de um: separe por vírgula) |
| `PALACIO_DOMAIN` | `api.quant.palaciododigital.com.br` |
| `PALACIO_AI_MAX_DAILY_USD` | `0` por enquanto (sem IA, sem gasto) |

Proteja o arquivo: `chmod 600 .env`. Ele nunca vai para o GitHub.

## 7. Ligar

```bash
docker compose --profile publico up -d --build
docker compose ps                      # todos devem ficar "running" ou "healthy"
```

Em até um minuto o HTTPS é emitido. No navegador, `https://api.quant.palaciododigital.com.br/health` deve mostrar
`"real_money":false`. Se não aparecer, veja `docker compose logs proxy`: quase sempre é DNS ainda propagando ou
portas 80/443 fechadas no painel do provedor.

## 8. Sua conta de proprietário

1. Crie sua conta pelo app do Lovable (ou em Supabase → Authentication → Users → "Add user").
2. No Supabase, abra o **SQL Editor** e rode, trocando o e-mail:

```sql
update auth.users
set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"palacio_role":"proprietario"}'
where email = 'seu-email@exemplo.com';
```

3. Saia e entre de novo no app, e ative o **2FA**. Comandos, configuração de IA e autorização de gasto exigem 2FA.
4. Para outras pessoas, use o mesmo comando com `visualizador`, `operador` ou `administrador`.

Se alguém sair da equipe: troque o papel (ou apague o usuário no Supabase) e encerre as sessões da pessoa pelo app
(`DELETE /api/auth/sessions/{id}`).

## 9. Conferir

```bash
docker compose exec worker python -m palacio validate-binance    # "ok": true
docker compose exec worker python -m palacio healthcheck
docker compose logs -f worker                                     # Ctrl+C para sair; uma decisão por hora por ativo
```

## 10. Conectar o Lovable

Siga o [LOVABLE_CONNECTION_GUIDE.md](../LOVABLE_CONNECTION_GUIDE.md). Em resumo:
1. No Lovable: `VITE_PALACIO_API_URL=https://api.quant.palaciododigital.com.br`, além da URL e da chave
   **publicável** do Supabase.
2. O app envia o token do usuário logado em `Authorization: Bearer …`, e no WebSocket como primeira mensagem.
3. Se o navegador acusar erro de CORS, o endereço em `PALACIO_CORS_ORIGINS` não bate exatamente com o do app.
   Corrija e rode `docker compose up -d`.

## 11. Conectar IA (opcional, tem custo)

Sem IA o sistema funciona: 18 agentes calculam e o Conselho decide **WAIT** (aguardar).

1. Crie uma chave no console do provedor, por exemplo <https://console.anthropic.com>, e **defina lá também um
   limite de gasto mensal**.
2. No `.env`: `ANTHROPIC_API_KEY=...` e `PALACIO_AI_MAX_DAILY_USD=2` (teto diário em dólares que o servidor nunca passa).
3. `docker compose up -d`.
4. Abra `https://api.quant.palaciododigital.com.br/painel`, entre com o `PALACIO_API_TOKEN`, marque
   **"Autorizo chamadas pagas"**, defina o limite e salve. No painel também se escolhe o modelo de cada agente.

Para desligar a IA na hora: desmarque a autorização no painel, ou ponha `PALACIO_AI_MAX_DAILY_USD=0` e rode
`docker compose up -d`. Outros provedores: `OPENAI_API_KEY`, `GROK_API_KEY`, `GEMINI_API_KEY` e, para usá-los, a
rota do agente no painel (ex.: `openai:nome-do-modelo`). Um modelo sem preço cadastrado fica bloqueado; cadastre
o preço no painel.

## 12. Backups

Já estão ligados: um por dia em `/opt/palacio/backups`, guardando os 14 mais recentes (`BACKUP_HOURS`,
`BACKUP_KEEP` no `.env`). **Eles ficam no mesmo servidor**: se o servidor for perdido, eles vão junto. Copie para
fora, por exemplo para o seu computador, uma vez por semana:

```bash
scp -r root@IP_DO_SERVIDOR:/opt/palacio/backups ./backups-palacio     # no SEU computador
```

Alternativas: snapshots automáticos do provedor (geralmente pagos) ou `rclone` para um armazenamento na nuvem.

Restaurar (substitui os dados atuais):

```bash
docker compose exec -T backup sh /backup.sh once                       # antes, faz um backup do estado atual
sh infra/restore.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump
```

Teste uma restauração ao menos uma vez, para saber que funciona.

## 13. Atualizar sem perder dados

Os dados ficam em volumes do Docker e na pasta `backups`. Atualizar o código não apaga nada.

```bash
cd /opt/palacio
docker compose exec -T backup sh /backup.sh once      # 1. backup antes
git pull                                              # 2. código novo (só da main, depois de aprovado)
docker compose --profile publico up -d --build        # 3. reconstrói e reinicia
docker compose ps && docker compose logs --tail 50 worker
```

O banco se ajusta sozinho às versões novas. Se algo der errado, volte a versão (`git checkout <commit anterior>`,
reconstrua) e, se preciso, restaure o backup.

**Nunca rode** `docker compose down -v` (o `-v` apaga o banco) nem `docker volume rm`. Para parar sem apagar nada:
`docker compose stop`. Antes de mudar a versão do PostgreSQL na imagem (`postgres:17`), peça ajuda: troca de
versão principal exige migração.

## 14. Comandos do dia a dia

| O que | Comando |
|---|---|
| Ver estado | `docker compose ps` |
| Ver o trabalho | `docker compose logs -f worker` |
| Parar operações (emergência) | `docker compose exec worker python -m palacio halt` |
| Parar e fechar posições simuladas | `docker compose exec worker python -m palacio halt --liquidate` |
| Retomar | `docker compose exec worker python -m palacio resume` |
| Reiniciar tudo | `docker compose --profile publico restart` |
| Métricas (Prometheus) | `docker compose --profile publico --profile monitor up -d` e túnel `ssh -L 9090:127.0.0.1:9090 root@IP` → <http://localhost:9090> |

Atualizações de segurança do Ubuntu: `unattended-upgrades` (instalado no passo 2) aplica sozinho. Reinicie o
servidor de vez em quando (`reboot`); tudo volta sozinho.

---

## Consumo estimado dos 24 agentes

Medido em 12/12/2026 num ciclo com dados reais da Binance e a IA **simulada** (nenhuma chamada paga).
Base: 2 ativos e candles de 1 h, ou seja, **48 reuniões por dia**.

### Quem gasta o quê
| Agentes | Como trabalham | Custo de IA |
|---|---|---|
| 18: ATLAS, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, GUARDIAN, CAPITAL, SHIELD, SENTINEL, EXECUTOR, AUDITOR | cálculo, estatística e regras | zero (só CPU do servidor) |
| ORACLE, PULSE, SUPERVISOR | IA, modelo Claude Haiku 5.5 | baixo |
| CHALLENGER, STRATEGIST, MAGNUS | IA, modelo Claude Sonnet 5.5 | maior parte do gasto |

### Medição
- Entrada por chamada: cerca de 3.800 caracteres, perto de **1.100 tokens**.
- Até 6 chamadas por reunião (o ORACLE não chama sem notícias novas).
- Saída: limitada a 400–700 tokens por agente. A estimativa usa 300 tokens como típico e o limite como máximo.

### Estimativa
| | Tokens/dia | US$/dia | US$/mês (30 dias) |
|---|---|---|---|
| Haiku (3 agentes) | 200 a 235 mil | 0,04 a 0,05 | 1,10 a 1,60 |
| Sonnet (3 agentes) | 200 a 260 mil | 0,75 a 1,35 | 22 a 40 |
| **Total** | **400 a 495 mil** | **0,80 a 1,40** | **24 a 42** |
| Conversa com IA (por 100 perguntas ao MAGNUS) | ~190 mil | ~0,70 | — |

Preços usados: os de `config/models.yaml` (por milhão de tokens: Haiku 5.5 US$ 0,10 de entrada e 0,50 de saída;
Sonnet 5.5 US$ 2 e 10). **Confirme na página de preços do provedor antes de autorizar**, porque eles mudam.
A conta é uma estimativa: o gasto real aparece em `/api/costs` e no painel.

O gasto nunca passa do **menor** entre: `PALACIO_AI_MAX_DAILY_USD`, o limite autorizado no painel e o limite de
cada agente. Usar Haiku nos 6 agentes custaria uns US$ 2 a 4 por mês; trocar Sonnet por Opus, uns US$ 45 a 80.
Mais ativos ou candles mais curtos multiplicam o custo na mesma proporção (15 min = 4×).
