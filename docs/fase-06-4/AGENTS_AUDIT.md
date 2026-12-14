# Auditoria dos 24 agentes — Fase 06.4 (14/12/2026)

**Escopo.** Somente simulação. O conjunto de 24 foi mantido, e nenhum agente foi criado.

**Fonte de cada linha.** Código do backend na branch `research/fase-06-4`:
- `config/agents/*.yaml`;
- `src/palacio/orchestrator/analysts.py` e `pipeline.py`;
- `src/palacio/data/intelligence.py`.

**Evidência de execução.** `research/fase064/auditoria_agentes.json` roda um ciclo completo do pipeline oficial sobre os **300 candles de 1 h reais** de BTCUSDT que o trabalhador gravou (de 2026-12-01 14:00 a 2026-12-14 01:00 UTC):
- sem rede e sem IA;
- os **24** relatórios foram produzidos;
- custo de IA: 0,00 USD.

## Regras comuns

- **Gatilho.**
  - Um ciclo por **candle de 1 h fechado** e por ativo. O serviço verifica a cada `PALACIO_CYCLE_SECONDS` e marca o candle antes de analisar, para nunca operá-lo duas vezes.
  - Ordem das etapas:
    1. validar;
    2. análise paralela (16 cálculos + ORACLE e PULSE);
    3. SUPERVISOR;
    4. CHALLENGER;
    5. STRATEGIST;
    6. MAGNUS;
    7. motor de risco + EXECUTOR;
    8. AUDITOR.
- **Limites de tempo (novos nesta fase, todos configuráveis).**
  - Análise paralela: prazo **total de 30 s** (`PALACIO_AGENT_TIMEOUT_S`). Quem estoura vira relatório `erro` ("prazo esgotado") e o ciclo segue.
  - Fontes secundárias (notícias, social, on-chain, macro): buscadas **em paralelo**, com prazo **total de 20 s** (`PALACIO_SOURCES_DEADLINE_S`) e 15 s por URL. Antes eram buscadas em série, sob **uma trava global**, então uma fonte lenta segurava todas. Agora a trava é por fonte.
  - IA: 30 s por chamada (`config/models.yaml`).
- **Falta de dados.** O agente devolve status `sem_dados`, `desconectado` ou `erro` e declara o motivo na incerteza. Nada é estimado no lugar. Ele não contribui para a decisão, e o AUDITOR lista quem não contribuiu.
- **IA.** As APIs pagas continuam **desligadas**. Os 6 agentes de IA aparecem como `desconectado`.
  - Nenhum benefício da IA foi medido, porque não há amostra com IA ligada.
  - Cálculo de indicadores, custos, carteira e risco é **sempre código determinístico**.

## Tabela por agente

| # | Agente | Função | Entradas e fontes | Saída | Depende de | Sem dados | Tipo | Na auditoria (real, sem rede) |
|---|---|---|---|---|---|---|---|---|
| 01 | ATLAS | Monitoramento e qualidade dos dados | Candles Binance (REST público) | Variação, ATR, lacunas, velas sem volume, correlação | — | < 25 candles → `sem_dados` | Determinístico | ok |
| 02 | ORACLE | Notícias | RSS CoinDesk, Cointelegraph, Federal Reserve | Manchete mais recente e categoria; sem IA, por regras | Fonte RSS | Sem itens → `sem_dados`; sem IA e sem itens → `desconectado` | Regras / IA | desconectado (sem rede, sem IA) |
| 03 | PULSE | Sentimento | Índice Medo e Ganância (alternative.me) | Índice e classificação | Fonte | Idem ao ORACLE | Regras / IA | desconectado |
| 04 | LEVIATHAN | On-chain | blockchain.info (estatísticas da rede) e mempool.space (taxas) | Taxas da rede, sinal informativo | Fonte | `sem_dados` "fonte on-chain indisponível" | Regras | sem_dados (sem rede) |
| 05 | MACRO | Macroeconomia | BLS (inflação, CPI), Tesouro dos EUA (juros), calendário do FOMC | Indicadores e próxima reunião do FOMC | Fonte | `sem_dados` "fonte macroeconômica indisponível" | Regras | sem_dados (sem rede) |
| 06 | VISION | Padrões gráficos | Candles | Padrão, RSI, MACD, Bollinger | — | Poucos candles → `sem_dados` | Determinístico | ok |
| 07 | TREND | Tendência | Candles | SMA 10/30 e ADX; **sinal BUY/SELL** | — | < 30 candles → `sem_dados` | Determinístico | ok (SELL) |
| 08 | VOLUME | Volume | Candles | Volume relativo, OBV, VWAP | — | Sem volume → `sem_dados` | Determinístico | ok |
| 09 | FLOW | Fluxo de ordens | Livro de ofertas Binance | Spread e desequilíbrio | Livro | Ausente ou inconsistente → `sem_dados` | Determinístico | sem_dados (sem livro offline) |
| 10 | LEVELS | Suporte e resistência | Candles | Suporte, resistência, Fibonacci | — | < 21 candles → `sem_dados` | Determinístico | ok |
| 11 | EINSTEIN | Estatística | Retornos | Média e teste t | — | < 30 retornos ou variância zero → `sem_dados` | Determinístico | ok ("não significativo") |
| 12 | CHRONOS | Backtest curto | Candles | SMA 10/30 contra comprar e manter, na janela | — | < 100 candles → `sem_dados` | Determinístico | ok. **Retrospectivo na própria janela; não é evidência de rentabilidade** |
| 13 | MULTIVERSE | Monte Carlo | Retornos | Faixa de cenários e probabilidade de queda | — | Histórico insuficiente → `sem_dados` | Determinístico (semente fixa) | ok |
| 14 | NEURAL | Classificador | Candles | Regressão logística, acerto fora da amostra contra a base | — | < mínimo → `sem_dados` | Determinístico | ok. Na Fase 06.2 não teve contribuição mensurável |
| 15 | GUARDIAN | Risco da carteira | Carteira virtual | Patrimônio e drawdown; objeção acima do limite | Carteira | — (sempre há carteira) | Determinístico | ok |
| 16 | CAPITAL | Exposição | Carteira | Exposição percentual | Carteira | — | Determinístico | ok |
| 17 | SHIELD | Proteção da posição | Carteira + cotação | Resultado da posição aberta | Carteira | Sem posição → informa | Determinístico | ok |
| 18 | SENTINEL | Integridade dos dados | Candles + idade das cotações | **Objeções** (lacunas, cotação atrasada) que **bloqueiam só entradas** | — | — | Determinístico. A versão proporcional roda só em sombra, no site | ok ("dados íntegros") |
| 19 | SUPERVISOR | Consolida evidências | Relatórios do campo | Síntese | Analistas 01–14 | Sem IA → `desconectado` | IA | desconectado |
| 20 | CHALLENGER | Divergências | Supervisor + campo | Objeções | SUPERVISOR | Sem IA → `desconectado`; no modo de regras, junta as objeções de todos | IA / regras | ok (regras: 0 objeções) |
| 21 | STRATEGIST | Estratégia | Supervisor, Challenger, risco | Proposta | Conselho | Sem IA → `desconectado` | IA | desconectado |
| 22 | MAGNUS | Propõe a decisão | Conselho + risco | BUY/SELL/HOLD/WAIT/CLOSE/HALT, **com motivo** | Conselho | Sem IA → WAIT "MAGNUS sem decisão válida" | IA / regras | ok (regras: WAIT, TREND SELL sem posição) |
| 23 | EXECUTOR | Atua **só na carteira virtual** | Decisão aprovada pelo motor de risco | Ordem simulada ou "nenhuma ordem" | Motor de risco | Sem decisão de ordem → nada | Determinístico | ok (nenhuma ordem) |
| 24 | AUDITOR | Auditoria | Ata do ciclo | Relatórios válidos e quem não contribuiu | Todos | — | Determinístico | ok (16 válidos; lista os 7 sem contribuição) |

## Cadeia de decisão (verificada em código e em teste)

SUPERVISOR consolida → CHALLENGER registra divergências → MAGNUS propõe → **travas de código** → **motor de risco** valida → EXECUTOR atua na carteira virtual → AUDITOR registra.

**Travas de código, cada uma com o próprio motivo na ata (`motivo_wait`):**
- **Compra com posição já aberta** vira HOLD.
- **Venda sem posição** vira WAIT ("a carteira virtual não vende a descoberto").
- **Compra com objeção do SENTINEL** vira WAIT ("entrada bloqueada por dados insuficientes…"). Isso bloqueia **só a entrada**: o encerramento de posição aberta passa pelo mesmo ciclo.
- **Compra sem CHALLENGER válido** vira WAIT.
- **Tamanho abaixo do mínimo** vira WAIT.
- **MAGNUS sem resposta válida** vira WAIT ("MAGNUS sem decisão válida (status): …").

**Stop-loss e take-profit** rodam no monitor da corretora, **fora do ciclo de análise** e mesmo com HALT. Testes:
- `tests/test_protection.py`;
- `tests/test_fase064_decisao.py::test_stop_loss_independe_do_ciclo_de_analise`.

## Testes novos (`tests/test_fase064_decisao.py`, 9 testes, todos passando)

1. **Dados insuficientes bloqueiam a entrada.** A IA (simulada) pede BUY; há lacuna nos candles; resultado WAIT com motivo e nenhuma ordem.
2. **Posição aberta continua protegida.** Mesmos dados insuficientes, posição simulada aberta: CLOSE aprovado pelo risco e executado.
3. **Stop-loss fora do ciclo de análise.**
4. **Todo WAIT tem motivo.** Cobre SELL sem posição, WAIT do próprio MAGNUS e MAGNUS desconectado.
5. **Agente travado não trava o ciclo.** O VOLUME fica preso; o ciclo termina em menos de 5 s, com 24 relatórios e TREND e SENTINEL ok.
6. **Fonte secundária lenta não trava as outras.** O prazo total é respeitado; a fonte lenta entra vazia e as demais chegam.
7. **Trava por fonte.** Uma fonte lenta não serializa as outras.

## O que não foi medido (registrado, não escondido)

- **Benefício da IA.** Não foi medido: as APIs pagas estão desligadas.
- **Contribuição incremental de cada agente.** Não foi medida nesta fase: falta amostra prospectiva (ver `MEASUREMENT.md`). A medição histórica da Fase 06.2 (exploratória) continua valendo: nenhuma contribuição robusta foi demonstrada.
- **Tempo individual por agente.** Não foi instrumentado; só o ciclo inteiro: 171 ms sem IA e 110 ms no modo de regras, sem rede.
