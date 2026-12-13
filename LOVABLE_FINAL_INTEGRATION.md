# Integração final: frontend Lovable + backend oficial

Atualizado em 13/12/2026. Backend: branch `integration/lovable-frontend` (a partir da `main` 33cab58).
Frontend auditado em modo de leitura: `palacio-quant-ai-9174984f`, commit `b61448e`. Nenhum arquivo do Lovable
foi alterado.

**Só simulação.** Não existe caminho para dinheiro real no backend, e o frontend não deve criar nenhum.

## 1. Como os dois se ligam

```
Navegador (quant.palaciododigital.com.br)
  ├─ Supabase Auth do proprietário (e-mail, senha, 2FA) ──> access_token (JWT ES256)
  ├─ REST  https://api.quant.palaciododigital.com.br/api/...   Authorization: Bearer <access_token>
  └─ WSS   wss://api.quant.palaciododigital.com.br/ws/events   1ª mensagem: {"token","after"}
Backend: confere o token pelas chaves públicas (JWKS) do MESMO projeto; o papel vem de app_metadata.palacio_role.
```

Nenhum token permanente vai para o frontend. O `PALACIO_API_TOKEN` fica só no servidor.

## 2. Variáveis

Atualizado em 13/12/2026 (implantação). O site roda no próprio servidor e o login usa o **Supabase do proprietário**.
Todos os valores ficam no `.env` do servidor; o modelo explicado está em `.env.example`.

### Site (públicas: ficam visíveis no navegador)
| Variável | Produção |
|---|---|
| `VITE_PALACIO_API_URL` | `https://api.quant.palaciododigital.com.br` |
| `VITE_PALACIO_WS_URL` | não usar (o site deriva `wss://…` do endereço da API) |
| Login | projeto oficial `oixtjkcognixmnlqncrr`, já no código (`src/services/supabase.ts`, branch `claude/supabase-oficial`) |
| `VITE_PALACIO_SUPABASE_URL` / `_PUBLISHABLE_KEY` | vazias; só para apontar outro projeto em testes |

O `.env` do repositório do Lovable continua apontando para o Lovable Cloud, mas o login não o usa mais: o site, a prévia
do Lovable e a imagem do servidor entram todos no projeto oficial. Contas antigas do Lovable Cloud não acessam o backend.

### Backend
| Variável | Valor |
|---|---|
| `SUPABASE_URL` | `https://oixtjkcognixmnlqncrr.supabase.co` |
| `SUPABASE_JWT_ISSUERS` | vazio |
| `PALACIO_CORS_ORIGINS` | `https://quant.palaciododigital.com.br` (a prévia do Lovable só se quiser, e ela não conseguirá entrar) |
| `PALACIO_DOMAIN` / `PALACIO_FRONTEND_DOMAIN` | `api.quant.palaciododigital.com.br` / `quant.palaciododigital.com.br` |
| `PALACIO_REQUIRE_MFA` | `1` |

`SUPABASE_JWT_ISSUERS` continua disponível caso um dia o login volte para o Lovable Cloud, que responde por dois
endereços com as mesmas chaves (conferido em 13/12/2026: duas chaves EC ES256).

## 3. Projeto de login: decisão

Há dois projetos:
- **Lovable Cloud** (`rsckkvgxhnfmmvincyaf`): usado pela prévia do Lovable.
- **Supabase próprio** (`oixtjkcognixmnlqncrr`): vazio, com chaves ES256.

**Decisão: o Supabase próprio.** É o pedido do proprietário registrado pelo Lovable em 13/12 (`roadmap.md`). O
frontend já foi preparado para isso: desde `b953acb`, `src/services/supabase.ts` cria o próprio cliente e funciona com
qualquer projeto. O proprietário tem acesso total ao projeto (SQL, usuários, 2FA). Como o backend aceita só esse
projeto, não há cadastro duplicado.

Papel do proprietário: use `deploy/proprietario.sql`. Ele confere antes de aplicar e só aplica com:
- exatamente uma conta com o e-mail;
- e-mail confirmado;
- 2FA ativo;
- conta não bloqueada;
- nenhum outro proprietário.

O passo a passo está em `docs/IMPLANTACAO.md`, passo 9. O usuário não consegue alterar `app_metadata` sozinho.

## 4. Contratos usados pelo frontend (todos existem no backend)

| Uso | Rota |
|---|---|
| Conta, papel, permissões | `GET /api/auth/me`, `GET /api/auth/sessions`, `DELETE /api/auth/sessions/{id}`, `POST /api/auth/logout` |
| Escritório e 24 funcionários | `GET /api/office` → `{seq, environment, agents}`; `GET /api/office/events?after=&limit=` |
| Tempo real | `WS /ws/events`: `connected` (agentes + seq), 14 eventos, `heartbeat` a cada 15 s, `error {code,message}`; replay de até 1000 eventos a partir de `after` |
| Chat individual | `GET /api/agents/{nome}/history`, `POST /api/agents/{nome}/chat` |
| Carteira simulada | `GET /api/wallet`, `/api/orders?limit=`, `/api/history?limit=`, `/api/performance?limit=` |
| Reuniões e decisões do MAGNUS | `GET /api/meetings?limit=` (≈50 KB por reunião: use limite pequeno), `GET /api/decisions?limit=` |
| Avaliação | `GET /api/evaluation/{1h,24h,7d,30d,90d}` |
| Risco | `GET /api/risk` → `{limits, halted, liquidating}`; `POST /api/risk/emergency-stop {liquidate}` (operador com 2FA) |
| IA e custos | `GET /api/costs`, `GET /api/ai/config`, `PUT /api/ai/agents/{nome}`, `PUT /api/ai/budget` |
| Memória | `GET /api/memory/{nome}` |
| Pesquisa | `GET /api/strategies`, `GET /api/simulations`, `POST /api/simulations/backtest` |
| Mercado | `GET /api/market/{símbolo}`, `GET /api/indicators/{símbolo}` |

Erros sempre como `{code, message}`: `token_expired`, `session_revoked`, `session_expired`, `mfa_required`,
`forbidden`, `invalid_token` etc. (a tabela `failureOf` do frontend já cobre).

## 5. Incompatibilidades encontradas (teste real, 13/12/2026)

| # | O que acontece | Onde | Correção |
|---|---|---|---|
| 1 | Backend aceitava um só emissor; o Lovable Cloud tem dois endereços | backend | **corrigido**: `SUPABASE_JWT_ISSUERS` |
| 2 | Sala de decisões (`/decisoes`) roda só a simulação local; as reuniões do backend não aparecem (havia 7 decisões no servidor e a tela mostrava "nenhuma") | frontend | listar `/api/meetings?limit=10` e `/api/decisions?limit=20` quando o backend estiver conectado |
| 3 | Depois de recarregar a página, "Eventos recebidos" e "Última decisão do MAGNUS" voltam vazios: o WebSocket começa no `seq` atual | frontend `store.ts` | ao conectar, buscar `/api/office/events?after=<seq-200>` (só histórico, sem animar) e `/api/decisions?limit=1` |
| 4 | Topo da Carteira, Ordens, Operações, Avaliação e curva de patrimônio usam só dados locais; `fetchOrders`, `fetchHistory`, `fetchPerformance` e `fetchEvaluation` existem mas nenhuma tela os chama | frontend | com backend conectado, essas telas leem do backend; o simulador local fica identificado como "modo local" |
| 5 | Botão "PARAR SISTEMA" do topo para só o simulador local (conferido: o backend continuou `halted:false`); a parada do backend fica só em `/risco`. O topo não mostra quando o backend está parado | frontend | com backend conectado, o botão do topo chama `POST /api/risk/emergency-stop` (com a mesma confirmação) e mostra "SISTEMA PARADO" quando `backend.halted` |
| 6 | Tela de Risco permite "Salvar limites" locais diferentes dos do servidor (ex.: exposição 50% local × 30% no backend) | frontend | com backend conectado, mostrar `/api/risk.limits` só para leitura; limites mudam apenas no servidor |
| 7 | "Agentes ativos 19 de 24" conta o cadastro local (5 marcados como pendentes); o backend reconhece 24 de 24 | frontend | usar o estado dos agentes de `/api/office` quando conectado |
| 8 | Com a API fora do ar, o topo seguiu "Backend conectado" por vários segundos | frontend | exibir também o estado do WebSocket (`realtime`: reconectando/recusado) no indicador do topo |
| 9 | No chat, Enter quebra linha em vez de enviar | frontend (menor) | Enter envia, Shift+Enter quebra linha |
| 10 | `AGENTS.md` e `FRONTEND_STATUS.md` dizem que não há login Supabase, que existe um proxy com `PALACIO_API_TOKEN` e que o chat é nulo; o código atual faz o contrário | frontend (docs) | atualizar os dois arquivos |
| 11 | `/api/history` não tinha limite | backend | **corrigido**: `?limit=` (padrão 500) |

O que já estava compatível: rotas, nomes de campos (`contracts.ts`), mapeamento dos 24 nomes, os 14 eventos,
reconexão com `after`, renovação de token, 2FA, permissões por papel e parada de emergência em `/risco`.

## 6. Resultado do teste conjunto local

Ambiente: backend desta branch (API e trabalhador em processos separados, SQLite, dados reais da Binance), frontend
`b61448e` com `vite dev`. O login usou um **servidor de autenticação de teste local** (`https://localhost:8443`, chaves
ES256 geradas na hora), no lugar do Lovable Cloud: nenhuma conta real foi criada nem usada.

| Teste | Resultado |
|---|---|
| Testes automáticos | backend 127 passaram, 7 pulados (PostgreSQL/Redis, rodam no CI); frontend 46 passaram |
| Login e papel | token aceito pela JWKS via HTTPS; `/api/auth/me` = proprietário com 2FA |
| Carregar agentes | 24 de 24 reconhecidos; prédio 3D e painel do funcionário com "Conectado ao backend" |
| Eventos ao vivo | eventos das reuniões e `system_halted` chegaram pelo WebSocket e apareceram no histórico do funcionário |
| Chat | pergunta ao VISION respondida com dados reais (sem IA, avisado na tela); histórico guardado no servidor |
| Parada de emergência | pela tela `/risco`: `POST /api/risk/emergency-stop` 200, evento recebido, aviso "Operações bloqueadas" |
| Queda e recuperação | API derrubada e religada: WebSocket reconectou sozinho e voltou a receber eventos |
| Persistência | parada continuou ativa após reiniciar a API; sessão e chat continuaram após recarregar o navegador |
| Reuniões | ocorreram no backend (candles de 1 min, só no teste), mas a tela de reuniões não as mostra (item 2) |
| Carteira | lida do backend (10.000 USDT). **Não testado** com operação real: sem chave de IA o MAGNUS decide WAIT e nada é comprado |
| Login real no Lovable Cloud | **não testado**: depende da sua conta |

## 7. Prompt para colar no Lovable

```
Integração com o backend oficial do PALÁCIO QUANT AI (somente simulação, sem dinheiro real). Não crie nenhum
caminho de execução real, não guarde tokens permanentes no frontend e não altere src/integrations/supabase/*,
supabase/migrations/ nem arquivos gerados. Mantenha o modo local funcionando quando o backend não estiver
conectado. Quando backend.state === "conectado":

1. Sala de decisões (/decisoes): mostre as reuniões do backend com GET /api/meetings?limit=10 (tópico, horário,
   participantes, decisão do MAGNUS com action, symbol, rationale, evidence e uncertainties, risk_approved e
   risk_reasons) e o histórico com GET /api/decisions?limit=20. Atualize ao receber meeting_completed. O
   simulador local fica identificado como "Modo local".
2. Em src/lib/store.ts, ao conectar: busque GET /api/office/events?after=<max(0, seq-200)> e GET
   /api/decisions?limit=1 para preencher "Eventos recebidos" e "Última decisão do MAGNUS" depois de recarregar a
   página. Esses eventos entram só no histórico, sem animação.
3. Carteira, Ordens, Operações e Avaliação: use fetchPortfolio, fetchOrders, fetchHistory, fetchPerformance e
   fetchEvaluation (já existem em src/services). Mostre "sem dados" quando a lista vier vazia; nunca invente
   valores.
4. Botão PARAR SISTEMA do topo: com o backend conectado, chame backendStop (POST /api/risk/emergency-stop), com
   a mesma confirmação da tela /risco, e mostre "SISTEMA PARADO" quando backend.halted for true. A retomada
   continua só no servidor.
5. Tela de Risco: com o backend conectado, mostre os limites de GET /api/risk somente para leitura e esconda
   "Salvar limites".
6. "Agentes ativos": conte pelo estado dos agentes vindos de /api/office.
7. Indicador do topo: mostre também o estado do WebSocket (backend.realtime: reconectando, recusado).
8. Chat: Enter envia, Shift+Enter quebra linha.
9. Atualize AGENTS.md e FRONTEND_STATUS.md: o login é pelo Supabase do proprietário (e-mail, senha e 2FA), o token de
   acesso vai no cabeçalho Authorization e na 1ª mensagem do WebSocket, não existe proxy com PALACIO_API_TOKEN e
   o chat usa /api/agents/{nome}/chat.
10. Variáveis de produção: VITE_PALACIO_API_URL=https://api.quant.palaciododigital.com.br (WebSocket derivado
    em wss://).

Rode os testes (vitest) e acrescente testes para os itens 2, 4 e 5.
```

## 8. Depende do proprietário

Passo a passo completo em `docs/IMPLANTACAO.md`.

1. **Supabase próprio:** desligar o cadastro público, conferir o TOTP, configurar o Site URL e o redirect
   `/nova-senha`, e copiar a chave publicável (passo 2).
2. **Servidor:** contratar um Ubuntu 24.04 (mínimo 2 vCPU, 2 GB e 40 GB; custo só com sua aprovação). DNS: registros
   A `quant` e `api.quant` para o IP do servidor (passo 3).
3. **Deploy key só de leitura** do repositório do site, depois `deploy/instalar.sh` e as três linhas do `.env`
   (passos 5 a 7).
4. **Conta de proprietário:** criar a conta, ativar o 2FA no site e rodar `deploy/proprietario.sql` (passo 9).
5. **Ajustes do frontend** da seção 7: colar o prompt no Lovable quando houver créditos, ou pedir a outra sessão do
   Claude que os faça direto no repositório.
6. **Chaves de IA e orçamento:** opcional; sem elas o MAGNUS decide WAIT.
