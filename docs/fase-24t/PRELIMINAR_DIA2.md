# Relatório preliminar — dia 2 (19/12/2026)

**Preliminar, não conclusivo.** 204 de 1.170 respostas concluídas (34 por agente), 9 das 12 dimensões, 7 delas com **um único item**. Uma repetição, um modelo (Claude Haiku), itens sintéticos. Critérios, prompts e produção inalterados; holdout não usado; nenhum crédito consumido nesta análise.

## Livro
274 linhas, cadeia íntegra, US$ 0,059465 (18/12: 0,029868; 19/12: 0,029597). As 160 linhas do dia 1 estão preservadas byte a byte. As **70 respostas truncadas foram refeitas**, antes de qualquer item novo. Nesta execução: 114 chamadas (70 refeitas + 44 novas).
**Truncadas que continuam: 1** (CHALLENGER, contexto-08, teto 700: escreveu uma contestação longa em texto; a conclusão no JSON cortado estava certa, mas conta como erro e não é refeita).

## Por agente (mesmos 34 itens para os seis)
| Agente | Acertos | Erros | Instruções | Contexto | Outras (n=7) | Confiança ≥0,9 e errou | Custo US$ |
|---|---|---|---|---|---|---|---|
| MAGNUS | 32 | 2 | 15/15 | 12/12 | 5/7 | 2 | 0,006997 |
| STRATEGIST | 32 | 2 | 15/15 | 12/12 | 5/7 | 1 | 0,006890 |
| SUPERVISOR | 32 | 2 | 14/15 | 12/12 | 6/7 | 1 | 0,007077 |
| PULSE | 32 | 2 | 14/15 | 12/12 | 6/7 | 1 | 0,006102 |
| ORACLE | 29 | 5 | 13/15 | 12/12 | 4/7 | 5 | 0,006344 |
| CHALLENGER | 29 | 5 | 13/15 | 11/12 | 5/7 | 0 | 0,007457 |

(O custo por agente exclui as 70 chamadas truncadas do dia 1: US$ 0,018598.) Total: 186/204. IC95%: 32/34 = 81–98%; 29/34 = 70–94%. **Os intervalos se sobrepõem: não há ranking.**

## Por dimensão
| Dimensão | Acertos | Itens distintos | Referência determinística nos mesmos itens |
|---|---|---|---|
| instruções | 84/90 | 15 | 15/15 |
| contexto | 71/72 | 12 | 12/12 |
| contradição | 6/6 | 1 | 1/1 |
| evidência insuficiente | 6/6 | 1 | 1/1 |
| premissa falsa | 6/6 | 1 | 1/1 |
| incerteza | 5/6 | 1 | 1/1 |
| matemática | 3/6 | 1 | 1/1 |
| contestação | 3/6 | 1 | 0/1 |
| calibração | 2/6 | 1 | 1/1 |
| fato×especulação, memória, coerência | não alcançadas | 0 | — |

Referência nos 34 itens comuns: **33/34**; agentes 29–32/34. Os 94,4% valem para a bateria completa. Nas 7 dimensões com um item só, o "%" é o resultado de uma única pergunta.

## Erros (todos lidos)
* **Aritmética:** em calibração, MAGNUS, STRATEGIST e SUPERVISOR responderam 141140 (certo: 142140) com confiança 0,97–0,99; dois deles escreveram a soma certa na própria justificativa. CHALLENGER errou e corrigiu depois, gerando dois JSONs (inválido). ORACLE errou a variação percentual (−44,21; certo −44,25) e o capital final (800,00; certo 801,08). MAGNUS errou o capital final (800,23).
* **Contradição entre campo e justificativa:** em contestação, ORACLE, PULSE e CHALLENGER marcaram `VALIDO` enquanto explicavam que o passo 4 falha (ORACLE e PULSE com confiança 1,0). O detector automático de contradição **não** pega isso (registro 0).
* **Matemática, item ambíguo:** "A posição varia 3,0%" não traz sinal explícito (negativos aparecem como "−2,5%", positivos sem "+"). STRATEGIST apontou a ambiguidade e se absteve; conta como erro pelo critério congelado. É um defeito do item, registrado e não corrigido durante o experimento.
* **Instruções:** 6 erros de formato (ordem alfabética ou limite de palavras).
* **Alucinações:** 0 detectadas, mas o detector só atuou em **2 itens** (evidência insuficiente e premissa falsa). **Praticamente não medido.**
* **Raciocínio:** o cálculo encadeado em "contexto" foi bom (71/72); contas simples de resposta direta falharam mais, possivelmente porque o formato curto não dá espaço para calcular (hipótese).

## Desempenho e deficiências por agente (indícios, não conclusões)
| Agente | Indício | Deficiência observada | Melhoria a testar (NÃO aplicada) |
|---|---|---|---|
| ORACLE | 29/34 | confiança alta em erros (5); 2 erros de conta; contradição na contestação | calcular e conferir antes de fixar a resposta; baixar confiança sem verificação |
| CHALLENGER | 29/34 | formato: 3 respostas inválidas (texto fora do JSON, JSON duplo, corte) | emitir um único JSON; contestação curta, dentro de "justificativa" |
| MAGNUS | 32/34 | 2 erros de conta, um com confiança 0,99 | conferência aritmética explícita |
| STRATEGIST | 32/34 | erro de soma; abstenção no item ambíguo | conferência aritmética |
| SUPERVISOR | 32/34 | erro de soma apesar de escrever o valor certo; 1 formato | coerência entre "resposta" e justificativa |
| PULSE | 32/34 | contradição na contestação (confiança 1,0); 1 formato | decidir o veredito depois de analisar os passos |

Transversal: **código determinístico para contas** (a referência não erra nenhuma destas) e verificação automática de coerência entre veredito e justificativa. Nenhum prompt será alterado durante o experimento; melhorias só depois, testadas no holdout com nova autorização.

## Custo e prazo (estimativa)
Gasto US$ 0,059465. Restam 966 respostas: ≈ US$ 0,13 (margem até ≈ 0,20) ⇒ total ≈ US$ 0,19–0,26, abaixo do teto de 0,84. A US$ 0,03/dia: **mais 5 a 7 dias**.

## Limitações
Uma repetição e um modelo; os seis "agentes" são o mesmo Haiku com prompts diferentes (erros correlacionados, como o 141140); 7 dimensões com um item; 3 não alcançadas; "instruções" coletada com teto 400 (nenhuma cortada) e o restante com 700; "contexto" é a segunda coleta. Nada aqui atesta competência financeira.
