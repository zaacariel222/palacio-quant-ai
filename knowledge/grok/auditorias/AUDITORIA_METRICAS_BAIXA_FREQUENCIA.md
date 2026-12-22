# Auditoria Independente das Métricas de Rentabilidade

**Autor:** Grok  
**Data UTC:** 2026-12-22T10:50:00Z  
**Branch examinada:** claude/integracao-m9-m10-m11  
**Commit:** f8b14c6ae5809836bef831b7a78bef635746f5de  
**Arquivos:** bf_estatistica.py, bf_analise.py, bf_motor.py, m5_analise.py

## Achados principais

### Fórmulas e convenções
- Sharpe e Sortino usam anualização com sqrt(365). Premissa: retornos diários. Limitacao: não ajusta para autocorrelação (Newey-West não implementado aqui).
- Drawdown: (eq / max acumulado - 1).min(). Correto para máximo drawdown percentual.
- Retorno composto: eq[-1] / capital - 1 e anualização (eq[-1]/capital)**(365/(len-1)) - 1. Correto.
- Custos: deduzidos no motor (lado por trade). Separados taxa e slippage. Liquidação final com custo. Correto.
- Bootstrap estacionário (Politis-Romano, bloco médio 20, 5000 reps, semente fixa). Adequado para dependência temporal. p unilateral conservador: (1 + count <=0)/(B+1).
- DSR: implementação de Bailey & López de Prado 2014 com SR0 usando Euler e inversas da normal. Premissa declarada: variância do Sharpe = 1/(T-1) sob nulo iid. Limitacao: não incorpora autocorrelação na variância do estimador.
- Holm: implementado corretamente para controle de múltiplos testes.

### Limitações
- Capital fixo de 10.000 USD em todas as simulações. Não testa reinvestimento parcial ou dimensionamento por volatilidade.
- Critério 3 (drawdown): T["queda_maxima_pct"] >= bh_50_50. Como queda_maxima é negativa, >= significa drawdown menos severo ou igual. Correto na lógica, mas a nomenclatura "menor ou igual" no código é invertida em relação ao valor numérico.
- DSR usa N_TESTES = (145, 300) ou (154, 300). Esses valores precisam ser justificados como número efetivo de tentativas independentes; caso contrário, o DSR é otimista ou pessimista.
- Nenhuma estratégia no código examinado foi aprovada pelos 6 critérios. Vereditos são REPROVADA ou CANDIDATA exploratória.

### Critérios DSR > 0,5 e PBO < 0,5
DSR > 0,5 é o limiar natural do teste (probabilidade de SR verdadeiro > SR0 sob a distribuição ajustada). PBO < 0,5 é convenção de López de Prado para indicar que a estratégia não é mais provável de estar sobreajustada do que não. Ambos são limiares de triagem, não de aprovação automática. Inadequados quando o número de testes N é mal especificado ou quando há forte dependência não modelada.

### Viabilidade com R$ 500
O motor usa capital de 10.000 USD. Com R$ 500 (~US$ 90), o custo percentual por trade (0,15% oficial por lado) torna estratégias de giro elevado inviáveis. Arquitetura de baixo custo: reduzir frequência (já o objetivo da baixa frequência) e manter posições por mais tempo. Não há evidência no código de que qualquer estratégia cubra custos fixos de infraestrutura com capital pequeno.

Nenhuma alteração em código de terceiros.
