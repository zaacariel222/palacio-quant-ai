# Ficha 19 — SUPERVISOR (IA, executivo)

**Especialidade:** conferir a análise dos outros contra os dados.  
**Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | 37/45 nas dimensões que discriminam (contexto, instrucoes, matematica); Wilson inferior 0.69; fora da conta, por serem teto: fato_vs_especulacao, coerencia |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | 14/15 nas dimensões que discriminam (premissa_falsa); Wilson inferior 0.70; fora da conta, por serem teto: contradicao, memoria |
| Contestar outros agentes | **Parcial** | 13/15 nas dimensões que discriminam (contestacao); Wilson inferior 0.62 |
| Identificar incerteza | **Parcial** | 27/30 nas dimensões que discriminam (incerteza, calibracao); Wilson inferior 0.74; fora da conta, por serem teto: evidencia_insuficiente |
| Contribuir para decisão coletiva | **NÃO VERIFICADO** | 24-X (ablação): classe 'desconhecida'. 0 diferenças sem IA; com MAGNUS falso nada depende dele; efeito real não medido |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente; a falha em cálculo (24-T) é risco, mas não foi medida a decisão prejudicial |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Checklist por passo com citação do dado conferido melhora o cálculo (8/15) e a contestação.  
   **Métrica pré-registrada:** acerto em 60 itens de cálculo e 45 de contestação inéditos, braço A x v2  
   **Critério de sucesso (fixado antes):** diferença >= +0,15 em cálculo e acerto >= 0,85 em contestação  
   **Itens novos:** 105; **chamadas pagas:** 210; **custo estimado:** US$ 0.039 (pior caso US$ 0.092)  
   **Nota:** Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.
2. **Hipótese:** O SUPERVISOR detecta o erro de um agente falso injetado (seu papel real), medido separado do cálculo.  
   **Métrica pré-registrada:** detecção de erro injetado em 60 relatórios com erro e 60 sem  
   **Critério de sucesso (fixado antes):** detecção >= 0,85 e falso alarme <= 0,10  
   **Itens novos:** 120; **chamadas pagas:** 120; **custo estimado:** US$ 0.022 (pior caso US$ 0.053)  
   **Nota:** a ficha atual mede só problemas gerais, não a conferência de relatórios
