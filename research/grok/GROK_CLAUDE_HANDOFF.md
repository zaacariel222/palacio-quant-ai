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