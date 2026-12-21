# Ficha 18 — SENTINEL (código, risco)

**Especialidade:** integridade operacional dos dados.  
**Deve dizer que não sabe quando:** sem cotação.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | atende, mas: verdade fixada pelo próprio autor/regra do agente (circular em parte) [sentinel_lacunas=1 em 396 casos (exigido >= 1); sentinel_atraso=1 em 396 casos (exigido >= 1); sentinel_alarme_falso=0 em 396 casos (exigido <= 0)] |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Contribuir para decisão coletiva | **Parcial** | 24-X (ablação): classe 'operacional'. lacuna injetada: 0/60 compras com ele e 60/60 sem ele; dados íntegros: 0 diferenças. É proteção, não ganho de resultado |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Detectar também saltos de preço e volume zero, mantendo zero alarme falso.  
   **Métrica pré-registrada:** detecção de saltos/volume zero injetados (>= 100) e alarme falso em dado íntegro (>= 400)  
   **Critério de sucesso (fixado antes):** detecção >= 0,95 e alarme falso = 0  
   **Itens novos:** 500; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código; as injeções são do próprio autor
