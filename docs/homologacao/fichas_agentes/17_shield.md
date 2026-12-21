# Ficha 17 — SHIELD (código, risco)

**Especialidade:** resultado da posição sobre o custo.  
**Deve dizer que não sabe quando:** sem posição.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Comprovado** | atende em 60 casos com verdade independente do autor e itens das duas classes [shield_pnl=1 em 60 casos (exigido >= 1)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **NÃO VERIFICADO** | 24-X (ablação): classe 'desconhecida'. o teste da 24-X usou carteira sem posição e não o exercita |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Exercitar o SHIELD com posição aberta no fluxo completo (a 24-X não o exercitou) e alertar a aproximação do stop.  
   **Métrica pré-registrada:** resultado e alerta em >= 60 posições com stop próximo e longe  
   **Critério de sucesso (fixado antes):** resultado exato; alerta nos casos de aproximação e nenhum nos demais  
   **Itens novos:** 120; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código
