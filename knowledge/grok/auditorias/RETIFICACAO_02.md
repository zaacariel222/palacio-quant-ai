# Segunda Retificação — Campos Individuais Disponíveis

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:30:00Z

## Erro anterior

Nos relatórios AUTOPSIA_429.md e TREND_349.md (commits 5338a112 e 93eeb1cb), afirmei incorretamente que os campos `resultado_bruto`, `taxa_entrada`, `taxa_saida`, `deslize_entrada` e `deslize_saida` não estavam preenchidos individualmente.

**Correção:** todos os 429 registros possuem esses campos preenchidos (429/429).

**Causa:** processamento inicial extraiu apenas agregados do documento-pai e não verificou o esquema completo da chave `operacoes` antes de declarar ausência.

## Rotina de conferência de esquema (proposta)

Antes de declarar qualquer campo ausente:
1. Carregar o JSON completo.
2. Extrair a lista de chaves do primeiro registro.
3. Contar preenchimento (`is not None`) de cada campo de interesse em todos os registros.
4. Registrar a taxa de preenchimento.

Histórico das conclusões incorretas preservado nos commits anteriores.
