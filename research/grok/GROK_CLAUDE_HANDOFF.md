# GROK_CLAUDE_HANDOFF.md
## Prompt Completo para Claude Code

**Data:** 13/12/2026

### Contexto
A Fase 07 (Grok) concluiu pesquisa independente. Resultados principais:

1. Resultados negativos das auditorias são consistentes com a literatura.
2. Nenhuma estratégia demonstrou edge após custos e correção estatística.
3. Prioridade absoluta: validação científica rigorosa.

### Tarefas para Claude Code
1. Implementar purged cross-validation e cálculo de Deflated Sharpe Ratio no módulo de backtest.
2. Adicionar custos explícitos de 0,30% por operação completa em todos os simuladores.
3. Criar testes automatizados que falhem se houver look-ahead ou data leakage.
4. Documentar todos os resultados negativos de forma versionada.
5. **Não** expandir agentes, **não** conectar IA paga, **não** alterar main, **não** reduzir controles de risco.

### Critérios de Aceitação
- Qualquer nova estratégia deve superar buy-and-hold após custos e passar DSR > 0,95.
- Todos os experimentos devem ser reproduzíveis a partir do código versionado.

### Referências
- López de Prado — Advances in Financial Machine Learning
- Documentos em `research/grok/`

**Fim do handoff.**
---

## Adendo — 14/12/2026 (Fase 06.3, registrado por Claude Code a pedido do proprietário)

Este adendo **não altera** as tarefas e restrições acima. Ele corrige um mal-entendido e registra a decisão do proprietário sobre os agentes.

### Os seis agentes já funcionavam no backend

ATLAS, ORACLE, PULSE, LEVIATHAN, MACRO e NEURAL estão implementados no **backend** desde a integração oficial:
- `src/palacio/orchestrator/analysts.py`;
- `src/palacio/data/intelligence.py`;
- `src/palacio/quant/neural.py`.

Eles usam fontes públicas e gratuitas, sem IA paga, e continuam subordinados ao motor de risco.

A classificação "sem implementação funcional" da Fase 06.2 valia só para o **site**. Lá, `src/lib/agents/pipeline.ts` os mantém como `pendente`, porque o site roda um pipeline próprio em TypeScript.

### Decisão do proprietário (14/12/2026)

- **Manter o conjunto atual de 24 agentes.** Nenhum agente novo. Isso é coerente com "não expandir agentes".
- A Fase 06.3 **não criou agentes**. Ela deu aos seis existentes:
  - monitoramento verdadeiro das fontes (latência, sucesso, SHA-256 da resposta);
  - o calendário do FOMC (MACRO) e as taxas da rede (LEVIATHAN);
  - indicadores de qualidade de dados (ATLAS);
  - avisos dos resultados negativos (PULSE e NEURAL).

  Branch: `research/fase-06-3`.
- **O trabalho pendente no site é de integração, não de implementação.** O site deve consumir os agentes do backend:
  - `GET /api/office`;
  - `WS /ws/events`;
  - `GET /api/agents/{id}/card`;
  - `GET /api/operations/health`.

  O pipeline local fica só para o modo Demonstração e para o laboratório de replay.

### Compatibilidade com os critérios deste handoff

- Custos: o laboratório usa 0,10% de taxa + 0,05% de deslizamento por lado (≈ 0,30% por operação completa) mais impacto.
- Nenhuma estratégia foi aprovada. Nenhuma passa "superar buy-and-hold após custos + DSR > 0,95". As duas regras em observação prospectiva **não** estão aprovadas.
- `main` intacta. Nada de IA paga. Motor de risco inalterado.

Detalhes: `docs/fase-06-3/AGENTS_FUNCTIONAL_STATUS.md` e `docs/fase-06-3/REPOSITORY_INTEGRATION_PLAN.md`, na branch `research/fase-06-3`.
