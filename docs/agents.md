# Os 24 agentes

Cada agente possui system prompt próprio, ferramentas, permissões limitadas ao departamento, memória persistente e formato de resposta estruturado (`AgentReport`). As configurações completas ficam em `config/agents/*.yaml`.

## Departamento 01 — Inteligência de Mercado

| # | Agente | Cargo | Função |
|---|---|---|---|
| 01 | ATLAS | Diretor de monitoramento de mercado | Ranqueia ativos por atenção (volatilidade, RSI) e regimes |
| 02 | ORACLE | Analista de notícias internacionais | Classifica notícias por confiabilidade e impacto; exige fonte |
| 03 | PULSE | Especialista em sentimento social | Sentimento agregado; detecta euforia/medo e campanhas coordenadas |
| 04 | LEVIATHAN | Analista de grandes investidores | Fluxos on-chain sem atribuir intenção sem evidência |
| 05 | MACRO | Economista-chefe | Juros, inflação, dólar, liquidez global |

## Departamento 02 — Análise Técnica

| # | Agente | Função |
|---|---|---|
| 06 | VISION | Estrutura de mercado via EMAs, RSI, MACD, ADX |
| 07 | TREND | Tendências curto/médio/longo prazo e divergências |
| 08 | VOLUME | Volume relativo, OBV, VWAP |
| 09 | FLOW | Spread e desequilíbrio do livro (declara ausência sem dados) |
| 10 | LEVELS | Suporte/resistência, Fibonacci, testes de rompimento |

## Departamento 03 — Inteligência Quantitativa

| # | Agente | Função |
|---|---|---|
| 11 | EINSTEIN | Estatística de retornos, significância, regimes |
| 12 | CHRONOS | Backtesting com taxas, slippage e fora da amostra |
| 13 | MULTIVERSE | Monte Carlo computacional (10 mil cenários) |
| 14 | NEURAL | Modelo preditivo baseline com métricas fora da amostra |

## Departamento 04 — Proteção Patrimonial

| # | Agente | Função |
|---|---|---|
| 15 | GUARDIAN | Exposição consolidada vs. limites; pode solicitar bloqueio |
| 16 | CAPITAL | Alocação e concentração da carteira |
| 17 | SHIELD | Perdas não realizadas, drawdown, proteção |
| 18 | SENTINEL | Saúde operacional: dados, serviços, erros de agentes |

## Departamento 05 — Conselho Executivo

| # | Agente | Função |
|---|---|---|
| 19 | SUPERVISOR | Consolida relatórios; qualidade, lacunas, duplicidades |
| 20 | CHALLENGER | Contestação estratégica independente |
| 21 | STRATEGIST | Recomendação fundamentada (inclui não operar) |
| 22 | MAGNUS | CEO: decisão final estruturada, sem acesso a chaves |

## Departamento 06 — Execução e Auditoria

| # | Agente | Função |
|---|---|---|
| 23 | EXECUTOR | Executa só decisões aprovadas pelo risco (simulação/testnet) |
| 24 | AUDITOR | Auditoria de ciclos, desempenho e custos; sugere melhorias |
