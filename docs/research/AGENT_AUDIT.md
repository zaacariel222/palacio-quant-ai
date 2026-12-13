# Auditoria dos 24 agentes (JUDGE + ablation)

Fontes: `data/agent_history.db` (55 ciclos, 1.296 registros), código do
backend (`src/agents/implementations.py`, `src/core/llm_providers.py`,
`config/agents/*.yaml`) e ablation em replay (1.000 candles 1h BTC/ETH/SOL).
Relatórios brutos: `lab/reports/specialists.json`, `lab/reports/ablation.json`,
`lab/reports/agent_classification.json`.

## Tabela por agente

| # | Agente | Inteligência | Sinal direcional | Acurácia (n) | Contribuição à decisão |
|---|---|---|---|---|---|
| 01 | ATLAS | dados reais/matemática | não | — | contexto, sem voto |
| 02 | ORACLE | RSS real + LLM opcional* | não | — | contexto, sem voto |
| 03 | PULSE | Fear&Greed real + LLM opcional* | sim | 45,5% (33), p=0,73 | redundante (corr −1,0 com TREND) |
| 04 | LEVIATHAN | on-chain real | não | — | contexto, sem voto |
| 05 | MACRO | BLS/Treasury reais | não | — | contexto, sem voto |
| 06 | VISION | matemática (EMA/MACD) | sim | 35,2% (54), p=0,04 | redundante (corr +1,0 com TREND) |
| 07 | TREND | matemática multiperíodo | sim | 0,0% (20), p<0,0001 | **porta de decisão (dominante)** |
| 08 | VOLUME | matemática | não | — | sem voto |
| 09 | FLOW | matemática | não | — | sem voto |
| 10 | LEVELS | matemática | não | — | sem voto |
| 11 | EINSTEIN | estatística | não | — | sem voto |
| 12 | CHRONOS | backtest | não | — | sem voto |
| 13 | MULTIVERSE | Monte Carlo | sim | 22,2% (54), p=0,0001 | sem voto (anti-preditivo na janela) |
| 14 | NEURAL | **ML real** (logística NumPy) | sim | **72,2% (54), p=0,0015** | sem voto — maior potencial desperdiçado |
| 15 | GUARDIAN | regras de risco (veto) | não | — | veto; 0 decisões alteradas na janela |
| 16 | CAPITAL | regras/matemática | não | — | sem voto |
| 17 | SHIELD | regras/matemática | não | — | sem voto |
| 18 | SENTINEL | monitoramento | não | — | sem voto |
| 19 | SUPERVISOR | síntese + LLM opcional* | não | — | síntese, sem voto |
| 20 | CHALLENGER | auditoria adversarial + LLM* | não | — | contestação, sem voto |
| 21 | STRATEGIST | regras (TREND+RSI) + LLM* | sim (sempre neutro) | — | **aplica a porta** |
| 22 | MAGNUS | regras de decisão + LLM* | não | — | propõe a partir da porta |
| 23 | EXECUTOR | execução simulada | não | — | nunca acionado (0 ordens) |
| 24 | AUDITOR | relatórios + LLM* | não | — | registro, sem voto |

\* Camada generativa (LLM) existe no código, mas opera com orçamento zero e
sem credenciais configuradas: na prática, todos rodam em modo determinístico
(fallback registrado). Nenhum agente usa IA generativa ativa hoje; o único
aprendizado de máquina real é o NEURAL.

## Ablation da porta de decisão (BTC, 1.000 candles)

| Variante | Candles de compra | Decisões alteradas | Retorno | DD máx |
|---|---|---|---|---|
| Porta completa (atual) | 14 (1,4%) | — | −3,2% | 3,2% |
| Sem TREND | 963 (96,3%) | 949 | −38,8% | 48,4% |
| Sem RSI | 16 (1,6%) | 2 | −3,3% | 3,3% |
| Sem GUARDIAN | 14 (1,4%) | 0 | −3,2% | 3,2% |
| TREND por maioria (2/3) | 86 (8,6%) | 72 | −15,5% | 16,9% |
| Sem TREND e sem RSI | 1.000 (100%) | 986 | −38,6% | 48,8% |

Leitura: retirar o TREND destrói a proteção (a porta vira buy-and-hold);
retirar RSI/GUARDIAN quase nada muda **nesta janela** — não significa que
sejam inúteis em outros regimes. Os outros 21 agentes não têm caminho causal
até a decisão: removê-los hoje não alteraria nenhuma ordem (contribuição
medida = 0), embora produzam evidências úteis para uma agregação futura.

## Redundância

VISION, TREND e PULSE têm correlação de sinais |1,0| entre si — três
"vozes" que são uma só (direção de EMA, com PULSE invertido pelo sentimento
contrário). Consenso entre eles não é evidência independente. MULTIVERSE
merece investigação própria: 22,2% de acurácia (p=0,0001) sugere que suas
probabilidades de Monte Carlo estão sistematicamente desalinhadas do
horizonte de avaliação — ou invertidas em relação ao desfecho medido.

## Custo computacional

Tempo médio por agente: 46–65 ms por ciclo; custo de IA registrado: US$ 0
(sem chamadas pagas). O gargalo não é computação — é desenho de decisão.
