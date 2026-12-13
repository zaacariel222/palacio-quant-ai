# PROJECT_RECOVERY.md — Palácio Quant AI

**Projeto:** Palácio Quant AI — Palácio Digital
**Proprietário:** Isaac Ariel (GitHub: zaacariel222)
**Data desta recuperação:** 13/12/2026
**Método:** análise estática, somente leitura de texto pela API do GitHub, no repositório público `zaacariel222/palacio-quant-ai`. Nenhum código foi executado, nenhuma cópia local foi usada e nada foi alterado no repositório por este pesquisador. A criação da branch de pesquisa, registada na secção 1.1, foi feita fora desta análise, pelo agente principal, após aprovação do proprietário — este documento apenas a regista.
**Atualização (FASE 05, 13/12/2026):** a branch `muse/quant-research-lab` passou a existir (ver secção 1.1). O corpo original desta recuperação, escrito quando a branch ainda não existia, foi preservado; a mudança de estado está registada na secção 1.1 e no apêndice. Nenhum push foi feito a partir desta tarefa de pesquisa.
**Âmbito:** os 14 caminhos de documentação listados na tarefa, lidos um a um na revisão principal (`main`).

> Regra de leitura aplicada em todo este documento: uma afirmação só é tratada como
> "confirmada por esta análise" quando aparece no arquivo lido. Afirmações dos próprios
> documentos sobre testes, execuções ou integrações são registadas como **relatadas no
> documento**, e não como verificadas por esta análise, porque esta análise não executou
> nada. Quando um dado não foi verificado, isso está escrito explicitamente.

---

## 1. Contexto verificado (base fixa desta recuperação)

- **Repositório do backend:** `zaacariel222/palacio-quant-ai`, público.
- **Revisão principal (`main`):** commit `b1ca974` (13/12/2026, merge do PR nº 2, integração Lovable), conforme contexto verificado entregue para esta tarefa. É essa a revisão cujos arquivos foram lidos (os identificadores de conteúdo devolvidos pela API apontam para essa revisão).
- **Branches confirmadas (8), conforme verificação anterior por listagem de branches:**
  - `main` — `b1ca974`
  - `feat/base-simulacao` — `0ec38c57`
  - `integration/implantacao` — `014aa603`
  - `integration/lovable-frontend` — `ae1d020`
  - `integration/palacio-quant-core` — `84a54692`
  - `integration/palacio-quant-official` — `33cab58`
  - `muse/market-intelligence` — `e882f40`
  - `muse/3d-assets` — `f9d46dff`
- **`muse/quant-research-lab`: ver secção 1.1 (atualização de 13/12/2026).** No momento da recuperação inicial, a branch **não existia**; não foi criada por esta tarefa de pesquisa, e nenhum push, merge ou modificação da `main` foi feito por ela.
- **`claude/escritorio-3d-v2`: NÃO ENCONTRADA** na lista de branches verificada. Não se afirma que exista.
- **Frontend `zaacariel222/palacio-quant-ai-9174984f`: NÃO ACESSÍVEL / NÃO VERIFICADO.** Uma nova tentativa de leitura pela API nesta tarefa devolveu novamente 404 Not Found para o repositório. Consequência: nenhuma afirmação dos documentos sobre o frontend pôde ser reconfirmada contra o repositório do frontend nesta data. Os documentos do backend que citam o frontend (ver secção 3) são tratados como relato interno do backend, não como verificação do frontend.

### 1.1 Atualização — criação da branch de pesquisa (FASE 05, 13/12/2026)

- **A branch `muse/quant-research-lab` AGORA EXISTE.**
- **Origem:** criada a partir da `main` no commit `b1ca974`.
- **Referência:** `refs/heads/muse/quant-research-lab`.
- **Data:** 13/12/2026.
- **Como foi criada:** fora desta tarefa de pesquisa, pelo agente principal, após aprovação do proprietário. A verificação anterior — de que a branch não existia — permanece válida para o momento em que foi feita; o que mudou foi o estado posterior, agora registado aqui.
- **O que isto NÃO significa:** a criação da branch, por si só, não valida conteúdo nenhum, não aprova nenhum merge para a `main`, não publica o backend e não altera o frontend. O trabalho do Quant Research Lab continua em staging local em `~/workspace/quant-research-lab/`; os pushes, quando ocorrerem, serão feitos pelo agente principal via API, e não por esta tarefa.
- **Contagem atualizada:** às 8 branches verificadas antes junta-se agora esta 9.ª branch. A lista da secção 1 continua a ser o retrato do momento anterior à criação; a branch nova é a única alteração de estado registada nesta atualização.

---

## 2. Resultado da tentativa de leitura — o que existe e o que deu 404

Leitura feita caminho a caminho, pela API do GitHub, na revisão principal.

### Existem (10)

| Caminho | Resultado |
|---|---|
| `README.md` | Existe. Texto curto, de apresentação. |
| `CLAUDE.md` | Existe. Orientações permanentes do projeto. |
| `PROJECT_STATUS.md` | Existe. Estado datado de 13/12/2026. |
| `TECHNICAL_AUDIT.md` | Existe. Auditoria datada de 12/12/2026, com atualização sobre fases posteriores. |
| `INTEGRATION_REPORT.md` | Existe. Relatório de integração em duas partes. |
| `LOVABLE_FINAL_INTEGRATION.md` | Existe. Integração final com o frontend Lovable, atualizado em 13/12/2026. |
| `LOVABLE_CONNECTION_GUIDE.md` | Existe. Guia de conexão do Lovable. |
| `docs/IMPLANTACAO.md` | Existe. Guia de implantação passo a passo. |
| `docs/FRONTEND_INTEGRATION.md` | Existe, mas é apenas um apontador curto: diz que foi substituído pelo guia de conexão do Lovable e faz uma nota sobre um canal de mensagens. |
| `docs/risco.md` | Existe. Descrição do motor de risco. |

### Ausentes — 404 na API (4)

| Caminho | Resultado |
|---|---|
| `MARKET_DATA.md` | 404 — não existe no repositório nesta revisão. |
| `REALTIME_EVENTS.md` | 404 — não existe no repositório nesta revisão. |
| `SIMULATION_ENGINE.md` | 404 — não existe no repositório nesta revisão. |
| `DEPLOYMENT.md` | 404 — não existe no repositório nesta revisão. |

Verificação adicional, motivada por uma menção na auditoria: `docs/deployment.md` (minúsculas) também devolveu 404 nesta revisão. A auditoria menciona uma colisão entre `docs/deployment.md` e `docs/DEPLOYMENT.md` no Windows; **nenhum dos dois foi encontrado nesta revisão** — essa colisão, portanto, não foi confirmada aqui e fica registada como **não verificada** nesta data.

Consequência prática: não há, nos caminhos tentados, documento próprio e autónomo sobre dados de mercado, eventos em tempo real, motor de simulação ou implantação em inglês. Esses temas aparecem, de forma dispersa, dentro dos documentos existentes (sobretudo `CLAUDE.md`, `PROJECT_STATUS.md`, `LOVABLE_CONNECTION_GUIDE.md`, `docs/risco.md` e `docs/IMPLANTACAO.md`), e é a partir deles que são resumidos abaixo — sem presumir que exista um documento dedicado.

---

## 3. Documento a documento — o que afirma, e o grau de verificação

### 3.1 `README.md` — existe

**O que afirma:**
- Sistema multiagente de inteligência financeira da Palácio Digital: 24 agentes, hierarquia, motor de risco independente e corretora simulada.
- Somente simulação; não há envio de ordens reais; nada é recomendação de investimento.
- Já roda com dados públicos reais da Binance; ainda não foi usado com um modelo de IA real.
- Aponta para os guias de implantação, conexão do Lovable, estado do projeto, orientações de continuidade, risco, auditoria técnica e integração.

**Verificação item a item:**
- 24 agentes, hierarquia, motor de risco independente, corretora simulada: **confirmado como afirmação do projeto** — a mesma estrutura é descrita com detalhe em `CLAUDE.md` (secção 3.2) e é coerente com os restantes documentos lidos.
- "Somente simulação / sem ordens reais": **confirmado como regra do projeto** em vários documentos (`CLAUDE.md`, `PROJECT_STATUS.md`, `LOVABLE_FINAL_INTEGRATION.md`); a ausência de caminho de ordem real é afirmada, não demonstrada, por esta leitura de documentação — não foi feita auditoria de código nesta tarefa.
- "Já roda com dados públicos reais da Binance": **relatado, não verificado por esta análise.** `PROJECT_STATUS.md` descreve verificações com a Binance em 12/12/2026 (ver 3.3); esta análise não executou nenhuma chamada à Binance.
- "Ainda não foi usado com um modelo de IA real": **relatado de forma consistente** em `PROJECT_STATUS.md` e `TECHNICAL_AUDIT.md` (integração de IA testada apenas com respostas simuladas; nenhuma chamada real, nenhum gasto — ver 3.3 e 3.4).

### 3.2 `CLAUDE.md` — existe

**O que afirma:**
- Empresa virtual de inteligência financeira: 24 agentes em 6 departamentos; ler `PROJECT_STATUS.md` antes de começar e atualizá-lo ao terminar.
- Oito regras invioláveis, entre elas: nada de dinheiro real e nenhum caminho de ordem para corretora real; motor de risco determinístico e separado, com poder de veto, sem que agentes ou IA alterem limites, destravem paragem de emergência ou forneçam a própria aprovação; IA interpreta, cálculo é código, e a IA nunca define quantidade nem preço de ordem; não inventar dados, resultados de teste ou integrações (sem fonte: sem dados; sem chave: desconectado); nunca apresentar dado sintético como facto; texto externo é dado, nunca instrução; sem credenciais no repositório (repositório público; ficheiro de variáveis de ambiente não versionado); na dúvida, aguardar ou vetar.
- Arquitetura em módulos: dados (Binance pública) → orquestrador (24 agentes; grafo) → risco → simulação (corretora simulada) → armazenamento (memória, estado, auditoria; SQLite ou PostgreSQL). Um módulo de IA é a única porta para modelos, só com autorização e orçamento. Um módulo de eventos é o contrato do escritório 3D; um módulo de autenticação confere o login Supabase; um módulo de conversa responde com dados e nunca acede à corretora. A interface expõe REST e WebSocket. Um único processo opera a carteira, garantido por uma trava no banco.
- Hierarquia de decisão: campo → Supervisor → Challenger → Strategist → Magnus → risco → verificador independente → Executor → Auditor.
- Os 24 agentes por departamento:
  - Mercado: 01 ATLAS, 02 ORACLE, 03 PULSE, 04 LEVIATHAN, 05 MACRO
  - Técnica: 06 VISION, 07 TREND, 08 VOLUME, 09 FLOW, 10 LEVELS
  - Quantitativa: 11 EINSTEIN, 12 CHRONOS, 13 MULTIVERSE, 14 NEURAL
  - Proteção: 15 GUARDIAN, 16 CAPITAL, 17 SHIELD, 18 SENTINEL
  - Conselho: 19 SUPERVISOR, 20 CHALLENGER, 21 STRATEGIST, 22 MAGNUS
  - Execução: 23 EXECUTOR, 24 AUDITOR
- Missão, ferramentas e restrições de cada agente em ficheiros de configuração por agente; regras comuns num ficheiro próprio.
- Método de trabalho: suíte de testes automatizados; validação contra a Binance real; validação num clone limpo (o documento relata que um ficheiro de exclusão amplo já deixou um módulo inteiro fora do repositório); integração contínua como verificação com todas as dependências e contêineres; commits pequenos em branch própria; **sem commit ou merge na `main` sem pedido do proprietário**; existência de outras IAs no repositório (Muse, Lovable), com pedido de atualização prévia e de preservação do frontend do Lovable; documentação e mensagens em português.

**Verificação item a item:**
- Estrutura de 24 agentes / 6 departamentos e hierarquia: **confirmada como descrição do projeto** — é repetida, com os mesmos nomes e números, em `PROJECT_STATUS.md` e nos guias do Lovable; não foi verificada por inspeção do código-fonte nesta tarefa.
- Arquitetura em módulos e papéis (risco com veto, IA separada, eventos, autenticação, conversa sem acesso à corretora): **confirmada como descrição do projeto** nos termos do documento; a implementação efectiva de cada módulo **não foi verificada** por esta análise estática de documentação.
- Regras invioláveis: **existem como regras escritas**; o seu cumprimento no código **não foi verificado** aqui.
- Método de trabalho (testes, validação, integração contínua, clone limpo): **relatado no documento**; nenhum teste foi executado nesta tarefa, pelo que nenhum resultado de teste é confirmado por esta análise.

### 3.3 `PROJECT_STATUS.md` — existe (datado de 13/12/2026)

**O que afirma:**
- Backend oficial na `main`, com uma referência interna a um commit diferente do verificado (ver divergência abaixo). Integração com o frontend do Lovable na branch `integration/lovable-frontend`.
- Dinheiro real: não existe caminho no código. Backend ainda não publicado na internet.
- Integração com o frontend do Lovable em 13/12/2026: teste conjunto local (frontend numa revisão identificada no documento + este backend, login por servidor de autenticação de teste) em que agentes, eventos ao vivo, chat, paragem de emergência, reconexão e persistência funcionaram. Incompatibilidades e prompt para o Lovable no documento de integração final. Novidade: suporte a dois emissores de token (Lovable Cloud tem dois endereços).
- Verificado com serviço real em 12/12/2026: Binance, dados públicos (relógio, 299 candles de 1 h × 5 ativos sem lacunas, preços, livro) e WebSocket; API e trabalhador em processos separados (2 reuniões com dados reais, os 24 agentes, eventos recebidos ao vivo; trabalhador terminado à força voltou a operar em 28 s, sem repetir reunião nem mudar a carteira, com base local SQLite). Fontes Fear & Greed, blockchain.info, BLS e Treasury responderam; CoinDesk (limite de taxa) e Cointelegraph (DNS) falharam, e o agente ORACLE ficou sem notícias, registado como tal.
- Coberto só por testes automatizados: stop-loss, take profit, liquidação, duplicidade, verificação independente, reconciliação, trava de escritor único; login, papéis, autenticação em dois fatores e sessões, com chaves geradas no teste (nenhum projeto Supabase foi usado); IA: autorização, orçamento, modelos por agente (respostas simuladas; nenhuma chamada real, nenhum gasto); PostgreSQL, Redis, composição de contêineres, HTTPS/WSS local, reinício e backup: somente na integração contínua do GitHub.
- Quem usa IA: podem usar IA (hoje desconectados) — ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS; cálculo, estatística ou regras — os outros 18. Sem IA, ORACLE e PULSE usam regras sobre fontes públicas; os do Conselho ficam desconectados e a decisão é aguardar (ou regras fixas, com uma variável de ambiente de recurso registada no documento).
- Depende do proprietário (passo a passo em `docs/IMPLANTACAO.md`): servidor e DNS para o domínio da API (custo a aprovar); projeto Supabase, com papel de proprietário na primeira conta; domínio do Lovable para a lista de origens permitidas, e teste com o frontend real; chave de IA, limite diário e autorização no painel, se quiser IA; revisão dos limites de risco e decisão sobre o pedido de integração para a `main`.
- Próximos passos técnicos: dias de simulação contínua antes de julgar estratégias; cópia dos backups fora do servidor; envio dos alertas do Prometheus (hoje só aparecem nele); filtros de lote/tick; escalar a API além de um processo exige limite de chamadas partilhado.
- Custo de IA: estimativa da versão anterior, **não medida em uso real** — valores mensais por modelo apresentados no documento como estimativa, com preços consultados em 12/12/2026. A configuração atual mistura dois modelos; o gasto fica limitado pelo menor valor entre o limite diário e o orçamento do painel. Servidor não incluído.

**Verificação item a item:**
- **Divergência registada:** o documento afirma "backend oficial na `main`" seguido de um identificador de commit que **não é** o `b1ca974` verificado para a `main` nesta data. Isto sugere que o texto ficou desatualizado em relação ao merge mais recente, ou que se refere a outra linha de integração. Não se presume qual das referências está certa; fica registado como **divergência interna a esclarecer** antes de qualquer decisão baseada nesse identificador.
- Verificações com a Binance e teste conjunto local: **relatadas no documento, não verificadas por esta análise** (nenhuma chamada externa foi executada; o frontend citado não é acessível via API nesta data).
- Cobertura "só por testes automatizados": **relatada**; os testes em si **não foram executados nem revistos** aqui.
- Custos de IA: **estimativas declaradas como tal no próprio documento**; não são resultados medidos e não devem ser tratados como custo real.
- Dependências do proprietário: **registadas como pendências declaradas**, não como factos verificados (servidor, DNS, Supabase e chave de IA não foram confirmados por esta análise).

### 3.4 `TECHNICAL_AUDIT.md` — existe (datado de 12/12/2026, com atualização)

**O que afirma:**
- Auditoria comparativa entre duas implementações (Muse, numa revisão identificada, e Claude, numa branch e revisão identificadas), por leitura de código, testes de cada lado em separado e sondas executáveis.
- Resultados de testes relatados: uma implementação com 21 aprovados; a outra com 43 aprovados e 2 pulados localmente, e falha na integração contínua porque um ficheiro de exclusão excluía um módulo de dados — corrigido numa revisão posterior, com integração contínua verde.
- Os agentes usam IA? Na implementação Muse: não (existiam clientes de modelo simulado e de um provedor, mas nenhum agente os chamava). Na implementação Claude: existe integração para 6 agentes (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS), testada só com respostas simuladas; nenhuma chamada real foi feita, sem chaves.
- Catorze falhas confirmadas no código do Muse, classificadas por gravidade (várias de gravidade alta, ligadas a limites de exposição, validação de ordens, aprovação forjável, circuit breaker sem efeito, cálculo de resultados diários, bloqueio de venda, dados simulados registados como facto, normalização do agente NEURAL, API sem autenticação, adaptador de testnet com endereço livre, limites por omissão silenciosos, perda de estado no reinício, indicadores e composição com serviços não usados e senha padrão).
- Falhas do código do Claude encontradas na revisão e corrigidas (módulo fora do repositório, validação com cotação desatualizada, exceção de IA a derrubar o ciclo, verificação de saúde pública demasiado pesada, reavaliação de património, orçamento de tokens, perda de reuniões no WebSocket).
- Comparação por componente, com decisão de base (arquitetura, motor de risco, simulador, base de dados, agentes, prompts, indicadores, Monte Carlo, backtesting, API, WebSockets, Docker, testes, segurança e qualidade).
- Duplicação e incompatibilidades: todos os módulos centrais duplicados; conflitos em configurações de agentes, limites de risco, modelos, ficheiros de dependências, Docker e README; sem dependências circulares nas duas implementações.
- Testes do Muse que, segundo a auditoria, não provavam o que diziam (três exemplos).
- Atualização sobre fases posteriores (duas revisões identificadas): testes com 38 e depois 58 aprovados; doze falhas adicionais listadas, incluindo exposição acima do limite, ordem sem volatilidade/quantidade/preço, circuit breaker sem efeito, WebSocket sem ligação com uma versão de biblioteca, resultado realizado sem taxa de compra, candle em formação nos cálculos, API sem login, orçamento de IA só em memória, métricas de avaliação incorretas, julgamento de acerto sem horizonte fixo, colisão de nomes de ficheiros no Windows e um ficheiro 3D corrompido (texto codificado em vez de binário). A alegação de que a Binance funciona foi confirmada por execução própria da auditoria para REST, mas não para o cliente WebSocket do Muse com a versão testada; o serviço contínuo descrito pelo Muse corre noutra máquina e não foi verificado.

**Verificação item a item:**
- A auditoria **existe como documento** e é a fonte mais detalhada de falhas conhecidas; mas refere-se a revisões anteriores (`b1fbfcf`, `f69a727`, fases até `e882f40`), **não à revisão principal atual `b1ca974`**. Por isso, **nenhuma das falhas listadas pode ser afirmada, a partir deste documento, como presente ou ausente na `main` atual**.
- Os resultados de testes e as sondas são **relatados na auditoria**; não foram reproduzidos por esta análise.
- As decisões de integração registadas na auditoria (base Claude, limites conservadores, simulador mantido, etc.) são **coerentes** com o relatório de integração (secção 3.5); a sua aplicação efectiva na `main` atual **não foi verificada** por leitura de código nesta tarefa.
- O ponto sobre o ficheiro 3D corrompido e sobre a colisão de nomes no Windows são **relatos da auditoria**; os ficheiros em causa não foram inspeccionados nesta tarefa, e os ficheiros de implantação mencionados não existem na revisão atual (ver secção 2).

### 3.5 `INTEGRATION_REPORT.md` — existe

**O que afirma:**
- Primeira parte: branch `integration/palacio-quant-core`. O merge registado tem a implementação Muse como ancestral, com a árvore baseada no código auditado; os ficheiros do Muse continuam recuperáveis no histórico. Atenção: um pedido de integração desta branch para a `main` remove a árvore antiga do Muse.
- Portado do Muse: indicadores (lista de indicadores técnicos), agente FLOW (com livro de ofertas público), NEURAL (corrigido), cenários Monte Carlo de preço, correlação no ATLAS, rotas de interface (agentes, reuniões, carteira, auditoria, execução de ciclo, eventos por WebSocket), ficheiro de automação e cenários de teste.
- Não portado: provedores simulados de notícias, sentimento, on-chain e macro (geravam "factos" inventados); adaptador de testnet (sem uso, sem testes, com endereço livre; a refazer com host fixo); decisão final com aprovação embutida (aprovação podia ser forjada); PostgreSQL/Redis na composição (não usados); barramento de eventos em memória e base de agente (substituídos por auditoria persistida e pelo pipeline).
- Mudanças para quem usava a API do Muse: comando de arranque alterado; execução de ciclo exige token e usa dados reais da Binance, devolvendo a reunião já existente no mesmo candle; antes da primeira análise, a lista de reuniões vem vazia; eventos por WebSocket com novos tipos; com token configurado, o WebSocket exige o token como primeira mensagem.
- Versão oficial — `integration/palacio-quant-official`: parte de uma revisão identificada; os merges registam a linha `muse/market-intelligence` até `e882f40` como ancestral, mantendo a árvore auditada; outras branches já estavam contidas. Um pedido de integração para a `main` remove a árvore antiga do Muse (recuperável no histórico).
- Ideias do Muse integradas na versão oficial: fluxo WebSocket da Binance (reescrito, com horário da corretora e reconexão testada); fontes públicas (fonte fora do ar vira erro, nunca dado simulado); catálogo de 14 eventos (persistido, com cursor e entrega entre processos); carteira, avaliação por janela e scorecard (com custos e horizonte corrigidos); verificação numérica das respostas de IA (número sem origem vira aguardar); rotas de carteira, avaliação, eventos e tipo de inteligência, agora com login.
- Não portados na versão oficial: provedores simulados, motor de risco do Muse, reuniões extraordinárias (repetiriam decisões no mesmo candle), execução parcial, métricas por ciclo e ficheiros 3D (pertencem ao frontend, e o ficheiro está corrompido).
- Mudanças para quem já usava a API: tudo, excepto a verificação de saúde e a página do painel, exige login; sem login configurado a API responde com indisponibilidade de serviço; eventos por WebSocket com 14 tipos, começando com mensagem de ligação; a composição exige senha do banco; a carteira de uma base local anterior é importada se continuar no mesmo ficheiro; **não há migração automática de SQLite para PostgreSQL**.

**Verificação item a item:**
- O relatório **existe e descreve duas linhas de integração**; as revisões e merges citados são **relatados no documento** e não foram confirmados por inspeção do histórico nesta tarefa (além da lista de branches verificada na secção 1, que confirma a existência das branches citadas, mas não o conteúdo dos merges).
- O aviso de que um pedido de integração remove a árvore antiga é **importante para o Quant Research Lab**: qualquer trabalho futuro deve partir de branch própria e nunca presumir que a árvore antiga continue presente.
- A ausência de migração automática SQLite → PostgreSQL e a exigência de login são **afirmações do relatório**; não foram testadas aqui.
- O catálogo de 14 eventos é **coerente** com os guias do Lovable (secções 3.6 e 3.7); a implementação efectiva **não foi verificada** por leitura de código nesta tarefa.

### 3.6 `LOVABLE_FINAL_INTEGRATION.md` — existe (atualizado em 13/12/2026)

**O que afirma:**
- Integração final entre frontend Lovable e backend oficial. Backend na branch `integration/lovable-frontend` (a partir da `main` numa revisão identificada). Frontend auditado em modo de leitura numa revisão identificada; nenhum ficheiro do Lovable foi alterado. Só simulação.
- Ligação entre os dois: navegador → autenticação Lovable Cloud (e-mail, senha, dois fatores) → token de acesso; REST e WebSocket para o domínio da API; backend confere o token pelas chaves públicas do mesmo projeto; o papel vem de metadados da aplicação. Nenhum token permanente vai para o frontend; o token de API do painel fica só no servidor.
- Variáveis do frontend (públicas, já existentes num ficheiro de exemplo) e do backend (no servidor, nunca no Git), incluindo a novidade dos dois emissores de token, conferida em 13/12/2026 com duas chaves iguais nos dois endereços.
- Decisão de projeto de login: dois projetos — Lovable Cloud (o que o frontend já usa, com dois fatores) e um projeto Supabase próprio (vazio, 0 utilizadores, 0 tabelas, segundo o documento). Recomendação: usar o Lovable Cloud. Papel de proprietário atribuído por via administrativa no projeto, com nova autenticação para o token trazer o papel.
- Contratos usados pelo frontend, todos descritos como existentes no backend: conta/papel/permissões, escritório e 24 funcionários, tempo real (WebSocket com 14 eventos, pulsação periódica, erros tipificados, repetição de até 1000 eventos), chat individual, carteira simulada, reuniões e decisões, avaliação, risco, IA e custos, memória, pesquisa, mercado e indicadores. Erros sempre num formato tipificado.
- Onze incompatibilidades encontradas no teste real de 13/12/2026, com correções atribuídas ao backend (2 corrigidas: dois emissores; limite em falta numa rota) ou ao frontend (as restantes, incluindo sala de decisões a mostrar só a simulação local, eventos e última decisão vazios após recarregar, telas da carteira a usar só dados locais, botão de paragem do topo a parar só o simulador local, tela de risco com limites locais divergentes, contagem de agentes activos a contar o cadastro local, indicador de ligação sem estado do WebSocket, Enter no chat, e documentação do frontend desatualizada). O que já estava compatível é listado (rotas, nomes de campos, mapeamento dos 24 nomes, 14 eventos, reconexão, renovação de token, dois fatores, permissões e paragem de emergência).
- Resultado do teste conjunto local: ambiente com backend desta branch (API e trabalhador em processos separados, base local, dados reais da Binance) e frontend em modo de desenvolvimento; login com servidor de autenticação de teste local, sem conta real criada ou usada. Testes automáticos relatados (backend 127 aprovados, 7 pulados; frontend 46 aprovados). Login e papel, carregamento de 24 de 24 agentes, eventos ao vivo, chat com dados reais sem IA, paragem de emergência, queda e recuperação com reconexão, persistência após reinício, reuniões no backend (não mostradas na tela), carteira lida do backend (10.000 USDT virtuais — **não testado** com operação real: sem chave de IA o decisor final decide aguardar e nada é comprado). Login real no Lovable Cloud **não testado**: depende da conta do proprietário.
- Prompt para colar no Lovable com dez itens de correção, e lista de dependências do proprietário (confirmar projeto de login, servidor e DNS, variáveis no servidor, colar o prompt, chaves de IA e orçamento opcionais).

**Verificação item a item:**
- O documento **existe e é o registo mais completo da integração frontend–backend**; as suas afirmações sobre o frontend referem-se a uma revisão identificada do repositório do frontend, que **não é acessível via API nesta data (404)** — por isso, nenhuma delas pôde ser reconfirmada aqui.
- Os resultados do teste conjunto local (127 testes do backend, 46 do frontend, eventos, chat, paragem, reconexão, persistência) são **relatados no documento**; não foram reproduzidos por esta análise.
- O valor de 10.000 USDT virtuais é **o saldo inicial relatado** nesse teste; não é um resultado financeiro, não houve operação real testada, e não se infere daqui qualquer rentabilidade.
- As duas correções de backend assinaladas como feitas são **afirmações do documento**; a sua presença na `main` atual **não foi verificada** por leitura de código nesta tarefa.
- Os identificadores de projeto de login citados no documento são **transcritos como constam no documento**; não foram verificados contra nenhum painel, e não se deve usá-los como credencial — são apenas referências de configuração a confirmar pelo proprietário.

### 3.7 `LOVABLE_CONNECTION_GUIDE.md` — existe

**O que afirma:**
- Backend oficial na branch `integration/palacio-quant-official`. Somente simulação.
- URL da API e WebSocket: **ainda não publicadas** (previstas num domínio indicado); local indicado para desenvolvimento. Autenticação por token JWT do Supabase Auth. Contratos em tipos TypeScript, esquema JSON e documento de interface da API.
- Testado com o frontend do Lovable (revisão identificada) em 13/12/2026; resultados e prompt no documento de integração final.
- Variáveis de ambiente: no Lovable (podem ser públicas) e no servidor (ficheiro local, modelo num ficheiro de exemplo), com aviso explícito de **nunca** colocar no frontend: token de API do painel, chave de serviço do Supabase, chaves de IA ou senha do banco.
- Login: cadastro, senha, recuperação e dois fatores usam o Supabase diretamente; a API só confere o token. Papéis: uma conta nova não acede a nada até o proprietário definir o papel; o papel vale a partir do próximo token; um papel retirado continua no token já emitido até ele vencer (para cortar na hora, encerrar também a sessão). Tabela de permissões por papel (visualizador, operador, administrador, proprietário), incluindo: ver escritório/carteira/relatórios e conversar; conversar com IA; paragem de emergência; liquidar, rodar ciclo ou backtest (com dois fatores); configurar IA, ver auditoria, encerrar sessões de outros (com dois fatores); autorizar gasto com IA e definir preços (só proprietário, com dois fatores); retomar depois da paragem só no servidor.
- Cliente REST e rotas: escritório, eventos, estado/relatórios/histórico de agentes, chat, reuniões e decisões, carteira/ordens/histórico/património, avaliação por período, mercado e indicadores, risco e paragem de emergência, configuração de IA e custos, sessão e saúde do sistema. Rotas antigas sem prefixo continuam no formato anterior, agora com login. Exemplos de respostas com valores de uma instalação nova, sem IA (carteira inicial, estado do decisor final desconectado, chat em modo de dados com aviso de ausência de modelo).
- WebSocket do escritório 3D: token na primeira mensagem, nunca na URL; retoma a partir de um ponto; mensagens de controlo (ligação, pulsação, erro); retoma de no máximo 1000 eventos. Os 14 eventos, com o momento de cada um e sugestão de apresentação no escritório. Estados do agente. Entre ciclos não há atividade; não simular trabalho.
- Erros por código HTTP e código tipificado, com a ação recomendada em cada caso.
- Publicar o backend: passo a passo detalhado no guia de implantação; servidor Linux com Docker e portas web abertas (custo a aprovar); DNS; chaves JWT assimétricas no Supabase; ficheiro de variáveis no servidor e arranque com perfil público; certificado emitido pelo proxy; cópia da pasta de backups para outro lugar.
- Teste de conexão: verificação de saúde pública e de rotas autenticadas, com notas sobre o comportamento esperado no navegador e teste local com a Binance real.

**Verificação item a item:**
- "API ainda não publicada" é **consistente** com `PROJECT_STATUS.md`; a publicação efectiva **não foi verificada** aqui (nenhuma chamada ao domínio previsto foi feita).
- Rotas, eventos, papéis e erros são **descritos no guia**; a sua existência no código da `main` atual **não foi verificada** por leitura de código nesta tarefa.
- Os exemplos de respostas são **apresentados no guia como valores de uma instalação nova**; não foram reproduzidos nem confirmados por esta análise.
- As instruções de publicação remetem para `docs/IMPLANTACAO.md` (secção 3.8); o seu conteúdo é resumido aí, sem transcrição de comandos.

### 3.8 `docs/IMPLANTACAO.md` — existe

**O que afirma:**
- Guia de implantação para quem está a começar, para colocar o sistema no ar no domínio da API, sempre só em simulação.
- Requisitos: servidor virtual (pago, cerca de 1 hora de configuração), acesso ao DNS do domínio, projeto Supabase (há plano gratuito) e, se quiser IA, uma chave de API.
- Servidor recomendado: VPS Linux com Ubuntu LTS; tabela de mínimo e recomendado (CPU, memória, disco, sistema, localização), com justificações medidas em 12/12/2026 para 2 ativos e candles de 1 h (memória por processo, CPU por reunião, disco por reunião e por dia/ano, localização a evitar por restrições de acesso da Binance). Autenticação por chave SSH preferida a senha.
- Primeiro acesso e segurança básica no servidor; domínio (registo DNS); Supabase (projeto, e-mail activo, dois fatores, URLs de redireccionamento, chaves JWT assimétricas, sem copiar a chave de serviço); obtenção do código; configuração do ficheiro de variáveis (senha do banco e token do painel gerados localmente, URL do Supabase, segredo JWT só para projetos antigos, origens permitidas, domínio, limite de IA a zero por enquanto), com proteção do ficheiro; arranque com perfil público e verificação de saúde; conta de proprietário (criação, atribuição de papel por via administrativa, nova autenticação, dois fatores); conferência com a Binance real e verificação de saúde; ligação ao Lovable; ligação de IA (opcional, com custo; sem IA o sistema funciona e o Conselho decide aguardar); backups diários já ligados, guardados no mesmo servidor, com cópia externa recomendada semanalmente e teste de restauro; atualização sem perda de dados (backup antes, atualização só da `main` depois de aprovada, reconstrução, regresso a versão anterior se necessário), com avisos sobre operações destrutivas a nunca fazer; comandos do dia a dia (ver estado, ver trabalho, parar, retomar, reiniciar, métricas); atualizações de segurança do sistema aplicadas automaticamente.
- Consumo estimado dos 24 agentes: medido em 12/12/2026 num ciclo com dados reais da Binance e IA simulada (nenhuma chamada paga); base de 2 ativos e candles de 1 h (48 reuniões por dia); 18 agentes sem custo de IA, 3 com modelo mais leve e 3 com modelo mais pesado; medição de entrada por chamada e de saída; estimativa mensal apresentada em tabela.

**Verificação item a item:**
- O guia **existe e é o documento de implantação de referência**; `LOVABLE_CONNECTION_GUIDE.md` remete para ele.
- As medições de recursos e de consumo são **relatadas como medições de 12/12/2026**; não foram reproduzidas por esta análise. A estimativa de custo de IA é **estimativa**, não custo medido em uso real.
- **Limitação de leitura:** a cópia devolvida pela API nesta sessão foi exibida até à altura da tabela de estimativa de consumo; os trechos finais do ficheiro não foram transcritos nesta recuperação. Nada do que está após esse ponto é afirmado aqui.
- Nenhum passo de implantação foi executado, nenhum servidor foi contratado e nenhum custo foi aprovado nesta tarefa.

### 3.9 `docs/FRONTEND_INTEGRATION.md` — existe (apontador curto)

**O que afirma:** apenas que foi substituído pelo guia de conexão do Lovable, e uma nota de que um canal de mensagens continua a enviar a ata completa de cada reunião nova.

**Verificação:** conteúdo integral lido; não é um guia autónomo. Quem procurar a integração com o frontend deve usar `LOVABLE_CONNECTION_GUIDE.md` e `LOVABLE_FINAL_INTEGRATION.md`. A afirmação sobre o canal de mensagens **não foi verificada** contra o código nesta tarefa.

### 3.10 `docs/risco.md` — existe

**O que afirma:**
- Motor de risco determinístico e separado dos agentes; limites num ficheiro de configuração (provisórios, só simulação).
- Caminho de uma ordem: (1) duplicidade — recusa o mesmo identificador de decisão ou a mesma chave de ativo/intervalo/candle/ação, inclusive após reinício; (2) motor — cotação recente, volatilidade, exposição projetada com taxas, perda diária, drawdown, sequência de perdas, paragem; (3) projeção — calcula a carteira depois da ordem, sem alterar a atual; (4) verificação independente — recalcula os limites sobre o resultado e confere se a aprovação é desta decisão, recente e sem alteração (um defeito no motor não basta para a ordem passar); (5) gravação de ordem, execução, carteira, auditoria e eventos numa só transação.
- Saídas automáticas: stop-loss de 3% e take profit de 6% sobre o custo médio, gravados na abertura da posição; monitor periódico com preço do fluxo em tempo real ou via REST; funciona em paragem; a execução usa o preço disponível (num salto, a perda pode passar de 3%); cotação com mais de 60 s nunca dispara saída; sem preço, sai um evento de paragem do sistema e a posição continua aberta.
- Paradas e recuperação: paragem de emergência bloqueia compras; vender continua permitido; retomar só no servidor, com recusa se a carteira não fechar com as execuções; ao iniciar, caixa e posições são recalculados a partir das execuções e divergência aciona paragem; só um processo opera a carteira (trava no banco); se cair, outro assume.
- Limitações declaradas: sem filtros de lote/tick nem execução parcial na simulação ao vivo; motor e verificador correm no mesmo processo (execução real exigiria serviço separado); a auditoria deteta alteração no meio da trilha, não o corte do final; o stop simulado depende do sistema ligado (não há ordem registada em corretora).

**Verificação item a item:**
- A descrição do motor e do verificador independente é **a descrição de referência do projeto**; a implementação efectiva de cada passo **não foi verificada** por leitura de código nesta tarefa.
- Os valores de stop-loss (3%) e take profit (6%) e os limites citados são **valores declarados no documento e na configuração referida**; os limites são descritos como provisórios e só para simulação.
- As limitações são **declaradas no próprio documento** e devem ser tratadas como limitações conhecidas, não como descobertas desta análise.
- Este documento **não cobre** os temas dos ficheiros ausentes (`MARKET_DATA.md`, `REALTIME_EVENTS.md`, `SIMULATION_ENGINE.md`): não é um documento sobre dados de mercado, eventos ou simulador em geral, apenas sobre risco.

---

## 4. Estrutura geral do projeto — só na medida confirmada pelos ficheiros lidos

| Elemento | Estado nesta recuperação |
|---|---|
| 24 agentes em 6 departamentos | Confirmado como estrutura descrita em `CLAUDE.md`, `PROJECT_STATUS.md` e guias do Lovable (nomes e números listados na secção 3.2). Implementação por agente **não verificada** aqui. |
| Departamentos (Mercado, Técnica, Quantitativa, Proteção, Conselho, Execução) | Confirmado como estrutura descrita (secção 3.2). |
| Backend Python / FastAPI | Afirmado nos documentos (a auditoria compara implementações e cita a framework em falta num ambiente de testes; os guias descrevem rotas REST). A stack exacta na `main` atual **não foi verificada** por leitura de código nesta tarefa. |
| WebSocket (tempo real, 14 eventos) | Descrito com detalhe nos guias do Lovable e no relatório de integração; catálogo de 14 eventos listado. Funcionamento efectivo **não verificado** aqui. |
| PostgreSQL | Descrito como base de dados do sistema (em `CLAUDE.md` como alternativa ao SQLite; no relatório de integração com exigência de senha e sem migração automática a partir de SQLite). Cobertura de testes de PostgreSQL descrita como só na integração contínua (`PROJECT_STATUS.md`). Funcionamento efectivo **não verificado** aqui. |
| Redis | Mencionado nos documentos; a auditoria e o relatório registam que, numa das linhas, a composição subia serviços que o código não usava. O estado actual de uso do Redis na `main` **não foi verificado** aqui. |
| Docker / composição de contêineres | Descrito como forma de execução e publicação nos guias; a auditoria compara as configurações de contêineres das duas linhas. Funcionamento efectivo **não verificado** aqui. |
| Supabase Auth (login, papéis, dois fatores) | Descrito com detalhe nos guias do Lovable e no estado do projeto. Projeto real e configuração efectiva **não verificados** aqui. |
| Motor de risco (determinístico, com veto e verificador independente) | Descrito em `CLAUDE.md` e em `docs/risco.md` (secção 3.10). Implementação efectiva **não verificada** aqui. |
| Simulador / corretora simulada | Descrito como componente da arquitetura (`CLAUDE.md`) e nas regras de simulação. Não existe documento próprio `SIMULATION_ENGINE.md` (404). Detalhes de implementação **não verificados** aqui. |
| Binance pública (dados de mercado) | Dados públicos descritos como fonte; verificações relatadas em `PROJECT_STATUS.md` (12/12/2026). Nenhuma chamada à Binance foi feita nesta análise — **não verificado** aqui. |
| Backtesting | Citado na auditoria como componente comparado (com ordem na abertura seguinte, custos e validação temporal) e nas rotas de pesquisa dos guias. Implementação e resultados **não verificados** aqui. |
| Monte Carlo | Citado na auditoria e no relatório de integração (cenários de preço e de operações, complementares). Resultados **não verificados** aqui; nenhum número de simulação é apresentado nesta recuperação. |
| Escritório 3D / eventos | Contrato de eventos descrito nos guias; ficheiro 3D referido na auditoria como corrompido numa branch (`muse/3d-assets`). Estado actual **não verificado** aqui. |

**Não há, nesta recuperação, nenhum resultado financeiro, trade ou métrica de desempenho verificada.** O saldo inicial virtual de 10.000 USDT é um valor de configuração/teste relatado nos documentos, não um resultado.

---

## 5. Divergências e pontos a esclarecer antes de avançar

1. **Identificador da `main` em `PROJECT_STATUS.md` ≠ `b1ca974` verificado.** Esclarecer qual a revisão de referência antes de citar o estado do projeto.
2. **Auditoria de 12/12/2026 refere revisões anteriores, não a `main` atual.** As falhas listadas não podem ser dadas como presentes ou ausentes em `b1ca974` sem nova leitura de código (fora do âmbito desta tarefa de recuperação documental).
3. **Quatro documentos esperados não existem** (`MARKET_DATA.md`, `REALTIME_EVENTS.md`, `SIMULATION_ENGINE.md`, `DEPLOYMENT.md`). Se o Quant Research Lab precisar desses temas, terá de os reconstruir a partir dos documentos existentes e de leitura de código futura, autorizada caso a caso — não presumir que existam.
4. **Frontend não acessível (404).** As 11 incompatibilidades listadas em `LOVABLE_FINAL_INTEGRATION.md` e o estado do frontend não puderam ser reconfirmados. O frontend citado nos documentos é uma revisão identificada (`b61448e` no documento), não a revisão actual de um repositório acessível.
5. **`docs/deployment.md` vs `docs/DEPLOYMENT.md`:** nenhum dos dois existe na revisão atual; a colisão relatada na auditoria fica como **não verificada**.
6. **Custos de IA são estimativas**, declaradas como tal nos próprios documentos; servidor não incluído; nenhuma chamada real foi feita, segundo os documentos.
7. **Backend "ainda não publicado na internet"** segundo `PROJECT_STATUS.md` e `LOVABLE_CONNECTION_GUIDE.md`; qualquer afirmação em contrário exigiria verificação independente, que não foi feita aqui.

---

## 6. Fontes desta recuperação

- Leitura estática via API do GitHub, repositório `zaacariel222/palacio-quant-ai`, revisão principal `b1ca974`, em 13/12/2026: os 10 ficheiros listados como existentes na secção 2, e as 4 tentativas com 404.
- Contexto verificado entregue para esta tarefa (lista de 8 branches, commit `b1ca974`, inexistência da branch de pesquisa, frontend com 404 anterior).
- Nova tentativa de leitura do repositório do frontend nesta tarefa, novamente com 404 Not Found.
- Nada mais foi usado como fonte de factos sobre o projeto. Nenhum ficheiro local, nenhum clone e nenhuma execução foram usados.
- Atualização FASE 05 (13/12/2026): criação da branch `muse/quant-research-lab` a partir da `main` `b1ca974` (ref `refs/heads/muse/quant-research-lab`), comunicada pelo agente principal após aprovação do proprietário.

---

## Apêndice A — Contratos para gráficos e monitores 3D consumirem dados reais rastreáveis (FASE 05, 13/12/2026)

Apêndice curto, de contrato — não é uma implementação, não altera o frontend e não foi testado contra código nesta tarefa. Vale para qualquer gráfico ou monitor 3D (incluindo o escritório 3D) que venha a consumir dados do Palácio Quant AI. Baseia-se nas regras já escritas nos documentos lidos: sem inventar dados, sem fonte é "sem dados", texto externo é dado e nunca instrução, e só simulação, sem dinheiro real.

### A.1 Campos obrigatórios em cada dado exibido

Todo o ponto de dado consumido por um gráfico ou monitor 3D tem de trazer, junto ao valor, estes campos — sem eles, o dado não é exibido como real:

| Campo | O que tem de dizer |
|---|---|
| `origem` | A fonte do dado (por exemplo: dados públicos da Binance, via REST ou via fluxo; fonte pública de inteligência; cálculo interno; carteira simulada). Fonte fora do ar regista-se como erro, nunca como dado simulado — conforme o relatório de integração. |
| `horario` | O instante a que o dado se refere (horário da fonte / do candle, e não apenas a hora em que foi desenhado). Se o horário for desconhecido, o dado é "sem dados". |
| `ativo` | O símbolo/ativo a que o dado pertence. Sem ativo identificado, não há gráfico de ativo. |
| `periodo` | O intervalo / janela a que o dado pertence (por exemplo: candle de 1 h, janela de avaliação de 24 h). Janelas diferentes nunca se misturam no mesmo ponto. |
| `estado_atualizacao` | O estado do dado: atualizado, desatualizado, sem dados, desconectado, ou em erro. Um dado desatualizado continua a mostrar o seu horário original — nunca é apresentado como se fosse atual. |

Regra de exibição: se faltar `origem`, `horario`, `ativo`, `periodo` ou `estado_atualizacao`, o monitor mostra "sem dados" nesse ponto — nunca um valor sem rótulo.

### A.2 Separação entre dados reais, carteira virtual e histórico

Três naturezas de informação, três tratamentos — nunca misturados no mesmo valor ou no mesmo rótulo:

- **Dados reais de mercado:** preços, candles, livro de ofertas e fontes públicas, com `origem` e `horario` da fonte. São os únicos dados que podem ser apresentados como "mercado".
- **Carteira virtual:** saldo, posições, resultados e património da simulação (saldo inicial virtual de 10.000 USDT, relatado nos documentos). Tem de ser sempre identificada como **simulação / virtual**, em cada tela que a mostre. Nunca é apresentada como dinheiro real, nem como resultado obtido.
- **Histórico:** reuniões, decisões, eventos e relatórios passados, cada um com o seu instante e a sua sequência. O histórico é registo do que aconteceu; não é previsão nem é dado de mercado atual. A repetição de eventos (por exemplo, ao reconectar) usa o ponto de retoma registado, sem duplicar nem reordenar o passado.

Um gráfico mostra uma natureza de cada vez, ou separa-as visualmente com rótulos explícitos. Uma decisão do Conselho, um preço de mercado e um saldo virtual nunca partilham o mesmo número sem identificação da natureza.

### A.3 Regra de ouro — dado indisponível nunca vira valor fictício

- **Se o dado não chegou, está desatualizado, a fonte falhou ou a IA está desconectada: mostra-se "sem dados"** (ou o estado correspondente), com o motivo quando conhecido — tal como os documentos registam que a falha de fontes deixou o agente sem notícias, e assim foi registado.
- **Nunca substituir um dado indisponível por um valor inventado, estimado, interpolado sem rótulo, ou copiado de outro ativo/período, e apresentá-lo como real.** Um valor de preenchimento, se existir por algum motivo, tem de ser rotulado como preenchimento/sintético e nunca pode alimentar decisões, avaliações ou a carteira.
- **Sem IA, sem fingimento:** os agentes do Conselho desconectados decidem aguardar; o monitor mostra "desconectado / aguardando", e não uma análise inventada.
- **Sem animação de trabalho falso:** entre ciclos não há atividade; o escritório fica em repouso em vez de simular trabalho — conforme o guia de conexão.
- **Erros são informação, não lacunas a tapar:** falha de fonte, token expirado, sessão encerrada ou paragem de emergência aparecem como tal, com o seu código/estado, e não são escondidos por um valor plausível.

### A.4 O que este apêndice não faz

Não define rotas, formatos de mensagem nem código; não altera o contrato de eventos já descrito nos guias (14 eventos); não autoriza nenhuma chamada paga, nenhuma chave nova e nenhuma modificação do frontend. Qualquer implementação futura destes contratos precisa de autorização própria, arquivo por arquivo e operação por operação, nos termos da revisão de segurança que acompanha esta recuperação.

---

*Documento produzido pelo Quant Research Lab, 13/12/2026, por análise estática de documentação. Sem execução de código, sem modificação do repositório. Atualização FASE 05: registo da criação da branch `muse/quant-research-lab` e Apêndice A.*
