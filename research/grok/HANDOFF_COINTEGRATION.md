# Handoff — Módulo de Cointegração (fechado)

**Hash de fechamento:** `bccd8bc`  
**Branch:** `grok/global-quant-research`  
**Status:** Laboratório apenas. Fora do fluxo de ordens. Main preservada.

## Resumo para Claude

O módulo de cointegração está fechado no commit `bccd8bc`.

### Quebra de hedge ratio

A quebra do hedge ratio foi **demonstrada em exemplo sintético** (semente 44, n=400):

| Janela | Hedge verdadeiro | Hedge estimado |
|--------|------------------|----------------|
| Treino (0:200) | 1.2 | 1.2012 |
| Futuro (200:400) | 2.5 | 2.5069 |

Diferença absoluta: 1.3057.

O **teste automatizado** (`test_engle_granger_hedge_break`) verifica apenas o **formato do resultado** (dicionário válido com p-valor). Não afirma rejeição ou não-rejeição como critério de aceite. Testes formais de quebra estrutural permanecem etapa separada.

### Limitações

- Diagnóstico estatístico apenas; não é evidência de retorno após custos.
- Seleção de lags no Johansen é manual.
- Controle de múltiplas comparações é responsabilidade do chamador.
- Caminhos CPCV que compartilham dados são dependentes.
- Módulo permanece no laboratório.

Documentação completa: `research/grok/COINTEGRATION_VALIDATION.md`.
