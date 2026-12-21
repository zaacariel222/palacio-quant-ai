# Experiência do fundador: acompanhar tudo pelo celular

> Somente simulação. Análise de leitura do código e das telas; o frontend (`fe-integ/src/screens`, `components/pq/BackendCentral.tsx`) foi só lido, **não executado, nem em tela de celular**. Portanto, qualquer afirmação sobre aparência, rolagem ou legibilidade no celular é **NÃO VERIFICADA**. Afirmações sobre "a tela lê o campo X" foram conferidas por busca no código.
> Não inventei indicador: cada linha aponta rota e campo existentes ou diz que não existe.

## 1. Conclusão primeiro

* **O sistema já tem a maior parte dos dados que o dono precisa; falta a síntese.** O dono precisa percorrer a Central inteira (alertas em texto, proteções, agentes um a um, incidentes, experimentos, IA, backups) para responder "preciso fazer alguma coisa?". **Nenhum campo ou tela respondia isso diretamente** (busca por `intervencao`, `exige_*`, `semaforo`, `situacao_geral` no backend: só aparece em mensagens de texto de autorrecuperação).
* **O backend já classifica gravidade** (`alertas_detalhados`: `alta`/`media`/`baixa`, com início e chave estável), mas **a tela da Central lê só `alertas` (lista de textos)** e descarta a gravidade (`BackendCentral.tsx`, `a(c["alertas"])`). Informação existente e não usada.
* **"Por que uma decisão foi tomada"** existe no backend (`/api/decisions/{id}/dossie` e `rationale`), mas **a tela não consome o dossiê** (nenhuma ocorrência de `dossie` no frontend); só mostra o `rationale` curto.
* **A competência dos agentes** (`/api/central/competencia`, que serve a avaliação honesta, incluindo "NÃO VERIFICADO") **não é consumida por nenhuma tela**.
* **Melhoria implementada (aditiva, sem alterar rotas):** `src/palacio/resumo_fundador.py` com `resumo_fundador(central_dict)`, que reduz o que `/api/central` já devolve a: `exige_intervencao`, `nivel` (`agir_agora` / `observar` / `tudo_ok` / `indeterminado`), `manchete`, `motivos` (com o campo de origem de cada um), `observar`, `recuperadas_automaticamente` e `nao_verificado`. 14 testes (`tests/test_resumo_fundador.py`), incluindo um sobre a Central real do serviço. **Ainda não está ligado a nenhuma rota nem tela**: ligar é passo seguinte (seção 4).

## 2. As oito perguntas do dono

Legenda: **OK** = existe e responde; **PARCIAL** = existe, mas incompleto ou confuso; **FALTA** = não existe. Rotas em `src/palacio/api/app.py` (e `competencia.py`), campos em `src/palacio/central.py`.

| # | Pergunta | Onde responde hoje | Situação | O que falta ou confunde |
|---|---|---|---|---|
| 1 | **O que está acontecendo?** | `/api/central` (`gerado_em`, `disponibilidade`, `ultimas_decisoes`, `protecoes`); `/api/office` e `/api/office/events` (estado ao vivo); frontend: `/central`, painel executivo (`overview.tsx`, bloco "Estado operacional") | **PARCIAL** | Não há uma frase única do estado. A tela mistura "Ambiente: simulação", motor ativo/bloqueando, agentes ativos e latência, em painéis separados. Hoje o `resumo_fundador().manchete` faz esta síntese (não ligado) |
| 2 | **O que cada agente está fazendo?** | `/api/agents`, `/api/agents/{id}/status`, `/api/agents/{id}/reports`; `/api/central` -> `agentes_um_a_um` (estado, última execução, falhas); frontend `agents.tsx` (lista dos 24 por andar, atividade) e `BackendCentral` ("Agentes, um a um") | **OK** (estado e atividade) | Não diz **o que o agente contribuiu para a decisão**: pela 24-X, 21 dos 24 não alteram decisões, e a tela não deixa isso visível (o dono vê 24 "ativos" e pode supor que os 24 decidem). `/api/central/competencia` traz a classificação honesta, mas **nenhuma tela a lê** |
| 3 | **Por que uma decisão foi tomada?** | `/api/decisions`, `/api/decisions/{id}/dossie`, `/api/meetings`; `central.ultimas_decisoes` (`acao`, `tipo_wait`, `motivo` até 200 caracteres); frontend `decisions.tsx` exibe `rationale` | **PARCIAL** | O dossiê completo (quem objetou, o que cada agente disse) existe no backend e **não é aberto pela tela**. `tipo_wait` (ex.: "sem evento" contra "objeção") existe no payload; **NÃO VERIFICADO** se a tela o mostra. Em 69 de 72 reuniões o motivo é "sem evento": correto, mas pouco informativo; falta uma linha tipo "esperando: TREND ainda não virou para compra" |
| 4 | **Quanto estamos ganhando ou perdendo?** | `/api/wallet`, `/api/portfolio`, `/api/performance`, `/api/evaluation/{janela}`; `central.resultado_liquido` (`patrimonio`, `inicial`, `acumulada_pct`, `dia_pct`, `taxas_pagas`, `derrapagem_paga`, `custo_ia_usd`); `central.prospectivo` (curva do teste oficial contra referências e caixa); frontend: painel executivo (patrimônio, líquido, diário, taxas) e "Central de Rentabilidade" | **OK**, com ressalvas | Semanal, mensal, bruto e taxa de acerto aparecem como "Não informado pelo backend" quando a conta está conectada (`overview.tsx`). O resultado do teste oficial só vale depois de 15/01/2027 e a tela diz "sem conclusão"; **correto e honesto**. Falta comparar **diretamente com o caixa** na mesma linha (o `prospectivo` tem a referência; a tela principal não) |
| 5 | **Quanto estamos gastando?** | `/api/costs`; `central.ia` (`hoje`, `mes`, `teto_diario_efetivo_usd`, `teto_mensal_efetivo_usd`, `conselho`); `/api/ai/admin`; `/api/desempenho-ia`; frontend: "IA · sistema todo" no painel, `BackendRecords` (custos), `/custos` | **PARCIAL** | Só a IA está contada. **Custo de infraestrutura (VPS, domínio, plano) não existe no sistema** (a VPS vence em 14/01/2027; a renovação é decisão do dono, A1 do plano). Falta uma linha única "gasto no mês / teto / % usado". O custo de 15/12 (US$ 0,454) continua sem explicação (`CUSTOS_E_MEMORIA.md`) |
| 6 | **Quais erros aconteceram?** | `central.alertas_detalhados` (com `gravidade`, `desde`, `chave`), `central.agentes_um_a_um[].falhas`, `/api/audit`, `/api/operations/health`; frontend lê só `alertas` (texto) | **PARCIAL** | **A gravidade existe e não chega à tela** (só a lista de textos). Alertas de fonte externa instável (ex.: CoinDesk 429) aparecem junto de falha de trabalhador, sem hierarquia visual (**NÃO VERIFICADO** na tela real; o payload sim) |
| 7 | **O que foi recuperado automaticamente?** | `central.falhas_recuperadas` (lista com agente, erro, `recuperado_em`), `central.recuperacao` (incidentes, `pendentes`, `automatica`); frontend: "Agentes que já falharam e voltaram: N" e painel "Incidentes e recuperação" | **PARCIAL** | Existe e o texto "reiniciado, sem confirmação" é honesto (reiniciar não prova que voltou). A autorrecuperação está **desligada por padrão** ("experimental"); a tela diz isso. O contador "N voltaram" não diz *quando* nem *como*; o payload tem `recuperado_em` |
| 8 | **O que realmente exige a minha intervenção?** | **Nada responde diretamente.** Peças: `protecoes` (sistema parado, trabalhador, proteção falhando, ordens a conciliar), `recuperacao.pendentes`, alertas de gravidade `alta`; botões de ação em `/api/risk/emergency-stop` e `/api/binance-testnet/*` | **FALTA** (era) / **implementado no backend, não ligado** | `resumo_fundador()` cobre exatamente isto, só com campos existentes. Não decide por conta própria: lista motivos e deixa claro `nao_verificado` (monitor externo e cópia de backup fora do servidor **não** são conferidos por este servidor, e a Central já diz isso) |

## 3. Pontos fortes que já existem (não mexer)

* **Honestidade dos números**: "Não informado pelo backend" em vez de zero inventado; `dinheiro_real: false` em toda resposta; o teste oficial diz "sem conclusão" até haver dados.
* **Telegram** é o canal natural para o celular: alertas, relatório diário às 00:00, relatório da manhã às 10:00, consultas de leitura (`/api/telegram`; 40 de 40 mensagens entregues em 17/12, `RELATORIO_24L.md` §7). **NÃO VERIFICADO** nesta rodada (sem rede); o conteúdo dos relatórios (`/api/relatorio-diario`, `/api/relatorio-manha`) é a melhor candidata a levar a síntese "preciso agir?".
* **Chave estável de alerta** (`chave`) para não repetir o mesmo aviso a cada ciclo.
* **Falha ativa separada de falha recuperada**: alerta só enquanto está falhando; o resto vai para `falhas_recuperadas`.

## 4. Melhorias experimentais, priorizadas

| Prioridade | Melhoria | Esforço | Onde | Estado |
|---|---|---|---|---|
| 1 | Expor `resumo_fundador(central)` como campo `resumo` dentro do payload de `/api/central` (campo novo; não altera os existentes) e mostrá-lo no topo da Central e do painel executivo: uma linha + lista de motivos | ~0,5 dia (backend 10 linhas + frontend 1 componente) | `central.py` (uma linha) e `BackendCentral.tsx`. **Toca `central.py` e o frontend, fora do escopo desta rodada** | função pronta e testada; ligação **não feita** |
| 2 | Usar `alertas_detalhados` (gravidade, desde quando) em vez de `alertas` na tela; ordenar por gravidade | ~2 h | `BackendCentral.tsx` | **não feito** (frontend só leitura) |
| 3 | Mandar a `manchete` e os `motivos` no topo do relatório da manhã do Telegram | ~2 h | `relatorio_manha.py` | **não feito** |
| 4 | Abrir o dossiê (`/api/decisions/{id}/dossie`) ao tocar numa decisão; incluir `tipo_wait` em linguagem natural ("esperando virada do TREND") | ~0,5 dia | `decisions.tsx` | **não feito** |
| 5 | Mostrar, em cada agente, a classe de contribuição (`/api/central/competencia`): "alterou decisões" / "sem efeito medido" / "NÃO VERIFICADO" | ~0,5 dia | `agents.tsx` | **não feito** |
| 6 | Linha única de gasto: IA no mês / teto / % usado, mais um campo manual de custos fixos informado pelo dono (hoje o sistema não conhece VPS nem domínio) | ~2 h (a parte manual é decisão do dono) | `central.py` + tela | **não feito** |
| 7 | Comparar o patrimônio com o caixa na mesma linha do painel executivo | ~1 h | `overview.tsx` | **não feito** |
| 8 | Conferir a Central em tela de celular (rolagem, tamanho de toque, ordem das seções) | ~1 h com o aparelho | frontend | **NÃO VERIFICADO**: precisa executar o frontend |

## 5. Regras que o resumo respeita (testadas)

* Campo ausente nunca vira "tudo ok": sem `protecoes` nem `alertas_detalhados`, o nível é `indeterminado`.
* Só gravidade `alta`, sistema parado, trabalhador parado, proteção falhando, ordens a conciliar, incidente pendente e serviço fora do ar exigem intervenção; gravidade média ou baixa e conta de teste parada apenas entram em "observar".
* Alerta repetido por mais de uma origem aparece uma vez (por `chave`).
* A função não altera o dicionário recebido, não lê arquivos e não acessa rede.
* O que a própria Central diz não conferir (monitor externo, cópia de backup fora do servidor) vai para `nao_verificado`, nunca para alerta nem para "ok".

**Limite:** `tudo_ok` significa "nenhum item *verificado* exige ação", não "o sistema está saudável". Em particular, a queda silenciosa da VPS **não é detectável de dentro dela** (item A7 do plano de conclusão); o resumo não substitui um monitor externo.
