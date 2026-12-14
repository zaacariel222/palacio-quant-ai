# Estado funcional dos agentes — Fase 06.3 (14/12/2026)

Branch do backend: `research/fase-06-3`. Somente simulação.

## Correção de um relatório anterior

A Fase 06.2 classificou ATLAS, ORACLE, PULSE, LEVIATHAN, MACRO e NEURAL como **"sem implementação funcional"**. Isso vale só para o **site**: em `src/lib/agents/pipeline.ts` (frontend) os seis estão como `pendente`.

O **backend** já tinha os seis implementados desde a integração oficial:
- `src/palacio/orchestrator/analysts.py`;
- `src/palacio/data/intelligence.py`;
- `src/palacio/quant/neural.py`.

Os dois repositórios mantêm **dois sistemas de agentes paralelos**. Ver `REPOSITORY_INTEGRATION_PLAN.md`.

## Os seis agentes no backend

| Agente | O que faz | Fonte (pública, gratuita, sem chave) | Novo na 06.3 |
|---|---|---|---|
| ATLAS | Consolida o mercado: retornos, correlação com os pares e **qualidade dos dados** (lacunas, candles sem volume, OHLC incoerente). Só conta; quem protege é o SENTINEL. | Binance (candles do próprio sistema) | Indicadores de qualidade e incertezas no relatório |
| ORACLE | Manchetes com horário de publicação verificado, classificadas por tema. Sem IA: modo "regras". | CoinDesk RSS, Cointelegraph RSS, comunicados do Federal Reserve | Fontes monitoradas |
| PULSE | Índice Fear & Greed. Declara no relatório que ele **não teve poder preditivo** de 7 dias em 2018–2026 (Fase 06, p de Holm 0,986). | alternative.me | Aviso do resultado negativo |
| LEVIATHAN | Transações e BTC movimentados em 24 h, mais **taxas da rede** (sat/vB). Fluxo de corretoras exige fonte paga e não é estimado. | blockchain.info, **mempool.space** | Taxas da rede; aviso de que dado on-chain não melhorou previsões |
| MACRO | Inflação dos EUA (CPI), juros médios do Tesouro e **calendário oficial do FOMC** (próxima reunião, dias até ela, se há projeções). | BLS, Treasury FiscalData, **federalreserve.gov** | Leitor do calendário do FOMC |
| NEURAL | Regressão logística de base. Diz quando não supera a taxa de acerto de referência. Declara que os modelos da Fase 06.2 foram rejeitados (Holm 1,0) e que não tem autoridade na decisão. | Candles do próprio sistema | Aviso do resultado negativo |

Nenhum dos seis decide quantidade ou preço. Todos continuam subordinados ao motor de risco, que **não foi alterado**.

## Estado de conexão verdadeiro (monitor de fontes)

Arquivo `src/palacio/data/fontes.py`. Toda consulta registra na tabela `source_checks`:
- fonte e agente;
- horário UTC;
- sucesso;
- latência;
- tamanho;
- SHA-256 da resposta (evidência) ou o erro.

O estado de cada fonte sai **só** desses registros:

| Estado | Significado |
|---|---|
| `nunca_consultada` | Ainda não houve consulta. Não é "conectada". |
| `conectada` | Última consulta deu certo e a taxa de sucesso em 24 h é de pelo menos 80%. |
| `instavel` | Taxa de sucesso em 24 h abaixo de 80%. |
| `indisponivel` | A última consulta falhou. O erro aparece. |

Quando a fonte está indisponível, o agente devolve `sem_dados` e diz "indisponível". Ele não produz análise; o teste `test_fonte_indisponivel_e_declarada_sem_analise_inventada` cobre isso.

### Consulta real feita em 14/12/2026 ~00:30 UTC (a partir do computador do proprietário)

| Fonte | Estado | Latência mediana |
|---|---|---|
| CoinDesk RSS | **indisponível**: HTTP 429 (limite de requisições) | — |
| Cointelegraph RSS | **indisponível**: falha de DNS naquele momento | — |
| Federal Reserve — comunicados | conectada | 198 ms |
| alternative.me Fear & Greed | conectada (valor 6, "Extreme Fear") | 521 ms |
| blockchain.info stats | conectada | 990 ms |
| mempool.space taxas | conectada | 550 ms |
| BLS CPI | conectada (CPI 3,68% a/a, nov/2026) | 845 ms |
| Treasury FiscalData | conectada | 710 ms |
| Federal Reserve — calendário FOMC | conectada (próxima reunião 26–27/01/2027) | 391 ms |

Essa é uma amostra única, não uma medida de disponibilidade. Os números de disponibilidade só existirão depois que o serviço rodar continuamente.

## API de consulta e eventos do escritório 3D

| Rota | Quem acessa | Conteúdo |
|---|---|---|
| `GET /api/sources` | Usuário logado | Estado de cada fonte, com última evidência (SHA-256), latência e último erro |
| `GET /api/agents/{id}/card` | Usuário logado | Ficha completa do funcionário (ver `FRONTEND_3D_CONTRACTS.md`) |
| `GET /api/operations/health` | Administrador | Painel de saúde operacional (ver `FRONTEND_3D_CONTRACTS.md`) |
| `GET /api/agents/{id}`, `/status`, `/reports`, `/history`, `/api/memory/{id}` | Já existiam | Estado, relatórios, histórico e memória própria |
| `WS /ws/events` | Já existia | 14 tipos de evento: agent_started, agent_analyzing, agent_completed, agent_error, meeting_* etc. |

Os eventos dos seis agentes saem pelo mesmo `Office` que já alimenta o 3D. Cada evento `agent_completed` traz `data_origin`: `public_source` para ORACLE, PULSE, LEVIATHAN e MACRO; `internal` para os que usam só candles.

## Memória, erros, latência e qualidade

| Item | Onde fica |
|---|---|
| Memória persistente | Tabela `memory`; cada agente lê só a própria (já existia) |
| Erros | `errors_total`, `last_error` e `last_error_at` por agente (já existia); falhas de fonte em `source_checks` |
| Latência | Por fonte, em `source_checks` (mediana de 24 h em `/api/sources`) |
| Indicadores de qualidade | Taxa de sucesso das fontes; acerto das previsões dos agentes (tabela `predictions`, liquidadas só no vencimento); qualidade dos dados de mercado (ATLAS) |

## Testes

`tests/test_fase063_agentes.py` tem 10 testes:
- calendário do FOMC, incluindo uma página com layout novo, que é recusada sem adivinhar;
- taxas da rede;
- monitor (evidência, persistência, estado instável);
- os seis agentes com fontes;
- fonte fora do ar;
- ficha do funcionário;
- painel operacional;
- rotas com login e com administrador.

Resultado:
- **Local:** 102 passam. 12 ficam pulados: dependem de FastAPI, PostgreSQL e Redis, que não estão instalados aqui.
- **CI do GitHub:** todos passaram nos commits ca9d323, f489ded, e7b495c e c64e946. A CI roda com PostgreSQL e Redis e tem a regra "nenhum teste pode ser pulado". Com isso as rotas novas foram testadas lá. A partir desta fase a CI também roda em `research/**`.

## Reavaliação de SENTINEL, VOLUME, EINSTEIN e MULTIVERSE

SENTINEL tem relatório próprio: `SENTINEL_REVIEW.md`.

Os outros três foram reavaliados com uma amostra a cada 24 h, em BTC e ETH, em dois períodos. Os dois períodos **já tinham sido consultados**, então tudo é exploratório. Script: `research/fase063/reavaliacao_agentes.py`. Dados: `research/agentes-amostras.ts` no site.

| Agente | Pergunta | Resultado | Decisão proposta |
|---|---|---|---|
| MULTIVERSE | Traz informação além do momento? | A probabilidade de perda tem correlação de postos de −0,95 a −0,975 com o retorno da própria janela: é quase o momento reescrito. Controlando 4 medidas de momento, sobra uma relação pequena e de sinal consistente (R² de 0,006 para 0,015 no melhor caso; p de Holm 0,037 / 0,061 / 0,061 / 0,074). Ela vem provavelmente da volatilidade: é "momento ajustado ao risco". Não basta para ter autoridade. | **Redundante** para direção. Identidade visual preservada. |
| MULTIVERSE (função alternativa) | O intervalo de 5% a 95% serve como medida de risco? | Cobre de 87,9% a 89,7% (alvo 90%). Viola o p5 de 5,2% a 6,3% das vezes; Kupiec reprova só no ETH 2018–2021 (p = 0,034). Uma volatilidade exponencial ingênua dá a mesma cobertura e a mesma largura. | Função experimental proposta: **intervalo de risco de 24 h para o painel**, rotulado "sem vantagem sobre volatilidade simples". Não entra na decisão. |
| VOLUME | A confirmação por volume melhora a TREND? | Não. O p da melhora fica entre 0,31 e 0,98. Quando o VOLUME discorda da TREND, seguir o VOLUME rende de −0,46% a −0,77% em 24 h. | Mantém o estado "inconclusivo / sem valor demonstrado". Não ganha peso. |
| EINSTEIN | O rótulo de regime separa retornos? | Não. Entre "lateral" e "tendência", p de 0,42 a 0,995. Só a volatilidade difere um pouco. | Mantém o estado "inconclusivo". Se continuar, deve ser como medida de volatilidade, não de direção. |

Nenhum agente foi removido. A interface dos 24 continua como está.

---

## Esclarecimento 06.3b (14/12/2026): conjunto de 24 agentes mantido

- Os seis agentes (ATLAS, ORACLE, PULSE, LEVIATHAN, MACRO e NEURAL) **já funcionavam no backend** antes desta fase.
- A classificação "sem implementação funcional" valia só para o pipeline próprio do site (`src/lib/agents/pipeline.ts`).
- A 06.3 não criou agentes. Ela acrescentou fontes monitoradas, o calendário do FOMC, as taxas da rede, a qualidade de dados e os avisos de resultados negativos.
- O conjunto continua com **24 agentes**.
- O trabalho pendente no site é de **integração**: consumir `/api/office`, `/ws/events`, `/api/agents/{id}/card` e `/api/operations/health`.
- O mesmo esclarecimento está registrado como adendo datado no handoff do proprietário, na branch `research/handoff-063` (`ec20cc8`). Ela sai de `grok/global-quant-research`, que **não** foi alterada.
