# Investigação do EINSTEIN (somente simulação; EXPLORATÓRIA)

> Estado: **pré-declaração**, commitada ANTES de qualquer execução desta investigação. Os resultados são acrescentados depois, sem alterar esta seção. Rótulo: **EXPLORATÓRIO** (janela já examinada no campeonato). Nenhuma estratégia é otimizada aqui e nenhuma vantagem é declarada.

## Pergunta
No campeonato (`CAMPEONATO.md`) apenas `orig_EINSTEIN` terminou acima do caixa no teste (2026-01-01 a 2026-12-15): +0,47% com 5 operações. Isso é uma característica reproduzível e economicamente justificável, ou é compatível com acaso?

## Dados e restrições
- Velas 1 h BTCUSDT/ETHUSDT locais (fora do git), corte duro < 2026-12-16 (`dados_locais.py`). A semente "24t-HOLDOUT" e qualquer dado >= 2026-12-16 não são lidos.
- Motor, custos (0,15% por lado), stop 3%, alvo 6%, cooldown 4 h e posição de 5%: os do campeonato (`campeonato/motor.py`), sem alteração.
- Regra do EINSTEIN (`orchestrator/analysts.py::einstein`): t de Student da média dos retornos horários das últimas 300 velas fechadas. Entrada: t > 1,96; saída por sinal: t <= 0 (`competidores.sinais_originais`). Função real, sem reimplementação (a vetorizada, se usada, só entra com teste de equivalência).
- Publicar somente agregados e IDs anonimizados; nenhum CSV real no git.

## Método pré-declarado
1. **Reprodução:** reexecutar o EINSTEIN no motor e conferir 5 operações e +0,47% no teste (e as do treino). Se não reproduzir, parar e reportar.
2. **Ausência de vazamento:** teste automatizado que trunca os candles em i+1 e prova que `t` em i e as características de cada entrada são idênticas às obtidas com a série completa.
3. **Por operação (5):** t e média dos retornos na entrada; retorno 24 h e 7 d antes; preço/SMA50; ADX, ATR%, ranking de volatilidade (`nao_operar.features_pit`); regime; custo versus movimento (movimento bruto % contra 0,30% de ida e volta); motivo da saída, duração; MFE/MAE na operação; retorno do ativo nas 24 h e 72 h seguintes à saída (somente descritivo, pós-fato).
4. **Raridade:** quantas horas por ativo e período têm t > 1,96; quantas entradas viram operações (cooldown, limites).
5. **Controle por Monte Carlo (20.000 sorteios, semente 20261222):** mesmo número de operações (5), mesmo ativo e mesma duração de cada operação real, entradas uniformes na janela de teste (início + duração dentro da janela), mesma exposição (nocional real) e mesmo custo. Estatística: soma do líquido / 10.000 (>= observado). p = (acertos+1)/(sorteios+1). Controle B: idem, entradas restritas a horas com fechamento > SMA50 do ativo (mesmo regime de alta). Correção por multiplicidade (Sidák) para os 10 competidores em disputa no campeonato: p_aj = 1-(1-p)^10.
6. **Poder estatístico de 5 operações:** pelo desvio da soma sob o controle A: efeito mínimo detectável (alfa 5% unilateral, poder 80%) e o poder para efeitos verdadeiros de +0,5, +1, +2 e +3 p.p. de retorno bruto médio por operação; número de operações para detectar o efeito observado.
7. **Reprodutibilidade (sensibilidade pré-declarada, no máximo 5, sem busca):** V1 limiar 1,64; V2 limiar 2,33; V3 janela 150 velas; V4 janela 600 velas; V5 saída por tempo fixo de 72 h no lugar do sinal t <= 0. Mais as divisões da regra original por período (treino 2025-03 a 2025-12; teste 2026) e por ativo. Tudo no mesmo motor.

## Critérios de conclusão (pré-declarados)
- "Reprodutível" exige simultaneamente: retorno líquido > 0 no treino **e** no teste para a regra original; > 0 no teste em pelo menos 4 das 5 variações; **e** p do controle A < 0,05 (Sidák incluído).
- Se p (controle A) >= 0,05: "compatível com acaso". Se o número de operações < 30 em qualquer período: "amostra insuficiente" (vale sempre para 5 operações).
- Justificativa econômica é registrada à parte (persistência de tendência/momentum é conhecida na literatura), mas **não** substitui evidência estatística.
- Nunca será usado o termo "vantagem comprovada". Resultado negativo é válido.

---

# Resultados (acrescentados depois da pré-declaração; sem alterar o método)
Reprodução: `PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/einstein/investigar.py` → `docs/homologacao/dados/investigacao_einstein.json`. Código: `research/homologacao/einstein/{nucleo,investigar}.py`; testes: `tests/test_investigacao_einstein.py` (6 testes; incluem o de vazamento: adulterar todas as velas posteriores à decisão não altera o t nem as características da entrada). Rótulo: **EXPLORATÓRIO**.

## 1. Reprodução
O motor reproduz o campeonato: **5 operações e +0,47%** no teste (US$ +46,97) e **24 operações, −0,42%** no treino (US$ −42,02).

## 2. Por que o EINSTEIN opera tão pouco
A regra real é um **teste t da média dos 299 retornos horários** das últimas 300 velas; entra quando t > 1,96 e sai quando t <= 0 (ou stop/alvo). Para t > 1,96 a deriva horária precisa ser ≥ 1,96·σ/√299 ≈ 0,113 σ. Com σ horário de 0,46% (BTC) e 0,75% (ETH) no treino isso equivale a **alta acumulada de ≈ 17% (BTC) e ≈ 29% (ETH) em 300 horas (12,5 dias)**. É um filtro de rali extremo, daí a raridade: t > 1,96 em apenas **1,4% (BTC) e 7,3% (ETH)** das horas do treino e **3,1% e 2,8%** no teste; dessas horas só 29 viraram entradas (cooldown, uma posição por ativo, 3 posições). Não é "tendência": é entrada tardia depois de um movimento de 15 a 30% (a posição inicia com RSI/ADX já altos: ADX 43 a 69 nas 5 entradas).

## 3. As 5 operações do teste (IDs anonimizados; todas em **2026-08**)
| ID | Ativo | t | Alta 300 h | Ret. 7 d | ADX | Rank vol. | Movimento bruto | Saída | Duração | Líquido US$ | Após a saída (24 h / 72 h) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ein_1 | ETH | 2,01 | +22,3% | +25,1% | 66,6 | 0,98 | +7,20% (24x o custo) | alvo | 29 h | +34,30 | −4,2% / −1,2% |
| ein_2 | BTC | 1,98 | +13,4% | +16,0% | 63,3 | 0,96 | +7,53% (25x) | alvo | 8 h | +35,94 | −2,6% / −2,8% |
| ein_3 | BTC | 2,18 | +19,2% | +23,3% | 69,3 | 1,00 | +0,10% (0,3x) | sinal | 294 h | −1,02 | +5,7% / +3,1% |
| ein_4 | ETH | 2,37 | +30,6% | +33,5% | 59,0 | 0,96 | −3,02% | stop | 3 h | −16,65 | −2,7% / +2,8% |
| ein_5 | ETH | 2,01 | +26,3% | +28,3% | 42,9 | 0,98 | −0,82% | sinal | 273 h | −5,59 | +5,2% / +3,5% |

Observações (descritivas):
- **Um único episódio.** As 5 entradas ocorreram no mesmo mês, durante o mesmo rali; a correlação horária BTC×ETH no teste é 0,89. Na prática há **~1 observação independente**, não 5.
- **Concentração:** o resultado vem de dois alvos (+US$ 70,2). Sem a melhor operação o teste cai para **+0,11%**; sem as duas melhores, para **−0,23%**. Duas das cinco saídas por alvo foram seguidas de queda de 2 a 4% em 24 h (saída "certa" por sorte do rali); as duas saídas por sinal tardaram 11 a 12 dias e depois o preço subiu.
- **Custo vs. movimento:** as duas vencedoras moveram 24x e 25x o custo de 0,30%; as outras três não pagaram o custo. Nenhuma informação pós-entrada foi usada para decidir (decisão no fechamento anterior; teste de vazamento passa).
- Teste t das 5 operações (líquido % por operação): média +1,89%, desvio 4,85%, **t = 0,87 (4 g.l.; crítico 2,13)**; 2 de 5 ganhadoras.

## 4. Acaso: o que um sorteio com a mesma exposição daria
20.000 sorteios, semente 20261222; 5 operações com o mesmo ativo, duração e nocional, entradas aleatórias dentro do teste; soma do líquido / US$ 10.000 (observado: +0,47%).
| Controle | Média do nulo | p5 a p95 | p (>= +0,47%) | p ajustado (Sidák, 10 competidores) |
|---|---|---|---|---|
| A. entradas uniformes | −0,28% | −1,52% a +0,97% | **0,140** | 0,78 |
| B. só em regime de alta (fecha > SMA50) | −0,21% | −1,41% a +0,97% | 0,137 | 0,77 |
| C. um único episódio (deslocamentos relativos preservados) | −0,28% | −2,15% a +1,17% | 0,190 | 0,88 |
Em cerca de 14% a 19% dos sorteios, operar 5 vezes ao acaso rende pelo menos +0,47%. No treino a regra obteve −0,42% (24 operações; nulo −0,05%; p = 0,62).

## 5. Poder estatístico de 5 operações
Desvio da soma sob o nulo A: 0,74 p.p. O **efeito mínimo detectável (alfa 5% unilateral, poder 80%) é de ≈ 7,4 p.p. de retorno bruto médio por operação**. O poder para efeitos verdadeiros de +0,5, +1, +2 e +3 p.p. por operação é **6%, 8%, 14% e 23%**. Ou seja: com 5 operações, mesmo uma vantagem real de +2 p.p. por operação (altíssima) seria detectada em apenas 14% das vezes. O teste **não tem poder** para confirmar nem refutar vantagem.

## 6. Reprodutibilidade (sensibilidade pré-declarada; sem busca de parâmetros)
| Variação | Treino (ops; retorno %) | Teste (ops; retorno %) |
|---|---|---|
| original (t > 1,96; janela 300) | 24; −0,42 | 5; **+0,47** |
| V1 limiar 1,64 | 29; +1,17 | 14; −0,01 |
| V2 limiar 2,33 | 18; −1,31 | 3; −0,28 |
| V3 janela 150 | 25; +0,84 | 12; +0,25 |
| V4 janela 600 | 25; −0,12 | 5; −0,16 |
| V5 saída 72 h (mesmas entradas; aproximação por operação) | 24; +1,02 | 5; +0,63 |
Por ativo (regra original): BTC treino −0,10% (4 ops), teste +0,35% (2); ETH treino −0,32% (20), teste +0,12% (3).
Critérios pré-declarados: treino positivo **não** (−0,42%); variações positivas no teste **2/5** (V3 e V5; exigia ≥ 4); p ajustado do controle A < 0,05 **não** (0,78). **Reprodutível: NÃO.** O sinal do resultado muda com limiar, janela e período, que é o padrão esperado de ruído em amostras pequenas (V5 e V1 olham para dados já vistos e não são evidência de vantagem; não foram buscados).

## Conclusão (linguagem pré-declarada)
- **Amostra insuficiente** (5 operações no teste, 29 no total; mínimo pré-declarado de 30 por período) **e compatível com acaso** (p = 0,14 contra operações aleatórias com a mesma exposição; p ajustado ≈ 0,8).
- O +0,47% é **resultado de um único rali (agosto de 2026) com duas saídas por alvo**; não é uma vantagem comprovada, e a estratégia **não** deve ser otimizada para essas operações.
- "Superou o caixa" também é facilitado por operar quase nada: com 5 operações o custo total foi de US$ 7,50, enquanto os demais competidores operam centenas de vezes e pagam centenas de dólares de custo.
- Justificativa econômica: persistência de curto prazo (momentum) é um fenômeno descrito para criptoativos, então a *hipótese* é plausível; entretanto aqui ela entra tarde (depois de +15% a +30%), vê só um episódio e não tem poder para ser confirmada. Para testar de fato seriam necessárias ≳ 30 operações em episódios independentes (outros regimes e anos); isso depende de dados públicos mais extensos e é tratado na revisão da estimativa de tempo, não aqui.

## Limitações
Janela já examinada (exploratório); sem correção formal além do Sidák por 10 competidores; V5 por operação ignora a interação de carteira; stop/alvo checados no fechamento e execução na abertura seguinte (sem simular o preço intravela); controles supõem independência entre operações (o controle C mostra que isso não muda a conclusão). **NÃO VERIFICADO:** comportamento em 2024 e anteriores (sem dados locais), e em outros ativos.
