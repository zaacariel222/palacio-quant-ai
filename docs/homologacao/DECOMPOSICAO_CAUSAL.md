# Onde está o problema financeiro? Decomposição causal (somente simulação; EXPLORATÓRIA)

> Estado: **pré-declaração**, commitada ANTES de qualquer execução. Resultados são acrescentados depois, sem alterar esta seção. Nada é otimizado; as famílias refutadas não devem ser insistidas.

## Universos
- **U1:** as 429 operações históricas (`research/fase24/auditoria_24k/OPERACOES_24K.json`), com candles locais (corte < 2026-12-16).
- **U2:** as operações dos competidores do campeonato (mesmo motor, sinais em cache local, reproduzidos e conferidos contra `docs/homologacao/dados/campeonato.json`).

## Componentes e métodos
1. **Entradas.** Retorno bruto médio a N = 1, 4, 12, 24, 72 h a partir da abertura da vela de entrada, comparado à distribuição nula de entradas aleatórias do mesmo ativo, mesmo número por ativo e mesma janela (treino e teste separados), 5.000 sorteios, semente 20261222. Veredito: "sem qualidade de seleção demonstrável" se o IC95% (bootstrap em blocos de 7 dias) da diferença contra o nulo incluir 0 (alfa Bonferroni 0,05/5 = 0,01 por horizonte); "entradas piores que o acaso" se o IC inteiro < 0; "melhores" só se IC inteiro > 0 em todos os horizontes.
2. **Saídas.** Mesmas entradas reais, saídas alternativas pré-declaradas e decididas só com informação até o fechamento (executam na abertura seguinte): S1 tempo fixo 24 h; S2 tempo fixo 72 h; S3 trailing stop de 3% sobre a máxima de fechamento, sem alvo, máximo 168 h; S4 sem saída por sinal (stop 3%, alvo 6%, máximo 168 h); S0 saída real. **Teto oráculo (rotulado TETO TEÓRICO, inalcançável):** melhor preço de abertura de saída em até 168 h. Líquido por operação com nocional fixo de US$ 500 e 0,30% de ida e volta; IC95% por bootstrap em blocos de 7 dias; diferença pareada contra S0. Limitação declarada: sobreposições e limites de carteira ignorados.
3. **Custos.** Ponto de equilíbrio por operação = 0,30% de movimento (ida e volta, premissa do simulador). Frequência de operações com movimento bruto >= 0,30%; razão custo/|bruto|; resultado se o custo fosse zero e o dobro. Decomposição aditiva: líquido = bruto − custos.
4. **Ausência de vantagem estatística.** (a) IC95% por bootstrap em blocos do bruto e do líquido por operação (U1 e cada competidor de U2); (b) teste de permutação das datas de entrada (mesmo ativo e duração) para a soma bruta de U1; (c) teste de sinal-permutação por blocos para a média por operação.
- **Veredito por componente** com intervalos: o componente é "causa demonstrável" se a evidência o separa do acaso; senão "não demonstrado". Famílias "refutadas" (critério pré-declarado): IC95% da diferença contra o caixa no teste inteiro < 0 (de `campeonato.json`) **e** retorno de treino < 0. As demais: "não confirmadas" (sem evidência a favor); nenhuma é declarada vencedora.

---

# Resultados (acrescentados depois da pré-declaração; método inalterado)
Reprodução: `PALACIO_DADOS_REAIS=<pasta> PALACIO_CACHE=<cache de sinais> PYTHONPATH=src python research/homologacao/causal/decompor.py` → `docs/homologacao/dados/decomposicao_causal.json` (~90 s). Código: `research/homologacao/causal/{exits,estat,decompor}.py`; testes: `tests/test_decomposicao_causal.py` (saídas sem olhar o futuro, nulo calibrado, bootstrap determinístico). A reprodução dos competidores bate com `campeonato.json` (contagens de operações do teste: todas conferem). Rótulo: **EXPLORATÓRIO**. Treino = entradas até 2025-12-31; teste = 2026-01-01 a 2026-12-15. Nocional fixo de US$ 500 por operação nas comparações, custo 0,30% de ida e volta.

## O resultado das 429 operações (registrado)
Bruto **−US$ 135,58**; taxas **US$ 405,29**; deslizamento **US$ 202,64** (custos US$ 607,93); líquido **−US$ 743,51**. Ou seja, **82% do prejuízo líquido são custos** e 18% são resultado bruto negativo (sem custos as operações já não ganham).

## (i) Entradas: sem qualidade de seleção demonstrável
Retorno bruto a 1, 4, 12, 24 e 72 h depois da entrada contra entradas aleatórias do mesmo ativo e janela (diferença em pontos percentuais; IC95% por blocos de 7 dias).
- **U1 (429 ops):** treino −0,02/−0,02/−0,03/−0,10/−0,06 p.p.; teste +0,01/0,00/+0,08/+0,29/+0,02 p.p.; **todos os ICs incluem 0** (por exemplo, 24 h no teste: +0,29 [−0,14; +0,74]).
- **Competidores:** nenhum tem IC de entrada inteiramente acima de 0 em todos os horizontes. Exceções isoladas e contraditórias: conselho Mega Brain "pior" a 4 h no treino (−0,14 [−0,25; −0,02]) e "melhor" a 12 h no teste (+0,24 [+0,001; +0,50]); são 2 sinalizações em 130 testes de entrada, o que se espera do acaso.
- **Calibração:** as 20 sementes de entrada aleatória, agregadas (≈ 8.500 operações), ficam em 0,00 ± 0,06 p.p. em todos os horizontes, como deve ser.
- **Veredito: as entradas são indistinguíveis de entradas aleatórias.** O problema NÃO é "entrar na hora errada" de forma mensurável, e sim não haver informação de entrada. Limite: o IC a 24 h tem largura de ±0,5 p.p.; uma qualidade real abaixo de ~0,5 p.p. não seria detectável (ver poder abaixo).

## (ii) Saídas: nenhuma alternativa realizável supera a real de forma consistente
Líquido médio por operação (US$ de 500) em U1: treino S0 real −2,07; S1 24 h −1,48; S2 72 h −0,34; S3 trailing 3% +0,25; S4 sem saída por sinal −0,15; teste S0 −1,62; S1 −0,90; S2 −3,81; S3 −1,74; S4 −2,75. As diferenças pareadas contra a saída real **incluem 0 em todos os casos de U1** (por exemplo, treino S3: +2,32 [IC inclui 0]; teste S2: −2,19 [IC inclui 0]); o sinal **muda de treino para teste** (S2 e S3 melhores no treino, piores no teste). Entre competidores houve 3 "melhoras demonstráveis" em 104 comparações (todas NEURAL no treino, com S1, S2 e S3), **nenhuma replicada no teste**: ruído. Só 1 das 104 é significativamente **pior** (ENH_TREND com S4 no teste). Em média, segurar 72 h (S2) piora no teste em quase todos os competidores, mas sem IC que exclua 0.
**TETO TEÓRICO (oráculo; inalcançável, usa o futuro):** a melhor abertura em 168 h renderia ≈ +US$ 21 a +US$ 28 por operação (4 a 6%): mostra apenas que há movimento a capturar *ex post*; não é evidência de que exista regra de saída capaz disso. **Veredito: não há saída alternativa pré-declarada que conserte o resultado; a saída não é a causa primária demonstrável.**

## (iii) Custos: causa dominante e determinística
- Ponto de equilíbrio: **0,30% de movimento a favor** em cada operação (ida e volta, simulador).
- Fração das operações cujo movimento bruto superou 0,30%: **29% (treino) e 32% (teste) em U1**; 27% a 31% no conselho, TREND, Donchian e SMA; 38% a 39% nos controles aleatórios (que operam mais de lado e acabam com a banda de custo "dentro" em 20% das vezes).
- Bruto médio por operação em U1: −0,11% (treino) e −0,02% (teste), **muito abaixo do 0,30% necessário**; o líquido médio por operação é −0,41% e −0,32%.
- Contrafactual: **com custo zero**, U1 teria bruto −US$ 146 (preços de abertura nas velas; o registrado é −135,58): ainda negativo; o conselho (947 operações) teria +US$ 105 bruto contra −US$ 1.315 líquido; os controles aleatórios agregados (≈ 8.500 operações) teriam −US$ 2.270 bruto contra −US$ 15.050 líquido. Com o custo dobrado, o prejuízo mais que dobra.
- **Veredito:** o custo explica o *tamanho* do prejuízo líquido de todos os competidores (≈ −0,3% por operação, idêntico ao do acaso); sem vantagem bruta de ≥ 0,30% por operação nenhuma estratégia desse tipo é lucrativa. Em estratégias que operam centenas de vezes por ano a premissa de 0,15% por lado exige uma vantagem bruta que não foi observada.

## (iv) Ausência de vantagem estatística
- Bruto médio por operação (IC95% por blocos): U1 treino −0,11% [−0,49; +0,26], teste −0,02% [−0,44; +0,43]; conselho +0,04% [−0,16; +0,25] e +0,00% [−0,18; +0,17]; TREND −0,09% [−0,51; +0,32] e +0,07% [−0,23; +0,37]; Donchian +0,10% [−0,35; +0,55] e +0,05% [−0,33; +0,46]; VISION −0,03% [−0,16; +0,11]; NEURAL no teste −0,52% [−1,05; +0,05].
- Permutação das datas de entrada (mesmo ativo e duração; soma bruta): U1 p = 0,83 (treino) e 0,22 (teste); TREND teste p = 0,064 (único próximo de 0,05, sem correção para múltiplos testes e com bruto +0,07%); nenhum atinge significância corrigida. Sinal-permutação por blocos: p entre 0,29 e 0,98.
- Líquido médio por operação: **significativamente negativo** (IC inteiro < 0) em U1 treino, conselho, VISION, NEURAL (teste), as três variantes aprimoradas (quase todas) e nos controles aleatórios; **indistinguível de zero** em TREND, núcleo, LEVELS, SMA e Donchian (ICs de ±0,4 a ±0,5 p.p., largos demais para excluir uma vantagem de até ~0,4 p.p.).
- **Poder:** com 200 a 450 operações o IC do bruto tem meia-largura ≈ 0,4 p.p., maior que o custo de 0,30%. Portanto o teste **exclui vantagens grandes** mas **não** exclui vantagens brutas de 0,1 a 0,4 p.p. por operação; vantagens líquidas lucrativas teriam de ser > 0,30 p.p., na borda do detectável. Essa é a conclusão honesta sobre "ausência": **não há evidência de vantagem, e as amostras só descartam vantagens grandes**.

## Veredito por componente
| Componente | Veredito | Evidência |
|---|---|---|
| Qualidade das entradas | **Sem qualidade de seleção demonstrável** (≈ acaso) | 5 horizontes, 2 períodos, ICs incluem 0; calibração com aleatórios ok |
| Saídas | **Não é causa primária demonstrável**; nenhuma saída realizável melhora de forma replicada; oráculo é só teto teórico | diferenças pareadas incluem 0; sinal inverte entre treino e teste |
| Custos | **Causa dominante do prejuízo líquido** (82% das 429 operações; ≈ −0,30% por operação em todos) | breakeven 0,30% atingido em 29% a 32% das operações |
| Vantagem estatística | **Ausente na amostra**; poder só exclui efeitos > ≈ 0,4 p.p. por operação | ICs do bruto incluem 0 e valores negativos |
**Resposta:** o principal problema é **a ausência de informação nas entradas combinada com custos de 0,30% por operação**. As saídas não são o gargalo demonstrável.

## Famílias refutadas (critério pré-declarado: IC95% da diferença contra o caixa no teste inteiro < 0 e treino < 0)
**REFUTADAS (não insistir):** `orig_VISION` (engolfo), `orig_NEURAL` (regressão logística diária), `conselho_mega_brain` e as variantes `ENH_TREND`, `ENH_NUCLEO`, `ENH_CONSELHO` (filtros "não operar" aplicados a essas regras: reduzem a perda, não geram lucro). Refutar significa "prejuízo líquido estatisticamente distinguível de zero nesta janela", não prova geral.
**Não confirmadas (sem evidência a favor; nenhuma é vencedora; não insistir sem hipótese nova e dados adicionais):** `orig_TREND`, `nucleo_deterministico`, `orig_LEVELS`, `sma_20_50`, `donchian_20_10`, `orig_EINSTEIN` (amostra insuficiente; ver `INVESTIGACAO_EINSTEIN.md`).
**Direção sem teste novo:** reduzir giro/custo (menos operações, horizontes mais longos) é o único lever mecanicamente justificável, mas só deve ser tratado depois de uma hipótese de vantagem bruta ≥ 0,30% por operação, fora da amostra e em outros regimes.

## Limitações
Janela já examinada (EXPLORATÓRIO); nocional fixo de US$ 500 e saídas alternativas por operação ignoram sobreposição e limites de carteira; U1 usa preços de abertura das velas (soma bruta −US$ 146 contra −US$ 135,58 registrados); stop/alvo no fechamento com execução na abertura seguinte; bootstrap em blocos de 7 dias supõe independência entre blocos; 104 comparações de saídas e 130 de entradas sem correção formal (os alertas isolados devem ser tidos como ruído); custos fixos de 0,15% por lado (sem medir livro de ofertas: tarefa HF-3 separada). **NÃO VERIFICADO:** regimes anteriores a 2025 e ativos fora de BTC/ETH.
