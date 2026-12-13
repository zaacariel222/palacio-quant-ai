# Memória e Evolução dos Agentes — Fase 03

## O que cada agente registra (`src/agents/history.py`, SQLite)

Por ciclo: sinal direcional extraído do relatório, preço no momento, resultado posterior (resolvido no ciclo seguinte), acerto/erro, incerteza estimada (NEURAL), custo de IA, tempo de processamento, número de evidências e erro, quando houver.

## Avaliação individual

`GET /agents/scorecard` devolve, por agente: ciclos, taxa de erro, evidências médias, custo de IA acumulado, tempo médio de processamento e **acurácia direcional** sobre previsões já julgadas.

## Contribuição e redundância

- **Ablation por replay**: a regra TREND+STRATEGIST é reaplicada sobre os ciclos gravados com e sem o sinal de cada agente; o número de decisões que mudariam estima a contribuição marginal.
- **Redundância**: correlação entre sinais direcionais dos agentes ao longo dos ciclos; pares com |correlação| > 0,9 são sinalizados como possivelmente redundantes.

## Melhoria contínua com segurança

Sugestões de melhoria são registradas em `improvement_suggestions` com status "aguardando validação em ambiente separado". Nenhuma estratégia é alterada automaticamente: mudanças passam por backtest e fora-da-amostra antes de qualquer promoção, e a promoção exige decisão do proprietário.

## Memória compartilhada e individual

- **Individual**: memória persistente por agente (`AgentMemoryEntry`, SQLite) com registros de análises e resultados.
- **Compartilhada**: relatórios do ciclo circulam pelo `AgentContext`; reuniões registram conclusões e divergências para auditoria.
