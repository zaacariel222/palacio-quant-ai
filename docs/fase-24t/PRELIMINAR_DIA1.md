# Relatório preliminar — dia 1 da avaliação paga (18/12/2026)

**Nada aqui é conclusivo.** 160 de 1.170 chamadas; só 2 das 12 dimensões; uma repetição; um modelo (Claude Haiku). Critérios congelados conferidos (hash igual). Livro verificado: 160 linhas, US$ 0,029868, cadeia íntegra. Nenhuma chamada nova, holdout não usado, produção intocada.

## ⚠ Defeito do instrumento encontrado: a dimensão "contexto" está inválida
**70 de 70** respostas de "contexto" foram **cortadas no teto de 400 tokens de saída** definido por mim no runner (`pago_t.MAX_TOKENS`). O modelo calcula as 5 operações em texto antes do JSON e o JSON sai truncado; o corretor conta como inválido/errado. Os **0%** abaixo em "contexto" **não medem os agentes**.
Diagnóstico NÃO oficial (não altera nota): 41 das 70 respostas cortadas já tinham escrito o campo `resposta`, e as 41 estavam corretas; as outras 29 foram cortadas antes.
A produção usa teto de 700 tokens e saída estruturada; o meu runner não reproduziu isso.

## Resultados oficiais (critérios congelados), por agente
| Agente | Respostas | Acertos | Erros | instruções (n=15) | contexto (inválida) | Custo US$ | Tempo médio |
|---|---|---|---|---|---|---|---|
| ORACLE | 27 | 13 | 14 | 13/15 | 0/12 | 0,004764 | 1,8 s |
| MAGNUS | 27 | 15 | 12 | 15/15 | 0/12 | 0,005234 | 1,9 s |
| STRATEGIST | 27 | 15 | 12 | 15/15 | 0/12 | 0,005198 | 1,9 s |
| CHALLENGER | 27 | 13 | 14 | 13/15 | 0/12 | 0,005204 | 2,0 s |
| SUPERVISOR | 26 | 14 | 12 | 14/15 | 0/11 | 0,005003 | 1,8 s |
| PULSE | 26 | 14 | 12 | 14/15 | 0/11 | 0,004465 | 1,9 s |
Total: 160 respostas, US$ 0,029868.

## A única dimensão válida: instruções
* 84 de 90 corretas (93%). Os 6 erros foram lidos um a um: listas fora de ordem alfabética (5) ou item acima do limite de palavras (1). Nenhum parece erro do corretor.
* Com n = 15 por agente, o IC95% vai de ≈ 62% a 100%: **as diferenças entre agentes não significam nada**.
* Referência determinística: 15/15 nesta dimensão (100%); nos 26 itens comuns aos seis agentes, 26/26 contra 13–15/26 dos agentes, número contaminado pelo defeito. A referência de 94,4% vale para a bateria inteira e **não é comparável** a esta amostra.
* Calibração (15 respostas com confiança por agente): amostra pequena demais para concluir.

## O que NÃO foi medido
* **Alucinações:** o detector só atua nas dimensões de abstenção e premissa falsa, **ainda não alcançadas**. "0 detectadas" = não medido.
* **Contestação:** dimensão não alcançada. **Não medida.**
* **Raciocínio matemático, contradição, incerteza, memória, coerência, fato × especulação:** não alcançados. O único indício de cálculo vem do diagnóstico não oficial acima.
* **Qualidade no pipeline real:** não medida (itens sintéticos).

## Outra limitação minha
A ordem das chamadas é por dimensão (15 itens de uma, depois a seguinte). Ela equilibra os **agentes**, não as **dimensões**; por isso o dia 1 só cobre duas.

## Custo e prazo atualizados (ESTIMATIVA)
Média medida: US$ 0,000187/chamada. Faltam 1.010 chamadas: ≈ US$ 0,19 (até ≈ US$ 0,25 se muitas respostas forem longas) ⇒ total ≈ US$ 0,22–0,28 (teto 0,84). A US$ 0,03/dia: **mais 7 a 9 dias**. Refazer as 70 de contexto com teto maior acrescentaria ≈ US$ 0,02–0,025 (≈ 1 dia).

## Recomendação (precisa da sua decisão; NÃO aplicada)
**Não executar o dia 2 como está**: as próximas dimensões com cálculo tendem a ser cortadas do mesmo jeito.
1. Subir o teto de saída de 400 para **700** (o mesmo da produção). Muda o instrumento de coleta, **não** os critérios de acerto, itens ou corretores.
2. Refazer as 70 chamadas de "contexto", **preservando** as originais no livro e relatando as duas.
3. Intercalar as dimensões na ordem das chamadas, para qualquer parada dar uma amostra representativa.

## Correção aplicada (18/12, autorizada; sem chamadas pagas)
* Teto de saída 400 → **700** (o da produção). Itens, corretores e critérios congelados **não mudaram** (hash conferido).
* As 70 respostas cortadas são **refeitas primeiro**; as originais ficam no livro (só acréscimo) e a análise as reporta à parte (`coleta_original_cortada`, com o custo delas). Uma resposta cortada também no teto novo **não** é refeita.
* A coleta passa a **intercalar as 12 dimensões**.
* Atenção metodológica: "contexto" terá sido coletada duas vezes, com tetos diferentes; vale a segunda, e as demais 90 respostas do dia 1 (instruções, nenhuma cortada) foram coletadas com teto 400 e permanecem.
* Verificado em ensaio sobre uma **cópia** do livro real; o livro real não foi alterado.
