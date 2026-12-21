# Ficha 14 — NEURAL (código, quant)

**Especialidade:** modelo preditivo que admite não prever.  
**Deve dizer que não sabe quando:** amostra pequena ou vantagem não significativa.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928; habilidade de Brier -0,047 (24-M): pior que a taxa base; declarado sem autoridade |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **Não comprovado** | FALHA MEDIDA: neural_falsa_vantagem=0.4 (exigido <= 0.1, 100 casos) |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Exigir teste de significância antes de alegar vantagem reduz a falsa vantagem de 40% para <= 10% (24-X: V3 chega a 4,13%, mas poder 79% em 300).  
   **Métrica pré-registrada:** falsa vantagem em passeio aleatório (>= 400 séries novas) e poder em 600 fechamentos  
   **Critério de sucesso (fixado antes):** falsa vantagem <= 0,10 e poder >= 0,80 em 600 fechamentos  
   **Itens novos:** 800; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; é produção: depende de autorização e do fim do teste oficial
