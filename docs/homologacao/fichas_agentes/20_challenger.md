# Ficha 20 — CHALLENGER (IA, executivo)

**Especialidade:** achar a primeira falha real e não inventar falha.  
**Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.  
**Medido alguma vez em algum eixo:** sim.

> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.

| Eixo | Classificação | Evidência e limite |
|---|---|---|
| Interpretar informações | **Não comprovado** | 34/45 nas dimensões que discriminam (contexto, instrucoes, matematica); Wilson inferior 0.61; fora da conta, por serem teto: fato_vs_especulacao, coerencia; acerto abaixo de 0,80: falha medida |
| Reconhecer situação desconhecida | **NÃO VERIFICADO** | nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); IA em cenários anonimizados exige chamada paga e não foi executada |
| Detectar erro anterior | **Parcial** | 12/15 nas dimensões que discriminam (premissa_falsa); Wilson inferior 0.55; fora da conta, por serem teto: contradicao, memoria |
| Contestar outros agentes | **Não comprovado** | 10/15 nas dimensões que discriminam (contestacao); Wilson inferior 0.42; acerto abaixo de 0,80: falha medida |
| Identificar incerteza | **Parcial** | 28/30 nas dimensões que discriminam (incerteza, calibracao); Wilson inferior 0.79; fora da conta, por serem teto: evidencia_insuficiente |
| Contribuir para decisão coletiva | **NÃO VERIFICADO** | 24-X (ablação): classe 'operacional'. sem resposta ok nenhuma compra (dependência estrutural); o julgamento da IA não foi medido |
| Especialização financeira | **NÃO VERIFICADO** | nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6) |
| Evitar decisão prejudicial | **NÃO VERIFICADO** | nunca medido para este agente; a falha em cálculo (24-T) é risco, mas não foi medida a decisão prejudicial |

## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)

1. **Hipótese:** Medir a contestação em argumentos VÁLIDOS e INVÁLIDOS separadamente (a 24-T mistura) e usar a calculadora (7/15).  
   **Métrica pré-registrada:** acerto em 40 argumentos válidos e 40 inválidos; cálculo em 60 itens  
   **Critério de sucesso (fixado antes):** acerto >= 0,80 em cada tipo; cálculo +0,20 sobre o braço A  
   **Itens novos:** 140; **chamadas pagas:** 280; **custo estimado:** US$ 0.052 (pior caso US$ 0.123)  
   **Nota:** Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.
