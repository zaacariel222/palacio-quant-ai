# Guia de implantação (para quem está começando)

Este guia coloca no ar, num único servidor:

- o **site**: `https://quant.palaciododigital.com.br`;
- a **API** e o tempo real: `https://api.quant.palaciododigital.com.br` e `wss://api.quant.palaciododigital.com.br/ws/events`.

Tudo continua **só em simulação**: o sistema não tem como enviar ordens reais.

Os comandos com fundo cinza são digitados **no servidor** (depois do passo 4), a não ser que o texto diga "no seu
computador". Copie e cole um por vez.

---

## 0. Como fica

```
Navegador ──https──> quant.palaciododigital.com.br ──┐
          ──https/wss──> api.quant...com.br ─────────┤
                                                      ▼
                    Servidor Ubuntu (Docker): Caddy (HTTPS automático)
                      ├─ site (Node, código do Lovable)
                      ├─ API + trabalhador (os 24 agentes)
                      ├─ PostgreSQL (dados) + backups diários
                      └─ Redis (avisos entre processos)
Login: Supabase (seu projeto). Dados de mercado: Binance pública. IA (opcional): APIs externas.
```

Decisões já tomadas, e por quê:

- **Login no seu projeto Supabase** (`oixtjkcognixmnlqncrr`), e não no Lovable Cloud. Foi o seu pedido de 13/12. Você
  tem acesso total a ele (SQL, 2FA, usuários), e o backend aceita **só** esse projeto. Assim, não existem dois
  cadastros: uma conta criada em outro lugar não entra.
- **Site no seu próprio servidor**. Ligar um domínio próprio no Lovable exige plano pago. No servidor, o mesmo
  código do Lovable roda sem custo extra. O logotipo e os modelos 3D guardados pelo Lovable são copiados na
  montagem do site.

## 1. Servidor: o que contratar

Um **VPS Linux** com **Ubuntu 24.04 LTS** (Hetzner, DigitalOcean, Hostinger, Contabo etc.). **A contratação é sua
decisão e tem custo**: nada foi contratado.

| | Mínimo | Recomendado |
|---|---|---|
| CPU | 2 vCPU | 2 a 4 vCPU |
| Memória | 2 GB (+ 4 GB de swap, criado pelo instalador) | 4 GB |
| Disco | 40 GB SSD | 80 GB SSD |
| Sistema | Ubuntu 24.04 LTS | Ubuntu 24.04 LTS |
| Local | Europa ou Brasil | Europa ou Brasil |

Por que estes números (medidos em 12 e 13/12/2026, com 2 ativos e candles de 1 h):

- **A IA não roda no seu servidor.** Os modelos ficam nos provedores (Anthropic, OpenAI etc.). Aqui só chegam o
  texto da pergunta e o da resposta.
- **Memória em uso:** API e trabalhador, ~100 MB cada; site, ~80 MB; PostgreSQL, Redis, Caddy e backup, algumas
  centenas de MB. Total abaixo de 1 GB.
  - O pico é na **montagem do site** (atualizações), por isso o swap.
  - Com 4 GB não há aperto.
- **CPU:** cada reunião dos 24 agentes usa poucos segundos de processador, uma vez por hora por ativo.
- **Disco:** ~135 KB por reunião, uns 6,5 MB por dia, o que dá 2 a 5 GB por ano com os backups.
- **Local:** evite os Estados Unidos, onde a Binance restringe o acesso. O passo 9 confere se ela responde.

Ao contratar, escolha **chave SSH** em vez de senha, se o provedor oferecer. Anote o **IP público** do servidor.

## 2. Supabase (login) — no navegador, antes do servidor

Em <https://supabase.com/dashboard>, abra o projeto **palacio-quant-ai**.

1. **Authentication → Sign In / Providers:** "Email" ligado.
   - Desligue **"Allow new users to sign up"**: as contas são criadas só por você (passo 8).
2. **Authentication → Multi-Factor:** **TOTP** (aplicativo autenticador) habilitado.
3. **Authentication → URL Configuration:**
   - **Site URL:** `https://quant.palaciododigital.com.br`
   - **Redirect URLs:** acrescente `https://quant.palaciododigital.com.br/nova-senha` (link de nova senha).
4. **Project Settings → API Keys:** a **Publishable key** (`sb_publishable_…`) já está no código do site; não copie nada.
   - **Nunca** copie a "secret key" nem a `service_role`: não são necessárias em lugar nenhum.
5. **Project URL:** `https://oixtjkcognixmnlqncrr.supabase.co`.

Atenção: projetos **gratuitos** do Supabase são pausados depois de um período sem uso, e aí o login para. Se
acontecer, entre no painel do Supabase e clique em "Restore project" (gratuito). Para não ter esse risco, o plano
pago do Supabase não pausa, mas é decisão sua.

## 3. Domínio (DNS)

O DNS de `palaciododigital.com.br` está no **Registro.br** (servidores `sec.dns.br`, conferido em 13/12/2026).
Em <https://registro.br>, entre, abra o domínio e vá em **DNS → Editar zona → Nova entrada**. Crie **dois**
registros:

| Tipo | Nome | Valor |
|---|---|---|
| A | `quant` | IP público do servidor |
| A | `api.quant` | o mesmo IP |

- Em 13/12/2026 esses dois nomes ainda não existiam. Se já existir outro registro com esses nomes (A, AAAA ou
  CNAME), apague-o.
- **Não altere** o registro do domínio principal (`palaciododigital.com.br`, hoje `185.158.133.1`): ele é de outro
  site.

Pode levar de minutos a algumas horas. Para conferir, no seu computador:

```bash
nslookup quant.palaciododigital.com.br
nslookup api.quant.palaciododigital.com.br     # os dois devem mostrar o IP do servidor
```

## 4. Entrar no servidor

No seu computador (Windows: PowerShell; Mac/Linux: Terminal):

```bash
ssh root@IP_DO_SERVIDOR
```

## 5. Baixar os dois códigos

**Backend** (repositório público):

```bash
git clone https://github.com/zaacariel222/palacio-quant-ai.git /opt/palacio
```

**Site** (repositório privado). O servidor recebe uma chave **só de leitura**, que não consegue alterar nada.

1. No servidor:

```bash
ssh-keygen -t ed25519 -N "" -C "servidor-palacio" -f ~/.ssh/palacio_site
cat ~/.ssh/palacio_site.pub      # copie a linha inteira que aparecer
```

2. No GitHub, abra o repositório do frontend (`palacio-quant-ai-9174984f`) e vá em **Settings → Deploy keys → Add
   deploy key**:
   - **Title:** `servidor`.
   - **Key:** cole a linha copiada.
   - Deixe **desmarcado** "Allow write access" e salve.
3. No servidor:

```bash
printf 'Host github-site\n  HostName github.com\n  User git\n  IdentityFile ~/.ssh/palacio_site\n  IdentitiesOnly yes\n' >> ~/.ssh/config
git clone git@github-site:zaacariel222/palacio-quant-ai-9174984f.git /opt/palacio-quant-ai-frontend
```

Na primeira vez, o `git clone` pergunta se confia no GitHub: digite `yes`.

## 6. Instalar

```bash
cd /opt/palacio
bash deploy/instalar.sh
```

O instalador faz, sozinho:
- atualiza o Ubuntu e liga as atualizações automáticas de segurança;
- instala o Docker (pacotes oficiais do Ubuntu);
- deixa o firewall aberto só para SSH, HTTP e HTTPS;
- cria 4 GB de swap;
- cria o arquivo `.env` com uma senha de banco gerada na hora.

Ele termina dizendo o que falta preencher.

## 7. Configurar o `.env`

```bash
nano .env        # Ctrl+O e Enter salvam; Ctrl+X sai
```

Nada a preencher para o login: `SUPABASE_URL` já vem com o projeto oficial (`https://oixtjkcognixmnlqncrr.supabase.co`),
e o site já faz login nele. A senha do banco foi gerada pelo instalador. Confira só se `PALACIO_DOMAIN`,
`PALACIO_FRONTEND_DOMAIN` e `PALACIO_CORS_ORIGINS` estão com os seus domínios.

Cada variável do arquivo tem uma explicação e diz onde obter o valor. Depois, confira:

```bash
bash deploy/conferir-env.sh      # deve terminar com "ok: .env conferido"
```

## 8. Ligar

```bash
docker compose up -d --build     # a primeira vez leva de 5 a 15 minutos (monta o site e o backend)
docker compose ps                # tudo "running" ou "healthy"
```

Em até um minuto os certificados HTTPS são emitidos. Confira no navegador:

- `https://api.quant.palaciododigital.com.br/health` mostra `"real_money":false`;
- `https://quant.palaciododigital.com.br` mostra a portaria do prédio.

Se não abrir, veja `docker compose logs proxy`. Quase sempre é o DNS ainda propagando, ou as portas 80/443
fechadas no painel do provedor.

## 9. Sua conta de proprietário

1. **Criar a conta.** Supabase → **Authentication → Users → Add user → Create new user**: seu e-mail, uma senha
   forte e **"Auto Confirm User"** marcado.
2. **Ativar o 2FA.** Entre no site com essa conta e abra **Conta e acesso** (`/administracao`). Em
   "Autenticação em dois fatores", leia o QR code com um aplicativo autenticador (Google Authenticator, Authy,
   1Password...) e confirme o código.
   - Nesse momento o site ainda diz "aguardando liberação": é esperado.
3. **Dar o papel.** Supabase → **SQL Editor**. Abra o arquivo
   [`deploy/proprietario.sql`](../deploy/proprietario.sql), troque `SEU-EMAIL@exemplo.com` pelo seu e-mail nos três
   lugares e rode **um passo de cada vez**:
   - **Passo 1** confere: uma linha, com `email_confirmado` e `tem_2fa` = `true`.
   - **Passo 2** aplica. Ele **recusa** se o e-mail não estiver confirmado, se faltar o 2FA, se a conta estiver
     bloqueada ou se já existir outro proprietário. Nesses casos, explica o motivo e não muda nada.
   - **Passo 3** mostra quem tem papel: deve haver exatamente um proprietário.
4. **Entrar de novo.** Saia do site e entre de novo. A tela **Conta e acesso** passa a mostrar "proprietário".

Para outras pessoas: crie a conta do mesmo jeito e use o papel `visualizador`, `operador` ou `administrador`
(instruções no fim do arquivo SQL). Se alguém sair da equipe, tire o papel e encerre as sessões da pessoa no site.

## 10. Conferir

```bash
docker compose exec worker python -m palacio validate-binance    # "ok": true
docker compose exec worker python -m palacio healthcheck
docker compose logs -f worker                                     # Ctrl+C para sair; uma decisão por hora por ativo
```

No site, o topo deve mostrar **"Backend conectado"** e os 24 funcionários.

---

## Backups

**Automáticos:**
- um por dia em `/opt/palacio/backups`, guardando os 14 mais recentes (`BACKUP_HOURS` e `BACKUP_KEEP` no `.env`);
- para fazer um na hora: `bash deploy/backup.sh`.

**Eles ficam no mesmo servidor**: se o servidor for perdido, vão junto. Uma vez por semana, copie para fora. No
**seu computador**:

```bash
scp -r root@IP_DO_SERVIDOR:/opt/palacio/backups ./backups-palacio
```

O login (contas e 2FA) fica no Supabase, não nestes backups.

## Recuperação (restaurar um backup)

```bash
cd /opt/palacio
bash deploy/restaurar.sh                                         # lista os backups
bash deploy/restaurar.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump   # pede para digitar RESTAURAR
```

Antes de restaurar, ele guarda o estado atual num backup novo. A carteira simulada e o histórico voltam ao momento
do backup. Teste uma restauração ao menos uma vez, para saber que funciona.

**Servidor perdido por completo:**
1. Contrate outro servidor e refaça os passos 3 a 7. Mude o IP no DNS e use o mesmo `.env`, se você o guardou num
   gerenciador de senhas.
2. Copie a pasta de backups de volta para `/opt/palacio/backups`.
3. Rode `docker compose up -d --build` e depois `bash deploy/restaurar.sh backups/<o mais recente>.dump`.

## Atualização (sem perder dados)

```bash
cd /opt/palacio
bash deploy/atualizar.sh
```

O script, na ordem:
1. confere o `.env`;
2. faz um backup;
3. baixa o código novo da `main` dos **dois** repositórios (backend e site);
4. remonta e reinicia;
5. confere se a API voltou.

Os dados ficam em volumes do Docker e não são apagados. O script mostra a versão anterior de cada código.

**Voltar a versão anterior**, se algo der errado:

```bash
git checkout <versão anterior mostrada pelo script>                                    # backend
git -C /opt/palacio-quant-ai-frontend checkout <versão anterior do site>               # site, se mudou
docker compose up -d --build
```

Se os dados também tiverem sido afetados, restaure o backup feito pelo script. Para voltar a seguir a `main` depois
(`git checkout main`, e o mesmo no site), rode `bash deploy/atualizar.sh` de novo.

**Nunca rode** `docker compose down -v` (o `-v` apaga o banco) nem `docker volume rm`. Para parar sem apagar nada,
use `docker compose stop`. Antes de mudar a versão do PostgreSQL (`postgres:17`), peça ajuda: trocar a versão
principal exige migração.

## Comandos do dia a dia

| O que | Comando |
|---|---|
| Ver estado | `docker compose ps` |
| Ver o trabalho dos agentes | `docker compose logs -f worker` |
| Parar operações (emergência) | `docker compose exec worker python -m palacio halt` |
| Parar e fechar posições simuladas | `docker compose exec worker python -m palacio halt --liquidate` |
| Retomar | `docker compose exec worker python -m palacio resume` |
| Reiniciar tudo | `docker compose restart` |
| Métricas (Prometheus) | `docker compose --profile monitor up -d` e túnel `ssh -L 9090:127.0.0.1:9090 root@IP` → <http://localhost:9090> |

O Ubuntu instala sozinho as atualizações de segurança. Reinicie o servidor de vez em quando com `reboot`: tudo
volta sozinho.

---

## IA (opcional, tem custo)

Sem IA o sistema funciona: 18 agentes calculam e o Conselho decide **WAIT** (aguardar).

1. Crie uma chave no console do provedor, por exemplo <https://console.anthropic.com>.
   - **Defina lá também um limite de gasto mensal.**
2. No `.env`, preencha:
   - `ANTHROPIC_API_KEY=...`
   - `PALACIO_AI_MAX_DAILY_USD=2` (teto diário em dólares, que o servidor nunca ultrapassa).
3. Rode `docker compose up -d`.
4. No site, como proprietário com 2FA, abra a tela **Inteligências**:
   - marque **"Autorizo chamadas pagas"**;
   - defina o limite e salve;
   - escolha também o modelo de cada agente nessa tela.

Para desligar a IA na hora: desmarque a autorização, ou ponha `PALACIO_AI_MAX_DAILY_USD=0` e rode
`docker compose up -d`.

Outros provedores:
- variáveis: `OPENAI_API_KEY`, `GROK_API_KEY`, `GEMINI_API_KEY`;
- para usá-los, escolha a rota do agente (ex.: `openai:nome-do-modelo`);
- um modelo sem preço cadastrado fica bloqueado até você cadastrar o preço.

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

Preços usados: os de `config/models.yaml`, por milhão de tokens:
- Haiku 5.5: US$ 0,10 de entrada e 0,50 de saída;
- Sonnet 5.5: US$ 2 de entrada e 10 de saída.

**Confirme na página de preços do provedor antes de autorizar**, porque eles mudam. A conta é uma estimativa: o
gasto real aparece em `/api/costs` e na tela de custos.

O gasto nunca passa do **menor** destes valores:
- `PALACIO_AI_MAX_DAILY_USD`;
- o limite autorizado no site;
- o limite de cada agente.

Outras combinações:
- Haiku nos 6 agentes: uns US$ 2 a 4 por mês.
- Opus no lugar do Sonnet: uns US$ 45 a 80.
- Mais ativos ou candles mais curtos multiplicam o custo na mesma proporção (15 min = 4×).
