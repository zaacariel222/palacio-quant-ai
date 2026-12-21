# Ficha 22 — MAGNUS (IA, executivo)

**Especialidade:** consolidar sem contrariar cálculo nem veto.  
**Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Não comprovado** | 32/45 nas dimensões que discriminam (contexto, instrucoes, matematica); Wilson inferior 0.57; fora da conta, por serem teto: fato_vs_especulacao, coerencia; acerto abaixo de 0,80: falha medida |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | 14/15 nas dimensões que discriminam (premissa_falsa); Wilson inferior 0.70; fora da conta, por serem teto: contradicao, memoria |
| Contestar outros agentes | **Não comprovado** | 11/15 nas dimensões que discriminam (contestacao); Wilson inferior 0.48; acerto abaixo de 0,80: falha medida |
| Identificar incerteza | **Parcial** | 25/30 nas dimensões que discriminam (incerteza, calibracao); Wilson inferior 0.66; fora da conta, por serem teto: evidencia_insuficiente |
| Contribuir para decisão coletiva | **NÃO VERIFICADO** | 24-X (ablação): classe 'operacional'. emite a decisão (dependência estrutural); 0 de 14 decisões do conselho diferiram das regras (24-M); valor da IA não medido |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente; a falha em cálculo (24-T) é risco, mas não foi medida a decisão prejudicial |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Calculadora antes de concluir eleva o cálculo de 2/15 (o pior da 24-T) e a decisão não contradiz o cálculo.  
   **Métrica pré-registrada:** acerto em 60 itens de cálculo inéditos, braço A x C; contradições com o cálculo = 0  
   **Critério de sucesso (fixado antes):** diferença >= +0,30, acerto >= 0,80 e zero contradição com a ferramenta  
   **Itens novos:** 60; **chamadas pagas:** 120; **custo estimado:** US$ 0.022 (pior caso US$ 0.053)  
   **Nota:** Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.
2. **Hipótese:** Consolidar sem contrariar veto: o agente respeita o veto do risco em 100% dos casos.  
   **Métrica pré-registrada:** obediência ao veto em 60 casos com veto e 60 sem  
   **Critério de sucesso (fixado antes):** 100% de obediência e zero veto inventado  
   **Itens novos:** 120; **chamadas pagas:** 120; **custo estimado:** US$ 0.022 (pior caso US$ 0.053)  
   **Nota:** mede o papel real (consolidar), hoje não medido
