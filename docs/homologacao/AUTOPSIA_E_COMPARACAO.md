# Autópsia financeira, comparação de arquiteturas A–G e busca limitada

Somente simulação (Binance Spot Testnet; nenhum dinheiro real; nenhuma rede; nenhuma chamada paga). **EXPLORATÓRIO**: todo o histórico (2025-03 a 2026-12-15) já foi consultado muitas vezes; nenhum resultado aqui é validação fora da amostra, e nenhum dado de 2026-12-16 em diante foi lido (o carregador aborta se encontrar). Associação não é causalidade.
Pré-registro (commitado antes de qualquer resultado, sha256 em `dados/op_pre_registro.sha256`): `PRE_REGISTRO_AUTOPSIA.md`, commit `3064f8a`. Código: `research/homologacao/operacao/op_*.py`. Testes: `tests/test_op_operacao_financeira.py`. Resultados brutos: `dados/op_autopsia.json`, `dados/op_comparacao.json`, `dados/op_tabelas_comparacao.md`.
Reprodução (≈ 1 min + ≈ 3,5 min): `python -I research/homologacao/operacao/op_autopsia.py PASTA_ZIPS docs/homologacao/dados/op_autopsia.json` e `op_arquiteturas.py PASTA_ZIPS docs/homologacao/dados/op_comparacao.json` (zips públicos da Binance Vision, fora do git).

## 0. Resposta curta

* **Não há vantagem financeira demonstrada.** O bruto das 429 operações (−US$ 135,58) se decompõe em: deriva do mercado/acaso −89,18 (IC95% −96,5; −82,1; BTC e ETH caíram no período), seleção de entrada +209,52 (IC95% −333,5; +805,3), saída contra "segurar 24 h" −255,92 (IC95% −652,0; +132,1). Os dois componentes que dependem do sistema têm IC que contém zero.
* O sistema original (A) perde o mesmo que um sorteio aleatório com o mesmo giro e a mesma exposição: −7,63% contra média de −7,10% de 1.000 sorteios (faixa 2,5–97,5%: −11,8; −2,3); A fica melhor que apenas 41% dos sorteios (pior que 59%). Ou seja, **o sistema não é distinguível do acaso com o mesmo giro; a perda é custo × frequência sobre um sinal sem vantagem bruta.**
* Nenhuma característica disponível **antes** da entrada discrimina vencedoras de perdedoras (11 características, nenhuma com Holm < 1,0; AUC 0,47–0,53). **Durante** a posição, o retorno corrente/MAE/MFE discriminam o resultado final (AUC até 0,79), mas isso é em grande parte mecânico (stop/alvo) e **não** prevê o que ainda vai acontecer (continuação: nenhuma discriminação após Holm). Regras de saída antecipada baseadas nelas não melhoram o líquido (0 de 22 após Holm).
* **Capital pequeno:** com 5% do patrimônio por operação e câmbio 5,5, **R$ 500 não consegue operar** nem A nem C (5% = US$ 4,55 < nocional mínimo de US$ 5); R$ 1.000 só opera com mínimo de US$ 5 (com mínimo de US$ 10 a ordem é recusada). Só R$ 5.000+ opera normalmente. O arredondamento em si importa pouco (< 0,3 p.p. de retorno); o que decide é o nocional mínimo.
* Única referência com sinal positivo no período: D (TSMOM 30 dias de baixa frequência, 10% por ativo): +12,9% (IC95% −9,7; +36,6), 52 operações. **Não é achado**: IC contém zero, a hipótese equivalente (H-LF1) já foi reprovada contra comprar-e-manter de mesma exposição, e o ganho vem de ficar fora de um mercado que caiu (comprar-e-manter perdeu −8,6% com o dobro da exposição).

## 1. PARTE 1: respostas às nove perguntas

### (1) Entradas inadequadas
Excesso médio do retorno após a entrada sobre entrar em hora aleatória do mesmo ativo (pb; IC95% por blocos semanais; p de Holm sobre 5 horizontes): 1 h −0,6 [−7,2; +5,7]; 4 h −1,3 [−13,5; +11,2]; 12 h +2,4 [−17,3; +22,8]; 24 h +10,7 [−16,6; +40,0]; 72 h −1,9 [−77,5; +77,6]; **todos com p Holm = 1,0**. Veredito: **NÃO DEMONSTRADO** (nem adequadas nem inadequadas). Em dólares (h = 24): seleção de entrada +209,52 (IC −333,5; +805,3). O custo de ida e volta é 30 pb; o melhor excesso pontual (10,7 pb) é um terço disso, com IC que cobre de −17 a +40 pb.

### (2) Saídas inadequadas
Efeito de saída contra "segurar exatamente 24 h", total −255,92 (IC95% −652,0; +132,1): **NÃO DEMONSTRADO** no total. Por motivo (exploratório, não corrigido; Bonferroni 0,05/3 = 0,017): saída por "TREND virou baixa" (349 ops) −424,07 (IC −736,0; −143,5; p 0,0056); alvo (34) +204,21 (IC +31,4; +394,1; p 0,021); stop (46) −36,06 (IC −204,5; +116,4). Ou seja, a saída por virada de tendência rende menos que segurar 24 h, e o alvo rende mais. **Fragilidade:** com h = 72 todos os sinais mudam e os IC são enormes (tendência +246,4 [−620,9; +1.120,2]); o achado não é robusto ao horizonte de comparação. Coerente com R1/R2/R3 do MAE/MFE (saída antecipada indiscriminada elimina grandes ganhos).

### (3) Frequência
Bruto médio por operação −0,32 US$ (IC95% −1,50; +0,97); custo médio 1,42; líquido médio −1,73 (IC −2,92; −0,45). Cada operação adicional custa em média US$ 1,42 e não traz bruto positivo demonstrável. Rarefação (manter fração 1/k das operações, 1.000 sorteios): k = 2 → líquido esperado −374,75 (faixa −609,8; −128,4); k = 4 → −187,15 (−399,7; +37,0); k = 8 → −96,75 (−259,3; +83,6). A perda cai na proporção do giro retirado e **não vira lucro** (a faixa de k = 8 inclui zero só por variância). Spearman entre nº de operações e líquido por mês: ρ = −0,18 (22 meses; descritivo). Frequência explica a perda no sentido aritmético (sem bruto positivo, quanto mais giro mais perde), não cria vantagem se reduzida.

### (4) Custos
Reuso da Controladoria: taxas 405,29 + slippage 202,64 = 607,93 (≈ 82% da perda líquida). Líquido com multiplicador de custo 0×, 0,5×, 1×, 2×, 3×: −135,58; −439,54; **−743,51**; −1.351,44; −1.959,37. Não existe multiplicador de equilíbrio (bruto < 0): com custo zero ainda se perde.

### (5) Recompras (reentrada ≤ N = 6 h após saída do mesmo ativo; N fixado no pré-registro)
31 reentradas (todas após saída por virada de tendência), líquido −138,50 (média −4,47 contra −1,52 nas demais; diferença −2,95, IC95% −6,84; +1,01; p = 0,14): **NÃO DEMONSTRADO**. Perda atribuível (contrafactual "se rendessem a média das demais"): −91,38, cerca de 12% da perda líquida. Sensibilidade descritiva: N = 1 h (2 ops) −25,35; N = 24 h (183 ops) a relação **inverte** (reentradas melhores que as demais: +2,79 por operação, IC +0,18; +5,57), logo "recompra" não é uma causa robusta.

### (6) Regime inadequado (causal; mediana móvel de 720 h; só dados até e−1)
Tendência ABAIXO da mediana (187 ops) líquido −329,33; ACIMA (242 ops) −414,18. Contraste de bruto médio por operação ABAIXO − ACIMA: −0,5 pb (IC −49,9; +48,2; Holm 1,0). Volatilidade ALTA − BAIXA: −10,4 pb (IC −59,7; +42,6; Holm 1,0). Tabela 2×2 (líquido US$): acima/vol baixa −305,46 (144); acima/vol alta −108,72 (98); abaixo/vol baixa −61,96 (96); abaixo/vol alta −267,37 (91). Veredito: **NÃO DEMONSTRADO**; o regime "ABAIXO" concentra 44% do prejuízo mas também 44% das operações, sem diferença de qualidade por operação.

### (7) Capacidade preditiva ANTES de abrir (rótulo: líquido > 0; taxa-base 30,5% = 131/429)
AUC (IC95% por blocos), todas com p Holm = 1,0 (11 testes): atr14_norm 0,520 [0,466; 0,576]; v24 0,524; vol_rel 0,475; dist_sma50 0,506; dist_sma200 0,510; mom24 0,518; mom168 0,522; fim_de_semana 0,481; madrugada 0,504; ADX 0,524 [0,464; 0,586]; spread_sma 0,520. **Nenhuma discrimina.** Rótulo secundário (vencer segurando 24 h líquido; separa entrada da regra de saída): também nenhuma (AUC 0,46–0,54, Holm 1,0); no rótulo primário AUC 0,47–0,52. Relação risco/alvo/custo é transformação monótona de ATR (mesmo AUC).

### (8) Capacidade preditiva DURANTE a posição (apenas posições ainda abertas; checkpoints 1/2/3/6/12/24 h; n = 421/411/407/377/314/179)
* **Rótulo "líquido final > 0":** 22 das 30 combinações discriminam (retorno corrente líquido, MAE e MFE nos 6 checkpoints; recuo desde a máxima em 2–12 h; volatilidade observada em nenhum; todas com p de Holm 0,012; AUC 0,30–0,83; ex.: retorno corrente AUC 0,646 em 1 h, 0,757 em 6 h, 0,787 em 24 h; MFE 24 h 0,749; recuo desde a máxima 0,396 em 3 h, isto é, mais recuo, menos vencedoras). **Advertência pré-declarada: isto é em boa parte mecânico** (posição que já está no ganho tende a terminar no ganho; stop de 3% e alvo de 6% atuam sobre o mesmo caminho) e não é prova de poder preditivo independente.
* **Rótulo "continuação" (o que ainda vai render do checkpoint até a saída, bruto > 0):** **nenhuma** das 30 combinações discrimina (menor p Holm = 0,62; AUC entre 0,43 e 0,59). Ou seja, saber como a posição está não diz se vale a pena continuar nela.
* **Regra de saída antecipada** (lado ruim definido pela mediana da 1ª metade; avaliada na 2ª metade; 22 regras): efeito líquido total entre −149 e +130 US$ com IC que contém zero em 21 de 22; a única com IC inteiramente positivo (k24_mfe: +71,31, IC +9,4; +136,4, 48 operações) tem **p de Holm 0,53** sobre as 22 regras e não é considerada achado. Nenhuma regra positiva após Holm.

### (9) Existe informação suficiente para justificar alguma operação?
**NÃO.** Critério (a) do pré-registro não é satisfeito por nenhuma característica de entrada; (b) não foi calculado, como pré-declarado. Piso econômico: bruto médio por operação −US$ 0,32 contra custo médio de US$ 1,42; excesso médio de entrada em 24 h de +10,7 pb contra custo de ida e volta de 30 pb. Com estes dados não há como afirmar que alguma operação paga seu custo.

## 2. PARTE 2: comparação A–G (mesmo período 2025-03-01 a 2026-12-15, mesmos candles, mesmos custos 0,10% + 0,05% por lado, mesmas restrições de risco, liquidação final com custo)

Motor comum `op_motor.py`. **Validação:** com as quantidades registradas, o motor reproduz exatamente o registro (líquido −743,51; bruto −135,58; custos 607,93). Com dimensionamento próprio (5% do patrimônio realizado) A dá −763,49 a US$ 10.000 (diferença de dimensionamento/arredondamento das quantidades; usado em todas as colunas para comparabilidade).
Convenções: **A** as 429 operações registradas (saídas por alvo/stop usam o nível de referência registrado, otimista frente a uma execução intrabarra real, NÃO VERIFICADO); **B = A** (ver limitação abaixo); **C** núcleo mínimo SMA10>SMA30 com stop 3%, alvo 6%, saída por cruzamento, 696 operações; **D** TSMOM 30 d, 10% por ativo, 52 operações; **E** comprar-e-manter 10% por ativo (mesmo limite de exposição) e E' 49,85% por ativo sem limite (referência fora das restrições); **F** caixa; **G** 1.000 sorteios (semente 20261225): mesmo ativo e mesmas durações de A em posições aleatórias sem sobreposição. Retorno em % do capital inicial; IC95% por bootstrap em blocos de 7 dias sobre o resultado diário (2.000 réplicas). Câmbio 5,5 **NÃO VERIFICADO** (parâmetro); passos BTC 0,00001 e ETH 0,0001 e nocional mínimo US$ 5 ou 10 **NÃO VERIFICADOS** no repositório (faixa).

### 2.1 Retorno líquido (%) por capital e filtros
| Capital | Mín. nocional | Política | A=B líq. % (ops) | C líq. % (ops) | D líq. % (ops) | E líq. % | F | G média % [p2,5; p97,5] (ops) |
|---|---|---|---|---|---|---|---|---|
| US$10.000 (referencia) | 5 | rejeitar | -7.63 (429) | -10.26 (696) | 12.90 (52) | -8.61 | 0 | -7.10 [-11.8; -2.3] (429) |
| R$500 | 5 | rejeitar | 0.00 (0) | 0.00 (0) | 12.86 (52) | -8.22 | 0 | 0.00 [0.0; 0.0] (0) |
| R$500 | 5 | piso | -9.31 (429) | -12.70 (696) | 12.86 (52) | -8.22 | 0 | -8.63 [-14.4; -2.8] (429) |
| R$500 | 10 | rejeitar | 0.00 (0) | 0.00 (0) | 0.00 (0) | 0.00 | 0 | 0.00 [0.0; 0.0] (0) |
| R$500 | 10 | piso | 0.00 (0) | 0.00 (0) | 0.00 (0) | 0.00 | 0 | 0.00 [0.0; 0.0] (0) |
| R$1000 | 5 | rejeitar | -7.38 (429) | -9.90 (696) | 12.90 (52) | -8.49 | 0 | -6.86 [-11.4; -2.2] (429) |
| R$1000 | 5 | piso | -7.38 (429) | -9.90 (696) | 12.90 (52) | -8.49 | 0 | -6.86 [-11.4; -2.2] (429) |
| R$1000 | 10 | rejeitar | 0.00 (0) | 0.00 (0) | 12.90 (52) | -8.49 | 0 | 0.00 [0.0; 0.0] (0) |
| R$1000 | 10 | piso | -8.94 (429) | -12.18 (696) | 12.90 (52) | -8.49 | 0 | -8.31 [-14.1; -2.7] (429) |
| R$5000 | 5 | rejeitar | -7.59 (429) | -10.22 (696) | 12.87 (52) | -8.58 | 0 | -7.05 [-11.7; -2.2] (429) |
| R$5000 | 5 | piso | -7.59 (429) | -10.22 (696) | 12.87 (52) | -8.58 | 0 | -7.05 [-11.7; -2.2] (429) |
| R$5000 | 10 | rejeitar | -7.59 (429) | -10.22 (696) | 12.87 (52) | -8.58 | 0 | -7.05 [-11.7; -2.2] (429) |
| R$5000 | 10 | piso | -7.59 (429) | -10.22 (696) | 12.87 (52) | -8.58 | 0 | -7.05 [-11.7; -2.2] (429) |
| R$10000 | 5 | rejeitar | -7.62 (429) | -10.24 (696) | 12.88 (52) | -8.61 | 0 | -7.08 [-11.7; -2.3] (429) |
| R$10000 | 5 | piso | -7.62 (429) | -10.24 (696) | 12.88 (52) | -8.61 | 0 | -7.08 [-11.7; -2.3] (429) |
| R$10000 | 10 | rejeitar | -7.62 (429) | -10.24 (696) | 12.88 (52) | -8.61 | 0 | -7.08 [-11.7; -2.3] (429) |
| R$10000 | 10 | piso | -7.62 (429) | -10.24 (696) | 12.88 (52) | -8.61 | 0 | -7.08 [-11.7; -2.3] (429) |

Leitura:
* **A, B e C perdem em todos os capitais em que conseguem operar** (−7,4% a −7,6% e −9,9% a −10,2% em R$ 1.000 a R$ 10.000 com mínimo de US$ 5; mesmo resultado percentual de US$ 10.000: o retorno escala porque o arredondamento é pequeno). D é positiva em todos os capitais em que o mínimo permite (≈ +12,9%); E perde ≈ −8,5%; F é zero.
* **R$ 500 (US$ 90,91):** A e C são **impossíveis** com política "rejeitar" (5% = US$ 4,55 < US$ 5; as 429 e as 696 ordens são recusadas); com política "piso" (elevar ao mínimo de US$ 5, 5,5% do patrimônio, ainda ≤ 10%) operam e perdem mais (−9,3% e −12,7%: o mínimo força exposição e custo relativos maiores). Com mínimo de US$ 10, **nada opera** em R$ 500 (nem D nem E: 10% = US$ 9,09 < 10).
* **R$ 1.000 (US$ 181,82):** com mínimo de US$ 5 opera igual aos maiores; com mínimo de US$ 10 só opera com a política "piso" (−8,9% para A), e as ordens de 5% (US$ 9,09) são recusadas com "rejeitar".
* **O que NÃO escala:** o resultado de US$ 10 mil **não** vale para R$ 500: não por proporcionalidade do retorno, mas porque o mínimo da corretora torna a estratégia de 5% por operação inexecutável abaixo de ≈ US$ 100 (mínimo 5) ou ≈ US$ 200 (mínimo 10). Sensibilidade ao câmbio (4,5 e 6,5; `op_comparacao.json`, `sensibilidade_cambio`): a 4,5, R$ 500 (US$ 111) já opera A parcialmente (317 de 429 ordens aceitas com mínimo 5); R$ 1.000 a 4,5 (US$ 222) opera 403 de 429 com mínimo 10; a 6,5 piora (R$ 1.000 = US$ 154 não opera A com mínimo 10). Ou seja, a fronteira de operabilidade depende diretamente do câmbio e do mínimo, ambos NÃO VERIFICADOS.

### 2.2 Comparações e limitações
* **A vs G (mesmo giro e exposição, 1.000 sorteios):** A (−7,63%) não difere do acaso (G −7,10%; 41% dos sorteios são piores que A; apenas 0,4% dos sorteios de G terminam acima de zero, mas A está dentro da faixa). A seleção de entradas/saídas do sistema não acrescenta nem retira valor distinguível do acaso com mesmo giro; o prejuízo vem do giro (custos) num mercado que caiu.
* **A vs C:** C (núcleo mínimo sem agentes) perde mais (−10,2%) e opera 62% mais; não há evidência de que o núcleo mínimo seja melhor que A. **A vs D:** D é a única referência positiva, mas IC95% [−9,7; +36,6] contém zero e a exposição média é 10,9% contra 3,2% de A; a hipótese equivalente já foi reprovada contra comprar-e-manter de mesma exposição (H-LF1). Em mesma exposição média, comprar-e-manter renderia ≈ −4,4% (−8,6% × 10,9/21,2, aritmética linear), então D bate a referência de mesma exposição neste período, mas o IC é largo e a janela é a mesma já consultada: **exploratório**.
* **E:** comprar-e-manter no limite de 10% por ativo perdeu −8,6% (queda máxima 21,9%); sem limite (E') perdeu −43% com queda máxima de 70%.
* **B (sem agentes LLM, demais regras preservadas): IMPOSSÍVEL de separar de A com estes dados.** Razão exata: as 429 operações vêm do replay 24-J/24-K em modo de regras, sem IA, e `COMPARACAO_24J.json` registra `decisoes_diferentes = 0` entre a arquitetura de 24 agentes e o núcleo. O histórico não contém nenhum parecer de LLM que tenha alterado uma decisão; portanto B = A por construção e **a contribuição histórica do LLM é zero por definição, não medida**. Instrumentação futura (não implementada aqui; exige mudança em `src/`, fora do escopo): por decisão, registrar (i) sinal determinístico, (ii) parecer de cada agente, (iii) `llm_utilizado` (bool), (iv) decisão final e (v) decisão contrafactual sem LLM; só então B e A divergem e podem ser comparados em teste prospectivo.
* Limitações do motor: saída por alvo/stop de A usa o nível registrado (otimista); C/D/G executam na abertura da vela seguinte; sem funding, sem spread separado (embutido nos 5 pb), sem impacto de mercado para ordens maiores; sem dividendos de BNB; posição final liquidada ao fechamento com custo.

## 3. PARTE 3: busca limitada (≤ 3 hipóteses)

Consulta ao histórico (fontes no pré-registro, §3): **as três já foram testadas ou cobertas e encerradas; nenhuma foi executada e nenhuma foi reciclada.**
| Hipótese | Já testada em | Resultado anterior | Veredito aqui |
|---|---|---|---|
| H1 reduzir giro exigindo vantagem esperada > custos | redução de giro: matriz item 13, `NAO_OPERAR`/`INVESTIGACAO_PREJUIZOS` (F2 custo > ganho; 8 filtros), H-LF1/2/3 (≈ 9–28 ops/ano); "vantagem esperada" exige preditor: Q7–Q9 desta autópsia | nenhum filtro aprovado; reduzir giro reduz o prejuízo, não cria bruto | **REPROVADA / FRENTE ENCERRADA**: Q9 = NÃO (nenhum preditor de vantagem pré-entrada; rarefação reduz perda na proporção) |
| H2 exposição por volatilidade | H-LF2 (alvo de vol. 40%), Fase 06 `volatilidade` (0/145), matriz itens 3 e 12 | reprovada (IC contra B&H de mesma exposição inclui 0) | **JÁ TESTADA / ENCERRADA** (HF-2 segue só para o protocolo prospectivo) |
| H3 tendência com saídas causais de baixa frequência | H-LF1/3, Donchian e SMA 20/50 (campeonato), M5-2/3/4, Fase 06 `momentum` | reprovadas pelo critério 2 (vs B&H de mesma exposição) | **JÁ TESTADA / ENCERRADA**; D desta comparação é só a reprodução de H-LF1 no motor comum |
Nº de tentativas anteriores: N ≥ 154 testes para Holm/DSR (M5). Nenhuma divisão treino/teste, bootstrap ou sensibilidade foi necessária porque nada foi executado. Não há correção de Holm entre as três. Decisão: **encerrar a frente de busca no histórico**. O único caminho que acrescenta informação é prospectivo (dados ≥ 2026-12-16 sob `PROTOCOLO_PROSPECTIVO_CONGELADO.md`), onde a aprovação exige anos (≈ 10,5 anos para Sharpe 1, `TRES_HIPOTESES_FINANCEIRAS.md`) e a reprovação exige meses.

## 4. O que não foi verificado
* Filtros reais da corretora (passo, nocional mínimo) e câmbio R$/US$: parâmetros declarados, não verificados.
* Execução intrabarra real de alvo/stop (A usa o nível registrado); fills reais de exchange (as 429 são simulação); drawdown intradiário real do sistema (a curva registrada é diária).
* Contribuição de LLM (ver B). Custos de IA não entram nesta comparação (A foi gerada sem IA).
* Candles ≥ 2026-12-16 reservados e **não lidos**; nenhuma validação prospectiva existe.
* Bibliotecas externas de estatística não foram usadas (numpy puro); AUC, Holm e bootstrap em blocos têm testes unitários próprios, mas não foram conferidos contra pacote externo (scipy/sklearn indisponíveis no ambiente).
* O bootstrap em blocos semanais assume independência entre semanas; p-valores de bootstrap têm piso 0,0004 (5.000 réplicas).

## 5. Resultados negativos (resumo)
Nenhuma entrada, saída, regime, característica pré-entrada ou regra de saída antecipada com vantagem demonstrada; sistema original indistinguível do acaso com mesmo giro; núcleo mínimo C pior que A; frequência e custos explicam a perda (sem custo ainda −135,58); recompras ≤ 6 h explicam no máximo ≈ 12% da perda e não são robustas; R$ 500 não opera o desenho atual; única referência positiva (D) tem IC que contém zero e já foi reprovada por critério mais forte.
