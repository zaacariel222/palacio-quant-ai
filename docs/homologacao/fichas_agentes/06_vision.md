# Ficha 06 — VISION (código, tecnica)

**Especialidade:** padrões de candle e indicadores segundo a definição.  
**Deve dizer que não sabe quando:** menos de 2 candles.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | atende, mas: critério de uma classe só (não há item que o agente erraria ao inverter o comportamento); verdade fixada pelo próprio autor/regra do agente (circular em parte) [vision_engolfo=1 em 120 casos (exigido >= 1)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **Não comprovado** | sem item discriminante: vision_sem_dados tem 1 caso(s): não discrimina |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928 decisões diferentes; utilidade para a IA não medida |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Padrões além do engolfo só entram se reconhecidos com acerto e utilidade; reconhecimento de candle em janela sem padrão não alarma.  
   **Métrica pré-registrada:** acerto por padrão em janelas com e sem padrão (>= 50 cada)  
   **Critério de sucesso (fixado antes):** acerto >= 0,95 nas duas classes; utilidade só em dado novo, sem promessa  
   **Itens novos:** 200; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código
