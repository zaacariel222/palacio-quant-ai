# Arquitetura — PALÁCIO QUANT AI

## Visão geral

O sistema é organizado como uma empresa virtual: seis departamentos, 24 agentes, um conselho executivo e um motor de risco independente com poder de veto.

## Ciclo de análise (reunião)

1. **Coleta**: o orquestrador monta o contexto do ciclo (snapshot de mercado, indicadores determinísticos, notícias, sentimento, on-chain, macro, portfólio, limites de risco).
2. **Departamentos 01–04**: cada agente produz um `AgentReport` estruturado com evidências rastreáveis, achados, riscos, divergências e dados ausentes.
3. **SUPERVISOR**: consolida os relatórios, verifica qualidade, lacunas e erros.
4. **CHALLENGER**: audita adversarialmente — relatórios frágeis, hipóteses tratadas como fatos, excesso de confiança.
5. **STRATEGIST**: compara oportunidades e recomenda, incluindo explicitamente a opção de não operar.
6. **MAGNUS (CEO)**: propõe a decisão final (BUY/SELL/HOLD/WAIT/CLOSE/CANCEL/HALT). Sem evidências suficientes, propõe WAIT.
7. **Motor de Risco Independente**: avalia a proposta com código determinístico. Proposta executável reprovada vira WAIT com justificativa registrada.
8. **EXECUTOR**: executa apenas decisões aprovadas, no simulador (ou testnet quando configurado).
9. **AUDITOR**: fecha o ciclo com o registro de auditoria.
10. **Reunião**: tudo é persistido como `MeetingRecord` (participantes, dados revisados, conclusões, divergências, evidências, decisão, validação de risco, duração e custo).

## Camadas

| Camada | Tecnologia | Observações |
|---|---|---|
| API | FastAPI + WebSockets | ponte para o frontend Lovable/React |
| Orquestração | runner hierárquico próprio; LangGraph opcional | mesmo fluxo nos dois |
| Agentes | Python + Pydantic | configs YAML individuais, memória própria |
| Cálculo | NumPy/Pandas | indicadores, estatística, Monte Carlo, backtest |
| Risco | código determinístico | sem LLM; limites em YAML somente leitura |
| Memória | SQLite (padrão) | interface trocável por PostgreSQL/Supabase |
| Eventos | barramento em processo | trocável por Redis |
| Execução | paper exchange; adaptador Binance Spot Testnet | sem chaves reais nesta fase |
| Auditoria | JSONL append-only | reuniões, decisões e ordens |

## Regras universais (impostas por código)

- Evidência exige fonte, horário e tipo (fato/hipótese/previsão).
- Decisão BUY/SELL/CLOSE exige `RiskCheckResult` aprovado — o schema rejeita o contrário.
- Relatório com resumo vazio é proibido; erro de agente gera relatório de erro estruturado.
- Agentes não alteram os próprios limites: configurações são somente leitura em tempo de execução.
- Cálculos matemáticos nunca passam por LLM.

## Preparação para SaaS multiusuário

- Configuração por agente e por limites desacoplada do código.
- Memória e auditoria atrás de interfaces (`MemoryStore`, `AuditLogger`).
- API stateless por processo; estado de portfólio isolado no simulador.
- Próximos passos para multi-tenant: autenticação, isolamento de dados por usuário, filas (Redis) e workers por ciclo.
