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
