# Ficha 16 — CAPITAL (código, risco)

**Especialidade:** exposição da carteira.  
**Deve dizer que não sabe quando:** carteira sem cotação.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Comprovado** | atende em 60 casos com verdade independente do autor e itens das duas classes [capital_exposicao=1 em 60 casos (exigido >= 1)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'redundância'. 0 de 2.928; limites de exposição já estão em risk/engine.py |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Exposição por correlação, além da exposição nominal.  
   **Métrica pré-registrada:** erro absoluto da exposição por correlação contra cálculo analítico em >= 60 carteiras  
   **Critério de sucesso (fixado antes):** erro <= 1e-9 (aritmética exata)  
   **Itens novos:** 60; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código
