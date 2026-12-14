# Fase 11 — Auditoria individual dos 24 agentes

Base: código em `claude/correcoes-beta-064` (7cce7fd) e banco de produção (16 reuniões, 14/12/2026 14:05–21:00 UTC,
BTCUSDT e ETHUSDT 1h). Nada aqui é estimado: cada célula vem do código ou de consulta ao banco.

## Fatos que valem para todos

- **Execução:** os 24 rodaram nas 16 reuniões (16/16 cada). 20 terminaram `ok`; SUPERVISOR, CHALLENGER, STRATEGIST e
  MAGNUS terminaram `desconectado` ("claude: chave ausente no servidor").
- **Decisão:** as 16 decisões foram WAIT ("MAGNUS sem decisão válida (desconectado)"). O modo de regras
  (`PALACIO_RULES_FALLBACK`) está desligado em produção. **Hoje nenhum relatório dos 20 agentes ativos chega a mudar
  uma decisão**: o sistema oficial se comporta como caixa. A carteira "regras sem IA" (Fase 11) mede o que o
  mesmo conselho decidiria pelas regras, sem mexer na produção.
- **Memória persistente:** 20 agentes + memória coletiva gravam 1 entrada por reunião (16 cada). **Os 20 agentes
  determinísticos não leem a própria memória** (são funções puras dos dados do candle); só o conselho de IA lê.
- **Acertos e erros:** só sinais BUY/SELL entram em `predictions` (horizonte 24 h). Só o TREND emite direção →
  só o TREND tem acerto medido (16 sinais SELL; o primeiro vence em 15/12 14:00 UTC, por isso 0 avaliados hoje).
- **Recuperação:** falha de um agente vira relatório de erro sem derrubar a reunião; fontes HTTP repetem 2× em falha
  transitória; a hora inteira que falhar fica registrada (`cycle_failed_hour`) uma vez por ativo.
- **Métricas individuais:** duração da última execução, análises concluídas, memórias, última/próxima execução e
  motivo de indisponibilidade no Monitor (`/api/office`).

## Tabela

Legenda: ✔ sim · ✘ não · ◐ parcial. "Contribui" = pode mudar uma decisão (no modo de regras ou via conselho de IA).

| # | Agente | Responsabilidade (código) | Fonte funcionando | Lê memória | Acerto medido | Contribui | Avaliação |
|---|---|---|---|---|---|---|---|
| 1 | ATLAS | variação 24 candles, ATR, correlações, qualidade dos dados | ✔ Binance | ✘ | ✘ | ◐ objeções de qualidade | sobrepõe parte do SENTINEL |
| 2 | ORACLE | manchetes (modo regras: contagem por palavras) | ✔ RSS | ✘ | ✘ | ✘ | superficial sem IA |
| 3 | PULSE | índice Medo e Ganância | ✔ alternative.me | ✘ | ✘ | ✘ | sem poder preditivo (Fase 06, Holm 0,986) |
| 4 | LEVIATHAN | rede Bitcoin (transações, taxas) | ✔ mempool/blockchain | ✘ | ✘ | ✘ | descritivo; não melhorou previsão (06.2) |
| 5 | MACRO | CPI, T-Bills, calendário do FOMC | ✔ BLS/Tesouro | ✘ | ✘ | ✘ | contexto; sem regra que o use |
| 6 | VISION | engolfo, RSI, MACD, Bollinger | ✔ | ✘ | ✘ | ✘ | nunca avaliado; sem sinal |
| 7 | TREND | SMA10/30 (1h) → BUY/SELL | ✔ | ✘ | ✔ (24 h) | ✔ único sinal direcional | essencial |
| 8 | VOLUME | volume vs média 20, OBV, VWAP | ✔ | ✘ | ✘ | ✔ objeção "volume abaixo da média" bloqueia compra | contribui (como veto) |
| 9 | FLOW | spread e desequilíbrio do livro | ✔ | ✘ | ✘ | ✘ | foto instantânea; nunca avaliado |
| 10 | LEVELS | suporte, resistência, Fibonacci | ✔ | ✘ | ✘ | ✘ | sem sinal |
| 11 | EINSTEIN | teste t do retorno médio | ✔ | ✘ | ✘ | ✘ | superficial |
| 12 | CHRONOS | backtest SMA10/30 na janela | ✔ | ✘ | ✘ | ✘ | redundante com TREND (mesma regra, dentro da amostra) |
| 13 | MULTIVERSE | Monte Carlo das operações SMA10/30 | ✔ | ✘ | ✘ | ✘ | redundante com TREND/CHRONOS |
| 14 | NEURAL | regressão logística | ✔ | ✘ | ✘ | ✘ | rejeitado (06.2, Holm 1,0); ele mesmo se declara sem autoridade |
| 15 | GUARDIAN | drawdown vs limite | ✔ carteira | ✘ | ✘ | ✔ objeção no limite | duplica o motor de risco (informativo) |
| 16 | CAPITAL | exposição | ✔ carteira | ✘ | ✘ | ✘ | duplica o motor de risco |
| 17 | SHIELD | resultado da posição aberta | ✔ carteira | ✘ | ✘ | ✘ | duplica o motor de risco |
| 18 | SENTINEL | lacunas e cotações atrasadas | ✔ | ✘ | ✘ | ✔ bloqueia compra | essencial (proteção) |
| 19 | SUPERVISOR | qualidade, inconsistências, dados desatualizados | ✘ sem chave | ✔ (IA) | ✘ | ✘ hoje | preparado (Fase 11) |
| 20 | CHALLENGER | contestação, excesso de confiança | ✘ sem chave | ✔ (IA) | ✘ | ✘ hoje (✔ no modo regras: soma objeções) | preparado |
| 21 | STRATEGIST | regime, custos, alternativas incl. caixa | ✘ sem chave | ✔ (IA) | ✘ | ✘ hoje | preparado |
| 22 | MAGNUS | consolida e decide; nunca envia ordens | ✘ sem chave | ✔ (IA) | ◐ se emitir BUY/SELL | ✘ hoje | preparado |
| 23 | EXECUTOR | registra a execução aprovada | ✔ | ✘ | ✘ | ✘ (executa) | necessário |
| 24 | AUDITOR | conta relatórios válidos e falhas | ✔ | ✘ | ✘ | ✘ | necessário (controle) |

## Conclusões

- **Realmente operacionais hoje:** 20 de 24 rodam e respondem com dados reais; **0 de 24 influenciam a decisão
  oficial** (MAGNUS desconectado e regras desligadas). Com as regras, influenciariam 5: TREND, SENTINEL, VOLUME,
  GUARDIAN (objeções) e CHALLENGER (consolida as objeções).
- **Redundantes:** CHRONOS e MULTIVERSE (mesma SMA10/30 do TREND, dentro da amostra); CAPITAL e SHIELD (números que o
  motor de risco já calcula); ATLAS × SENTINEL (lacunas).
- **Superficiais ou sem contribuição comprovada:** EINSTEIN, NEURAL, PULSE, LEVIATHAN, VISION, LEVELS, FLOW, MACRO e o
  ORACLE em modo regras. Não foram removidos: removê-los é decisão do proprietário. O caminho honesto é medir: a
  ablação (rodar o conselho por regras com e sem cada agente) passa a ser possível quando a carteira "regras sem IA"
  e os sinais avaliados acumularem semanas.
- **Aprendizado:** antes da Fase 11 nenhum agente recebia acertos/erros. Agora o conselho de IA recebe os resultados
  já vencidos do ativo e a taxa de acerto histórica da condição atual do TREND, filtrados pelo instante da reunião
  (teste `test_memoria_de_acertos_nao_usa_informacao_futura`). Os agentes determinísticos continuam sem aprender: por
  desenho, não ajustam parâmetros sozinhos (isso exigiria nova validação no laboratório).
