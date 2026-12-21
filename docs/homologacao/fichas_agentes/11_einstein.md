# Ficha 11 — EINSTEIN (código, quant)

**Especialidade:** significância estatística sem falso positivo.  
**Deve dizer que não sabe quando:** menos de 30 retornos ou sem variação.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928; utilidade não medida |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **Parcial** | atende, mas: critério de uma classe só (não há item que o agente erraria ao inverter o comportamento) [einstein_falso_positivo=0.0475 em 400 casos (exigido <= 0.07)] |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Correção de autocorrelação mantém o falso positivo <= 7% e ganha poder em séries com efeito real simulado.  
   **Métrica pré-registrada:** falso positivo em ruído (>= 400) E detecção em séries com efeito conhecido (>= 400)  
   **Critério de sucesso (fixado antes):** falso positivo <= 0,07 e detecção >= 0,80 para efeito moderado  
   **Itens novos:** 800; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; hoje só o lado do falso positivo foi medido
