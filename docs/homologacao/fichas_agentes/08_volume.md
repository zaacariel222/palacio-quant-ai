# Ficha 08 — VOLUME (código, tecnica)

**Especialidade:** volume relativo e liquidez.  
**Deve dizer que não sabe quando:** sem histórico de volume.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **Parcial** | atende, mas: verdade fixada pelo próprio autor/regra do agente (circular em parte) [volume_baixa_liquidez=0.9937 em 158 casos (exigido >= 0.9)] |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'operacional'. retirar muda 110 decisões nas regras (-1,28 pp), indício e não teste; controle aleatório não concluído; na produção não trava nada |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **Não comprovado** | FALHA MEDIDA: volume_manipulacao=0.0 (exigido >= 0.5, 128 casos) |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Detector de pico artificial seguido de colapso, em velas de 1 h, sem marcar rompimento legítimo (24-X: VOLUME V3 reprovado).  
   **Métrica pré-registrada:** recall de picos injetados e taxa de alerta em rompimentos legítimos  
   **Critério de sucesso (fixado antes):** recall >= 0,50 (critério da ficha) E alerta em rompimento legítimo dentro do limite do protocolo 24-X  
   **Itens novos:** 300; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; injeções são do próprio autor: não prova manipulação real
