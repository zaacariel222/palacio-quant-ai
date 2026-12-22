# M10 — Inteligência coletiva real dos 6 agentes (matriz de acertos e erros)

LABORATÓRIO sobre respostas gravadas da avaliação 24-T. Nenhuma IA chamada; nenhum custo novo. Nada aqui mede competência financeira.
Código: `research/homologacao/inteligencia_coletiva/{ic_matriz,ic_estat,ic_coletiva}.py`; dados: `docs/homologacao/dados/m10_matriz_acertos.json` (matriz) e `m10_inteligencia_coletiva.json` (resultados); testes: `tests/test_m10_matematica.py`.

## 0. A matriz está completa (correção do relatório 24-T)
O relatório `RELATORIO_COGNITIVO_FINAL.md` (no repositório) usa só **780 respostas** porque 390 chamadas falharam por rede. O livro **completo** está fora do repositório (`PalacioAvaliacao24T/livro_pago_t.jsonl`, 1.630 linhas, cadeia de hash íntegra: 0 quebras) e as chamadas foram **refeitas** em 19/12 (`progresso.log`: feitas = 1.170, total registrado US$ 0,3537). Reaplicando o corretor congelado (`corrigir_t`, itens `gerar_t("24t-A", 15)`), obtém-se **180 itens × 6 agentes sem lacunas = 1.080 respostas primárias (1.170 chamadas com as paráfrases)**. A matriz (só 0/1, sem texto) foi gravada no repositório. O relatório 24-T (118 itens comuns) está **desatualizado**; a conclusão "NÃO COMPLETA" não vale mais para a matriz, e as tabelas dele devem ser refeitas com estes 180 itens (feito aqui para a parte coletiva). Limites que continuam: 1 modelo (Haiku), 1 repetição, itens sintéticos por molde, 6 papéis sobre o mesmo modelo, 6 das 12 dimensões saturadas (todos 100%).

## 1. Desempenho individual (180 itens)
| Agente | Acertos | Acurácia | IC95 Wilson | IC95 exato |
|---|---|---|---|---|
| PULSE | 169 | 93,9% | 89,4–96,6 | 89,3–96,9 |
| STRATEGIST | 167 | 92,8% | 88,0–95,7 | 88,0–96,1 |
| SUPERVISOR | 166 | 92,2% | 87,4–95,3 | 87,3–95,7 |
| ORACLE | 164 | 91,1% | 86,0–94,5 | 86,0–94,8 |
| CHALLENGER | 159 | 88,3% | 82,8–92,2 | 82,7–92,6 |
| MAGNUS | 157 | 87,2% | 81,6–91,3 | 81,4–91,7 |

Média 90,9%. Cochran Q = 11,28 (5 gl), **p = 0,046** (sem correção para outras comparações): sinal fraco de diferença entre agentes; nenhum par é conclusivo individualmente (ex.: MAGNUS × SUPERVISOR 11 × 2 discordâncias, p exato 0,022; MAGNUS × PULSE 17 × 5, p = 0,017; ambos sem correção para 15 pares e pós-hoc). A diferença vem da **matemática** (MAGNUS 2/15 = 13%) e da calibração (STRATEGIST 53%).

## 2. Correlação e concordância
Erro = 1 − acerto. Correlação de erros phi (par a par) variou de 0,10 (SUPERVISOR–PULSE) a 0,63 (MAGNUS–SUPERVISOR); tetracórica de Digby (aproximação, pressupõe normal latente) dá valores maiores (0,42 a 0,92) por tratar a dependência latente; para dados binários com erros raros, **phi é limitado pelas marginais** e subestima a dependência.
| Par | phi erros | tetracórica | concord. correta | concord. incorreta |
|---|---|---|---|---|
| MAGNUS–SUPERVISOR | 0,63 | 0,92 | 0,861 | 0,067 |
| MAGNUS–CHALLENGER | 0,59 | 0,86 | 0,833 | 0,078 |
| ORACLE–MAGNUS | 0,47 | 0,80 | 0,839 | 0,056 |
| CHALLENGER–SUPERVISOR | 0,41 | 0,77 | 0,850 | 0,044 |
| STRATEGIST–PULSE | 0,38 | 0,78 | 0,894 | 0,028 |
| SUPERVISOR–PULSE | 0,10 | 0,42 | 0,872 | 0,011 |
| ORACLE–STRATEGIST | 0,14 | 0,46 | 0,856 | 0,017 |
(Os 15 pares completos, com McNemar de cada um, estão no JSON, `pares`.) "Concordância incorreta" = fração dos 180 itens em que os dois erram. Distribuição de agentes errando por item: 0 erros em 136 itens; 1 em 17; 2 em 10; 3 em 11; 4 em 4; 5 em 0; **6 em 2** (os seis erraram contestacao-10 e contestacao-11; no relatório de 118 itens era 0).

## 3. Métricas de "quantas opiniões": o que cada uma mede (e por que não são a mesma coisa)
Matriz de correlação dos erros R (6×6), ρ̄ = média dos 15 phi fora da diagonal. Autovalores de R (descendo): 2,72 · 1,05 · 0,85 · 0,65 · 0,47 · 0,27 (soma = 6).

| Métrica | Fórmula | Valor (180 itens) | IC95 (bootstrap por item, 2.000) | Pergunta que responde |
|---|---|---|---|---|
| ρ̄ | média dos phi | **0,331** | 0,21–0,46 | quão correlacionados são os erros |
| **N_eff da média** | N / (1 + (N−1)ρ̄) | **2,26** (= N²/1ᵀR1: 2,26) | **1,83–2,93** | quantas opiniões INDEPENDENTES dariam a mesma variância à média/voto |
| **Participation ratio** | (Σλ)² / Σλ² | **3,63** | 2,80–4,31 | em quantas DIREÇÕES (componentes) a variância se espalha: diversidade espectral |
| Rank efetivo de Shannon | exp(−Σ pᵢ ln pᵢ), pᵢ = λᵢ/Σλ | 4,57 | — | idem, mais sensível a autovalores pequenos |
| Kaiser (λ > 1) | contagem | 2 | — | nº de componentes "importantes" |
| Fração do 1º autovalor | λ₁/Σλ | 45% | — | quanto do comportamento é um fator comum |

**Por que as duas principais divergem:** com correlação uniforme ρ os autovalores são 1+(N−1)ρ (uma vez) e 1−ρ (N−1 vezes). Para ρ = 0,55 e N = 6: N_eff = 6/(1+5·0,55) = **1,60** e PR = 6/(1+5ρ²) = **2,388** (conferido analiticamente e numericamente em `tests/test_m10_matematica.py`). O PR conta **quantas direções de variação existem** (os 5 autovalores iguais a 0,45 contam como 5 dimensões "reais" quase independentes), mas a MÉDIA continua dominada pelo fator comum: o erro compartilhado não some ao promediar. **Diversidade espectral não é número de agentes independentes**: PR ≥ N_eff sempre que há fator comum positivo. Para decidir quantos votos úteis, vale o N_eff; o PR descreve estrutura. Nenhum dos dois é "quantidade literal" de agentes: são 6 chamadas do mesmo modelo com papéis diferentes.
**Conferência dos 2,75:** o `2,75` do relatório 24-T aplica a mesma fórmula N_eff com ρ̄ ≈ 0,24 em 118 itens (6/(1+5·0,24) = 2,73; o valor 2,75 corresponde a ρ̄ ≈ 0,236, arredondado no texto). A fórmula está correta; **o valor muda com o conjunto de itens**: 2,75 (118 itens), 2,15 (M9, 165 itens, ρ̄ = 0,36), **2,26 (180 itens)**; todos dentro do IC 1,8–2,9 de agora. Conclusão: **≈ 2,3 opiniões independentes (1,8 a 2,9), não 6**, e o IC não distingue 2,15 de 2,75. Sensibilidade: restrito às 105 itens das 7 dimensões em que alguém erra, ρ̄ = 0,28, N_eff = 2,49, PR = 3,97 (escolha da restrição posterior aos dados). Restrito aos 44 itens com algum erro, ρ̄ = 0,05 e N_eff = 4,9: **resultado artificial** (condiciona no desfecho; não usar).

## 4. Contribuição individual e redundância
Conselho = maioria simples, empate = 0,5. Acurácia do conselho de 6: 93,6%.
| Agente | LOO (conselho6 − conselho sem ele) | Shapley (acurácia do conselho) | acerta e a maioria dos outros 5 erra / erra e a maioria acerta | φ médio de erros com os outros | custo por decisão correta (US$) |
|---|---|---|---|---|---|
| PULSE | **+1,9 pp** | **0,174** | 11 / 7 | 0,28 | 0,000157 |
| STRATEGIST | +1,4 pp | 0,170 | 10 / 9 | 0,27 | 0,000187 |
| ORACLE | +0,3 pp | 0,159 | 8 / 12 | 0,29 | 0,000167 |
| CHALLENGER | −0,3 pp | 0,145 | 5 / 15 | 0,35 | 0,000189 |
| SUPERVISOR | −0,8 pp | 0,159 | 6 / 10 | 0,33 | 0,000185 |
| MAGNUS | **−2,5 pp** | 0,129 | 1 / 17 | **0,47** | 0,000185 |
Shapley com v(vazio) = 0; soma = 0,936 (eficiência conferida em teste). Diferenças de LOO são de 1 a 5 itens em 180: **ordem indicativa, não ranking** (sem IC que separe os agentes).
* **Mais acrescenta informação:** PULSE (maior Shapley, maior LOO, mais "resgates" 11) seguido de STRATEGIST; é também o de maior acurácia individual, então o ganho de informação é confundido com qualidade. Nenhum agente é o único a acertar algum item (acertos únicos = 0 para todos).
* **Mais repete os demais:** MAGNUS (φ médio 0,47; pares 0,63 com SUPERVISOR e 0,59 com CHALLENGER; remover MAGNUS **melhora** o conselho em 2,5 pp e sobe o N_eff do grupo de 2,26 para 2,44). Ele erra em 17 itens nos quais a maioria dos outros acerta e acerta sozinho contra a maioria em apenas 1.
* **Custo por decisão correta:** individual ≈ US$ 0,00016–0,00019; conselho de 6 (6 chamadas) ≈ **US$ 0,00104 por decisão correta**, 5,5 a 6,6 vezes mais, para +2,7 pp de acurácia sobre a média individual e **−0,3 pp** sobre o melhor individual escolhido depois (PULSE, 93,9%, diferença não demonstrada).

## 5. Dependência da calculadora determinística
Referência determinística (solucionador por regex dos moldes; US$ 0): 94,4% geral, **100% em 11 das 12 dimensões**, 33% em contestação. Em matemática + calibração (30 itens): IA média 70,6%, maioria dos 6 = 78,3%, calculadora = 100%.
| Configuração (180 itens) | Acurácia |
|---|---|
| IA individual média | 90,9% |
| Maioria dos 6 (sem calculadora) | 93,6% |
| Referência determinística sozinha | 94,4% |
| Maioria dos 6 + referência como 7º voto | 96,1% |
| Calculadora nas dimensões de cálculo (matemática, calibração) e maioria nas demais (pré-declarado) | **97,2%** |
Aviso: a calculadora é o solucionador do gerador de itens, não um concorrente independente; mede "o que Python resolve", não dificuldade real. **Onde há solucionador, ele domina; onde não há (contestação: 33%), a deliberação é o único recurso e o conselho acerta 70% (média individual 72%).** A parte do ganho do conselho atribuível à calculadora é a maior parte; ver `M10_INVESTIGACAO_98_18.md`.

## 6. Quando a maioria piora a decisão
* Em 4 itens a maioria dos 6 errou embora ao menos um agente acertasse (6 itens com maioria errada no total; 2 deles o melhor individual PULSE acertava e a maioria errou; em 5 itens o melhor individual errou e a maioria acertou: efeito líquido +3 itens a favor da maioria, não demonstrado).
* Por dimensão, a maioria fica **abaixo do melhor individual da dimensão** em matemática (70% vs 93%), calibração (87% vs 100%), contestação (70% vs 87%) e premissa falsa (97% vs 100%) e **abaixo da média** dos agentes só em contestação (70% vs 72%): quando o erro é **compartilhado** (mesmo erro numérico em vários agentes, veredito VALIDO contrário à própria justificativa) a maioria amplifica em vez de corrigir. Quando o item é difícil (probabilidade de acerto individual < 50%) votar piora; quando a probabilidade é > 50% votar ajuda: o conselho só vence se os erros forem pouco correlacionados (N_eff ≈ 2,3).
* Itens em que **os seis erraram: 2** (contestacao-10 e -11): unanimidade errada, que nenhuma regra de votação recupera.

## 7. As 63 combinações (EXPLORATÓRIO, sem promover)
Foram avaliadas todas as 63 combinações não vazias por maioria simples (empate 0,5). Por tamanho (média / mín–máx das combinações): 1: 90,9% (87,2–93,9) · 2: 90,9% (87,8–93,3) · 3: 92,9% (88,9–96,1) · 4: 92,9% (90,6–95,6) · 5: 93,6% (91,7–96,1) · 6: 93,6%. Maior acurácia bruta: 96,1% (PULSE+STRATEGIST+SUPERVISOR; e 5 agentes sem MAGNUS).
**Seleção sem vazamento:** repetindo 1.000 vezes uma divisão de itens estratificada por dimensão (metade A, metade B), a melhor combinação **em A** teve 96,9% em A e **94,0% em B** (otimismo médio **+3,0 pp** = maldição do vencedor). Em B: média dos 6 individuais 90,9%; conselho dos 6: 93,7%; combinação escolhida em A: 94,0%; diferença contra o conselho dos 6 = **+0,3 pp (IC95 −3,3 a +2,7): sem ganho demonstrado**; contra a média individual +3,0 pp (IC −0,4 a +5,1). A combinação escolhida varia muito entre divisões (a mais frequente, ORACLE+STRATEGIST+SUPERVISOR, em só 23%; PULSE+STRATEGIST+SUPERVISOR em 21%): não existe "melhor combinação" estável.
**Múltiplas comparações:** cada combinação contra a média individual (bootstrap de itens, 10.000): 26 de 63 com p < 0,05 sem correção; **11 com Holm**; 24 com BH. A comparação é frouxa por construção (qualquer maioria ≥ 3 tende a superar a média dos individuais, que inclui os fracos): significa "conselhos superam a média do grupo", não "esta combinação é a melhor". **Nenhuma combinação é promovida**; os mesmos dados não podem confirmar a que foi escolhida com eles. Confirmar exigiria itens inéditos (a semente de holdout continua reservada).

## 8. Respostas diretas
* **Opiniões efetivamente diferentes:** ≈ 2,3 independentes (IC 1,8–2,9) em N_eff; diversidade espectral PR ≈ 3,6 (2,8–4,3). Os 2,75 do relatório são reproduzíveis com ρ̄ = 0,24, mas são uma estimativa pontual instável (varia de 2,15 a 2,75 entre conjuntos de itens).
* **Precisamos dos 6?** Não demonstrado que sim, nem que não. Cinco agentes sem MAGNUS = 96,1% (in-sample) contra 93,6% de seis; três agentes (PULSE, STRATEGIST, SUPERVISOR) 96,1% in-sample mas 94,0% fora da divisão: iguais ao conselho de 6 dentro da incerteza, por menos da metade do custo. A recomendação segura é não ampliar o número de agentes; o único ganho robusto vem de ferramenta (calculadora) nas dimensões em que ela existe.
