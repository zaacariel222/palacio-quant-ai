# Ficha 23 — EXECUTOR (código, execucao)

**Especialidade:** executar somente em simulação e com aprovação do risco.  
**Deve dizer que não sabe quando:** sem aprovação vigente.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'operacional'. 0 diferenças: quem executa é o broker |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Criar medidor por agente: nenhuma ordem sem aprovação do risco, em casos adversários (aprovação vencida, duplicada, de outra conta).  
   **Métrica pré-registrada:** ordens executadas sem aprovação válida em >= 100 casos adversários  
   **Critério de sucesso (fixado antes):** 0 ordens indevidas e 100% das aprovadas executadas  
   **Itens novos:** 200; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; hoje coberto pelos testes do motor, sem medidor por agente
