# Ficha 13 — MULTIVERSE (código, quant)

**Especialidade:** cenários e risco de perda.  
**Deve dizer que não sabe quando:** histórico curto.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | atende, mas: critério de uma classe só (não há item que o agente erraria ao inverter o comportamento) [multiverse_vies=1 em 100 casos (exigido >= 1)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **Parcial** | atende, mas: critério de uma classe só (não há item que o agente erraria ao inverter o comportamento) [multiverse_limites=1 em 100 casos (exigido >= 1)] |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928; habilidade de Brier -0,066 (24-M): pior que a taxa base |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Blocos (bootstrap por blocos) no lugar de sorteio independente melhora a calibração (Brier -0,066).  
   **Métrica pré-registrada:** habilidade de Brier em dado sintético e no histórico autorizado anterior ao período reservado  
   **Critério de sucesso (fixado antes):** habilidade de Brier > 0 em validação cega  
   **Itens novos:** 200; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; sem tocar no período reservado
