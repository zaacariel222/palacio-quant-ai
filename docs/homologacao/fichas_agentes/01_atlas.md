# Ficha 01 — ATLAS (código, mercado)

**Especialidade:** qualidade e consolidação dos dados de mercado.  
**Deve dizer que não sabe quando:** menos de 25 candles.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | atende, mas: verdade fixada pelo próprio autor/regra do agente (circular em parte) [atlas_lacunas=1 em 396 casos (exigido >= 1); atlas_alarme_falso=0 em 396 casos (exigido <= 0)] |
| Contestar outros agentes | **NÃO VERIFICADO** | nunca medido para este agente (sem medidor ou sem item discriminante gravado) |
| Identificar incerteza | **Não comprovado** | sem item discriminante: atlas_sem_dados tem 1 caso(s): não discrimina |
| Contribuir para decisão coletiva | **Não comprovado** | 24-X (ablação): classe 'operacional'. saída usada em dossiê e regime; 0 decisões diferentes ao retirar; o bloqueio por lacuna é do SENTINEL |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Detectar saltos de preço melhora a detecção de dado ruim sem aumentar alarme falso.  
   **Métrica pré-registrada:** recall de saltos injetados e alarmes falsos em dados íntegros  
   **Critério de sucesso (fixado antes):** recall >= 0,95 em >= 100 saltos injetados com semente nova E alarmes falsos <= 0 em >= 400 janelas íntegras  
   **Itens novos:** 500; **chamadas pagas:** 0; **custo estimado:** US$ 0.000 (pior caso US$ 0.000)  
   **Nota:** só código e dados locais; mudança em produção só após autorização
