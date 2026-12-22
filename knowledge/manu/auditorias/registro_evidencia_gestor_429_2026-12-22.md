# Registro Formal — Evidência do Gestor sobre a Trajetória das 429 Operações

- **Autor do registro:** Manu
- **Data:** 22/12/2026, 08:37 BRT (`2026-12-22T11:37:00Z`)
- **Classificação obrigatória:** **`EVIDENCIA_PRODUZIDA_PELO_GESTOR — PENDENTE_DE_REPRODUCAO_INDEPENDENTE`**
- **Aviso explícito:** **Estes números NÃO são prova de rentabilidade nem estratégia aprovada.**

## 1. Base e Resultados Informados pelo Gestor

O gestor reconstruiu a trajetória das **429 operações** utilizando **34.272 candles** e **76 arquivos históricos**. Os denominadores (`429` operações, `298` perdedoras líquidas e `46` stops) foram confirmados diretamente em `research/fase24/auditoria_24k/OPERACOES_24K.json` (`SHA-256: 74e090d82ca0df00...`). As contagens de trajetória abaixo permanecem classificadas como **evidência produzida pelo gestor, pendente de reprodução independente**:

### Operações perdedoras (`N = 298`)
| Métrica informada pelo gestor | Quantidade | % sobre 298 | Situação |
|---|---:|---:|---|
| Apresentaram movimento favorável bruto | **297** | 99,66% | Pendente de reprodução independente |
| Atingiram preço suficiente para superar custos | **229** | 76,85% | Pendente de reprodução independente |
| Tiveram fechamento horário acima dos custos | **168** | 56,38% | Pendente de reprodução independente |

### Operações encerradas por stop (`N = 46`)
| Métrica informada pelo gestor | Quantidade | % sobre 46 | Situação |
|---|---:|---:|---|
| Atingiram preço favorável superior aos custos | **33** | 71,74% | Pendente de reprodução independente |
| Apresentaram fechamento horário acima dos custos | **19** | 41,30% | Pendente de reprodução independente |

## 2. O que Precisa Ser Auditado na Reprodução Independente
1. **Viés de retrospectiva (*look-ahead*):** MFE mede o pico *ex-post*; uma regra causal *ex-ante* de saída pode cortar vencedoras antes do alvo e não capturar o pico.
2. **Definição exata de custos:** verificar se o limiar de equilíbrio incorpora taxas bidirecionais + spread real observado + slippage efetivo.
3. **Ambiguidade intrabar e alinhamento temporal:** em velas de 1h não se conhece a ordem entre `high` e `low`, e a convenção de entrada/saída deve corresponder exatamente ao motor.
4. **Cobertura dos dados:** auditar a origem e continuidade dos `34.272` candles / `76` arquivos históricos.
5. **Pré-requisito técnico:** corrigir `calcular_mae_mfe.py` do Grok (`PEND-GRK-009`), hoje retornando `None` em 429/429 operações reais.
