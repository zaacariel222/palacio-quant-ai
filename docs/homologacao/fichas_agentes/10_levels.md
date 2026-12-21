# Ficha 10 — LEVELS (código, tecnica)

**Especialidade:** suporte, resistência e rompimento.  
**Deve dizer que não sabe quando:** menos de 21 candles.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | atende, mas: verdade fixada pelo próprio autor/regra do agente (circular em parte) [levels_rompimento=1 em 60 casos (exigido >= 0.9); levels_falso=1 em 60 casos (exigido >= 0.9)] |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'desconhecida'. 0 de 2.928; utilidade não medida |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Registrar o rompimento que falhou como evento próprio e medir contra rótulo que NÃO seja a regra do agente.  
   **Métrica pré-registrada:** acerto contra rótulo externo (ex.: fechamento 5 candles depois) em >= 100 janelas  
   **Critério de sucesso (fixado antes):** acerto >= 0,70 contra rótulo independente, sem promessa de lucro  
   **Itens novos:** 100; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** o rótulo atual quase repete a regra do agente (circular)
