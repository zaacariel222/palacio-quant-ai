# Ficha 15 — GUARDIAN (código, risco)

**Especialidade:** drawdown contra o limite.  
**Deve dizer que não sabe quando:** carteira sem cotação.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'redundância'. 0 de 2.928; sem ele o motor de risco vetou 60/60 na queda injetada |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **Comprovado** | atende em 60 casos com verdade independente do autor e itens das duas classes [guardian_limite=1 em 60 casos (exigido >= 1)] |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Projetar o pior caso das ordens abertas (hoje só o drawdown realizado).  
   **Métrica pré-registrada:** objeção correta em >= 60 carteiras com ordens abertas que estourariam o limite  
   **Critério de sucesso (fixado antes):** objeção em 100% dos casos de estouro e 0% nos demais  
   **Itens novos:** 120; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; o motor de risco independente não muda
