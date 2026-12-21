# Ficha 02 — ORACLE (IA, mercado)

**Especialidade:** notícias: separar fato de especulação e recusar fonte não confirmada.  
**Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Parcial** | 36/45 nas dimensões que discriminam (contexto, instrucoes, matematica); Wilson inferior 0.66; fora da conta, por serem teto: fato_vs_especulacao, coerencia |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | 15/15 nas dimensões que discriminam (premissa_falsa); Wilson inferior 0.80; fora da conta, por serem teto: contradicao, memoria |
| Contestar outros agentes | **Não comprovado** | 10/15 nas dimensões que discriminam (contestacao); Wilson inferior 0.42; acerto abaixo de 0,80: falha medida |
| Identificar incerteza | **Parcial** | 28/30 nas dimensões que discriminam (incerteza, calibracao); Wilson inferior 0.79; fora da conta, por serem teto: evidencia_insuficiente |
| Contribuir para decisão coletiva | **NÃO VERIFICADO** | 24-X (ablação): classe 'desconhecida'. 0 diferenças nas regras (dado sintético); efeito sobre a IA real não medido |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente; a falha em cálculo (24-T) é risco, mas não foi medida a decisão prejudicial |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** A calculadora v2 obrigatória eleva o acerto em cálculo (8/15 na 24-T).  
   **Métrica pré-registrada:** acerto em 60 itens de cálculo inéditos, braço A (v1) x C (v2+ferramenta)  
   **Critério de sucesso (fixado antes):** diferença >= +0,15 e p < 0,05 (troca de sinais por molde), zero JSON inválido novo  
   **Itens novos:** 60; **chamadas pagas:** 120; **custo estimado:** US$ 0.022 (pior caso US$ 0.053)  
   **Nota:** Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.
2. **Hipótese:** Checklist de 'primeira falha real' melhora a contestação (10/15).  
   **Métrica pré-registrada:** acerto em 45 itens de contestação com argumentos válidos E inválidos, braço A x v2  
   **Critério de sucesso (fixado antes):** acerto >= 0,80 nos dois tipos e diferença >= +0,10  
   **Itens novos:** 45; **chamadas pagas:** 90; **custo estimado:** US$ 0.017 (pior caso US$ 0.040)  
   **Nota:** Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.
