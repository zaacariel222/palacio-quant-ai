# Contratos do escritório 3D e do painel administrativo — Fase 06.3

**Backend:** `research/fase-06-3`. Implementação em `src/palacio/painel_operacional.py`; rotas em `src/palacio/api/app.py`.
**Site:** `research/fase-06-3`. Normalizadores em `src/services/agent-card.ts`; testes em `src/test/agent-card.test.ts`.

A interface do site **não foi alterada**. O escritório 3D e as telas são mantidos pela Lovable e pela Muse. Esta fase entrega o contrato pronto e testado. Ligar o clique do 3D à ficha é uma tarefa de integração (ver o plano).

## Regra de origem dos dados

- Todo campo vem de um registro real: banco, arquivo de estado ou monitor de fontes.
- Quando não existe registro, o campo é `null` e o motivo é dito. Nenhum valor é preenchido para enfeitar.
- **Modo Demonstração:** `fetchAgentCard` e `fetchOperationsHealth` devolvem `{kind: "demonstracao"}` **sem chamar o backend**. Os dados fictícios do tour continuam separados, em `src/lib/actors.ts`, e nunca entram no estado dos agentes. A ficha autenticada sempre traz `origem: "backend"`.
- **Ambiente público** (sem login): as rotas exigem login (401). O painel operacional exige administrador.

## Ficha do funcionário — `GET /api/agents/{id}/card`

| Pedido na Fase 06.3 | Campo | Fonte do dado |
|---|---|---|
| Nome, departamento, cargo | `nome`, `departamento`, `cargo` | `config/agents/*.yaml` (registro dos 24) |
| Atividade atual | `atividade_atual`, `estado` | `Office.snapshot()` (tabela `agent_state`) |
| Última análise | `ultima_analise` {resumo, em, status, sinal, incertezas, evidencias} | Último relatório do agente |
| Dados utilizados | `dados_utilizados` | Ferramentas permitidas ao agente (registry) |
| Fonte consultada | `fontes[]` {fonte, estado, ultimo_sucesso, ultimo_erro, latencia_mediana_ms, evidencia.sha256} | Tabela `source_checks` |
| Histórico de decisões | `historico_de_decisoes[]` (até 10) {reuniao, em, ativo, decisao_final, sinal_do_agente, resumo} | Auditoria `meeting` |
| Qualidade das previsões | `qualidade_das_previsoes` {avaliadas, pendentes, taxa_de_acerto, retorno médio} | Tabela `predictions`, liquidada só no vencimento. Sem previsão vencida: `taxa_de_acerto = null` |
| Contribuição experimental | `contribuicao_experimental` {classificacao, evidencia, recomendacao, origem} | `config/agents/classificacao_pesquisa.json` (Fase 06.2) |
| Memória autorizada | `memoria_autorizada.entradas` (10 mais recentes) | Tabela `memory`, só do próprio agente |
| Próxima tarefa | `proxima_tarefa` {descricao, ciclo_a_cada_s, ultimo_ciclo} | Configuração do serviço |
| Falhas | `falhas` {total, ultima, em} | `agent_state` |
| Disponibilidade | `disponivel` | Estado do agente e das fontes dele |

## Painel de saúde operacional — `GET /api/operations/health` (administrador)

| Pedido | Campo | Evidência |
|---|---|---|
| Agentes funcionais / indisponíveis | `agentes.funcionais`, `agentes.indisponiveis` | `/api/office` |
| Conectados | `agentes.conectados_a_fontes_externas` | `source_checks` |
| Em pesquisa / redundantes | `agentes.em_pesquisa`, `agentes.redundantes` | Classificação da Fase 06.2 |
| Fontes ativas | `fontes.ativas`, `indisponiveis`, `nunca_consultadas`, `detalhe` | `source_checks` |
| Último candle recebido | `ultimo_candle_recebido.por_ativo` | Estado `last:<ativo>:<intervalo>` |
| Última reunião | `ultima_reuniao` {id, em, ativo, decisao, idade_s} | Auditoria `meeting` |
| Próxima previsão | `proxima_previsao` (ciclo do serviço + checkpoint e relatórios da pesquisa) | `PALACIO_PESQUISA_DIR` |
| Disponibilidade | `disponibilidade` {status, servicos} | Tabela `services` (sinais de vida) |
| Memória utilizada | `memoria` {processo_mb, banco_bytes} | `/proc/self/status`; `null` fora do Linux |
| Processamento | `processamento` (latências das fontes, erros do trabalhador) | `source_checks`, `worker_errors` |
| Custos | `custos` {ia_hoje, fontes_de_dados_usd: 0} | Tabela `ai_calls`; as fontes são gratuitas |
| Backups | `backups` {ultimo, criado_em, idade_h, sha256_pacote} | `PALACIO_BACKUP_DIR/*.manifest.json` |
| Falhas | `falhas` {servico, fontes, agentes} | — |
| Estado do trabalhador | `trabalhador_pesquisa` {ativo / parado / desconhecido, idade do batimento} | `heartbeat.json` |

Sempre traz `ambiente: "simulacao"` e `dinheiro_real: false`. O normalizador do site **recusa** respostas sem essa marca.

## Eventos (já existentes, sem mudança de formato)

`WS /ws/events` emite 14 tipos. O site já os traduz em gestos e estados (`src/services/contracts.ts`).

A 06.3 não criou tipo novo de evento. O estado das fontes é consultado por `GET /api/sources`, para não mudar o protocolo que a Muse e a Lovable já usam.

## Para ligar na interface (tarefa de integração, não feita)

1. No clique do funcionário (3D), chamar `fetchAgentCard(nome, modo)` e exibir os campos acima. `kind: "demonstracao"` mostra a faixa "Demonstração".
2. Na tela Administração, chamar `fetchOperationsHealth(modo)`.
3. O backend implantado precisa incluir a branch `research/fase-06-3`. Hoje essas rotas não existem na `main`.
