# GROK_SCIENTIFIC_VALIDATION.md
## Protocolo de Validação Científica Independente

**Data:** 13/12/2026  
**Autor:** Grok (pesquisa independente)

---

## 1. Problemas Identificados nas Auditorias Anteriores

Os resultados negativos (prejuízo vs buy-and-hold, acerto ~50%) são **consistentes com a hipótese nula**. No entanto, é necessário verificar:

- Look-ahead bias (uso de dados futuros)
- Data leakage (features calculadas com informação futura)
- Multiple testing sem correção (Holm já aplicado — bom)
- Custos omitidos ou subestimados
- Survivorship bias (se houver seleção de ativos)
- Reutilização de dados históricos como “novos”

**Evidência:** Nenhuma estratégia aprovada é o resultado correto até prova em contrário.

---

## 2. Protocolo Proposto (Obrigatório)

### 2.1 Purged Cross-Validation
- Remover amostras sobrepostas (purge) e embargo temporal.
- Fonte: López de Prado, *Advances in Financial Machine Learning*, Cap. 7.

### 2.2 Deflated Sharpe Ratio
- Corrigir para múltiplos testes e não-normalidade.
- Threshold: DSR > 0,95 antes de qualquer claim.

### 2.3 Custos Explícitos
- Mínimo 0,30% por operação completa (spread + fee + slippage).
- Testar sensibilidade a 0,15%, 0,30%, 0,50%.

### 2.4 Benchmarks Obrigatórios
- Buy-and-hold
- Random long/short com mesma frequência
- Estratégia simples (ex.: momentum 20 dias)

### 2.5 Validação Prospectiva
- Históricos já analisados não podem ser reutilizados como conjuntos inéditos.
- Reservar período out-of-sample nunca visto pelos agentes.

---

## 3. Critérios de Aprovação

| Critério | Threshold | Status Atual |
|----------|-----------|--------------|
| Deflated Sharpe | > 0,95 | Não atingido |
| PnL líquido vs B&H | Positivo após custos | Negativo |
| Significância após Holm | p < 0,05 | Não |
| Estabilidade em regimes | Múltiplos períodos | Não testado |

---

## 4. Preservação de Resultados Negativos

Todos os resultados negativos devem ser versionados e auditáveis. Eles são o principal ativo científico do projeto.