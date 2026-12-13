# Auditoria técnica: Muse (`b1fbfcf`) × Claude (`feat/base-simulacao`, `f69a727`)

Data: 12/12/2026. Método: leitura do código, testes de cada lado em separado e sondas executáveis.

## Testes
| Implementação | Resultado observado |
|---|---|
| Muse `b1fbfcf` | 21 aprovados, 0 reprovados |
| Claude `f69a727` local | 43 aprovados, 2 pulados (sem FastAPI/LangGraph) |
| Claude `f69a727` no CI | **falhou**: `.gitignore` excluía `src/palacio/data/`. Corrigido em `0ec38c5` (CI verde) |

## Os agentes usam IA?
- **Muse:** não. Há `SimulatedLLMClient` e `GrokLLMClient`, mas nenhum agente chama `self.llm`.
- **Claude:** existe integração para 6 agentes (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST,
  MAGNUS), testada só com respostas falsas. **Nenhuma chamada real foi feita**: não há chaves.

## Falhas confirmadas no código do Muse
| # | Falha | Gravidade |
|---|---|---|
| 1 | Limite de exposição total ignora a própria ordem (59% + 14% aprovado com limite de 60%) | Alta |
| 2 | Compra aprovada sem volatilidade, quantidade ou preço | Alta |
| 3 | `FinalDecision` aceita `RiskCheckResult(approved=True)` criado por qualquer código | Alta |
| 4 | `record_trade_result` nunca é chamado: o circuit breaker não atua no sistema | Alta |
| 5 | `daily_pnl` nunca zera e ignora perdas não realizadas | Alta |
| 6 | SELL é bloqueada por drawdown (impede reduzir risco); MAGNUS nunca emite SELL/CLOSE | Alta |
| 7 | Dados simulados (notícias etc.) registrados como `FACT` (3 de 4 na sonda) | Alta |
| 8 | NEURAL normaliza com dados de teste e "prevê" um candle já conhecido | Alta |
| 9 | API sem autenticação; `POST /cycles/run` executa ordens | Média |
| 10 | Adaptador de testnet aceita `BINANCE_TESTNET_BASE_URL` arbitrária, inclusive a produção | Média |
| 11 | Arquivo de limites ausente é substituído por padrões sem aviso | Média |
| 12 | Carteira e circuit breaker se perdem no reinício | Média |
| 13 | RSI devolve NaN em série só de alta; Sharpe anualiza candles horários com √252 | Baixa |
| 14 | Compose sobe PostgreSQL e Redis que o código não usa, com senha padrão | Baixa |

## Falhas do código do Claude encontradas nesta revisão (corrigidas)
| Falha | Correção |
|---|---|
| Módulo de dados fora do repositório | `.gitignore` ancorado em `/data/` |
| Ordem validada com cotação e hora do início do ciclo, mesmo após IA lenta | revalida antes de executar |
| Exceção inesperada da IA derrubava o ciclo | vira relatório `erro` |
| `/health` público reverificava toda a auditoria | verificação só no endpoint autenticado |
| Patrimônio só era reavaliado a cada candle novo | reavaliado a cada coleta |
| Orçamento diário de tokens menor que o consumo previsto | ajustado |
| WebSocket podia perder reuniões com dois ativos | envia todas as novas |

## Comparação por componente
| Componente | Melhor | Decisão |
|---|---|---|
| Arquitetura | Claude (pacote único `palacio`; Muse usa nomes genéricos `core`, `data`, `api`) | base Claude |
| Motor de risco | Claude | mantido; limites conservadores (10/30/3 em vez de 15/60/5) |
| Simulador | Claude (persistente, consulta o risco sozinho) | mantido |
| Banco de dados | equivalentes (SQLite); auditoria encadeada no Claude | Claude |
| Agentes | Muse tinha FLOW e NEURAL | portados, com correção |
| Prompts | Muse mais longos; Claude com restrição por agente | Claude |
| Indicadores | Muse (MACD, Bollinger, ADX, OBV, VWAP, Fibonacci, perfil de volume) | portados |
| Monte Carlo | complementares (preço × operações) | ambos |
| Backtesting | Claude (ordem na abertura seguinte, custos, walk-forward) | Claude |
| API | Muse tinha rotas simples; Claude tem autenticação e mais dados | Claude + rotas do Muse |
| WebSockets | idem | `/ws` e `/ws/events` |
| Docker | Claude (usuário sem root, healthcheck) | Claude |
| Testes | Claude cobre cenários críticos | Claude + cenários do Muse |
| Segurança | Claude | Claude |
| Qualidade | Muse tem base de agente e schemas mais ricos; Claude é mais enxuto | Claude |

## Duplicação e incompatibilidades
Todos os módulos centrais eram duplicados. Conflitavam: `config/agents/*.yaml` (mesmos nomes,
formato diferente), `risk_limits.yaml`, `models.yaml`, `pyproject.toml`, Docker e README.
**Dependências circulares:** nenhuma nas duas (30 módulos cada).

## Testes do Muse que não provavam o que diziam
- `test_evidence_requires_source`: não tenta criar evidência sem fonte.
- `test_full_cycle_produces_meeting`: a checagem de risco só roda se houver ordem (a decisão foi WAIT).
- `test_circuit_breaker_blocks_after_losses`: alimenta o breaker à mão; o sistema nunca faz isso.

---

# Atualização: Muse Fases 02 e 03 (`791f788` → `e882f40`)

Testes do Muse nesta máquina: 38 aprovados em `791f788`, 58 em `e882f40`. As sondas abaixo rodaram em `791f788`;
`risk/engine.py` não mudou depois disso.

| # | Falha | Evidência |
|---|---|---|
| 1 | 59% + 14% de exposição continua aprovado com limite de 60% | sonda |
| 2 | BUY sem volatilidade, quantidade ou preço continua aprovado | sonda |
| 3 | `record_trade_result` continua sem ser chamado: bloqueio por perdas não atua | busca no código |
| 4 | WebSocket não conecta com `websockets` 17.4: passa `ssl=None` para `wss://` | execução real, 4 reconexões silenciosas |
| 5 | PnL realizado omite a taxa de compra (−0,0502 informado; −0,1502 no patrimônio) | sonda |
| 6 | Candle ainda em formação entra nos cálculos | execução real |
| 7 | API sem login; eventos só em memória, invisíveis entre API e serviço | leitura |
| 8 | Orçamento de IA só em memória (zera ao reiniciar); chave do Gemini na URL | leitura |
| 9 | `net_profit` é o total da carteira em todas as janelas; Sharpe usa √365 sobre pontos por ciclo | leitura |
| 10 | Acerto dos agentes julgado no ciclo seguinte, sem horizonte fixo | leitura |
| 11 | `docs/deployment.md` e `docs/DEPLOYMENT.md` colidem no Windows | extração |
| 12 | `muse/3d-assets`: `chair-desk.glb` é texto base64, não GLB binário; não abre num visualizador 3D | leitura dos bytes |

A alegação de que a Binance funciona foi confirmada por execução própria: REST sim; o cliente WebSocket do Muse, não
(com a versão testada). O serviço contínuo descrito pelo Muse roda em outra máquina e não foi verificado.
