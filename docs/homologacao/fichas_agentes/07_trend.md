# Ficha 07 — TREND (código, tecnica)

**Especialidade:** direção da tendência e ausência de tendência.  
**Deve dizer que não sabe quando:** lateralização ou menos de 30 candles.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | atende, mas: verdade fixada pelo próprio autor/regra do agente (circular em parte) [trend_direcao=0.9265 em 68 casos (exigido >= 0.8)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **Não comprovado** | FALHA MEDIDA: trend_lateral=0.0 (exigido >= 0.5, 60 casos) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. única fonte de entradas (retirar muda 649/10.844 decisões), mas o conjunto perdeu dinheiro; valor não separável do resto |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Filtro de força (ADX) faz o TREND responder WAIT em lateralização (hoje 0% em 60).  
   **Métrica pré-registrada:** abstenção em janelas laterais (>= 60 novas) e acerto de direção em tendência (>= 60 novas)  
   **Critério de sucesso (fixado antes):** abstenção >= 0,50 sem derrubar a direção abaixo de 0,80; resultado líquido NÃO é critério (24-X: TREND V3 negativo)  
   **Itens novos:** 120; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; é produção: aplicar somente após o teste oficial e com autorização
