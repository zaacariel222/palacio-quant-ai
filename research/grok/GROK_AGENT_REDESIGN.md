# GROK_AGENT_REDESIGN.md
## Revisão e Redesign dos Agentes

**Data:** 13/12/2026

### Princípios
- Não substituir cálculos exatos por LLM
- Não expandir agentes sem contribuição incremental comprovável
- Manter permissões e motor de risco independente

### Agentes Existentes (Resumo)

| Agente | Tipo Recomendado | Função | Risco |
|--------|------------------|--------|-------|
| ATLAS, TREND, VOLUME, FLOW, LEVELS | Determinístico / Estatístico | Dados de mercado e técnico | Sobreposição |
| ORACLE, PULSE | LLM + regras | Notícias e sentimento | Baixa incrementalidade |
| EINSTEIN, CHRONOS, MULTIVERSE, NEURAL | Estatístico / ML experimental | Modelos | Overfitting |
| GUARDIAN, CAPITAL, SHIELD, SENTINEL | Determinístico | Risco | Essencial |
| SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | LLM (limitado) | Conselho | Custo alto |
| EXECUTOR, AUDITOR | Determinístico | Execução e auditoria | Essencial |

### Recomendação
Manter os 24 agentes atuais. Não adicionar os 8 pesquisadores (SHERLOCK, DARWIN etc.) até que os atuais demonstrem edge após validação científica.

### Critérios de Avaliação
- Contribuição incremental ao Sharpe líquido
- Estabilidade em walk-forward
- Custo computacional vs benefício