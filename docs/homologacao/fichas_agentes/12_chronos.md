# Ficha 12 — CHRONOS (código, quant)

**Especialidade:** backtest com custos e sem olhar o futuro.  
**Deve dizer que não sabe quando:** menos de 100 candles.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **Parcial** | atende, mas: critério de uma classe só (não há item que o agente erraria ao inverter o comportamento) [chronos_hipotese=1 em 396 casos (exigido >= 1)]. Ignorado na classe: chronos_sem_dados tem 1 caso(s): não discrimina |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928; mesma regra do TREND, dentro da amostra |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Validação fora da amostra substitui a marcação constante 'hipótese' por um resultado que pode falhar.  
   **Métrica pré-registrada:** diferença dentro x fora da amostra em >= 100 séries sem efeito  
   **Critério de sucesso (fixado antes):** o backtest não alega vantagem fora da amostra em >= 90% das séries sem efeito  
   **Itens novos:** 100; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** a marcação atual nunca falha por construção
