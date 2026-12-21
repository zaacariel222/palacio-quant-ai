# Revisão da estimativa de ~10,5 anos para demonstrar rentabilidade

Script reprodutível: `research/homologacao/revisao_estimativa.py` (saída `dados/revisao_estimativa.json`). Aritmética + momentos amostrais dos retornos diários de comprar-e-manter (descritivos; nenhuma estratégia testada; dados locais só até o candle diário de 2026-12-14, fora do git).

## 1. De onde vem o número
`T_anos = ((z(1-α) + z(poder)) / SR_anual)²`. Com SR verdadeiro = 1,0, poder 80% e α = 0,05/6 (Holm sobre 6 testes, unilateral): z = 2,394 + 0,842 → **T = 10,47 anos**.
Outros pontos (i.i.d. normal): SR 0,5 → 41,9 anos; 1,5 → 4,65; 2,0 → 2,62 (com α = 0,05 sem Holm: 24,7 / 2,75 / 1,55). **Não é "o tempo para provar rentabilidade": é o tempo para detectar, com 80% de chance, um Sharpe VERDADEIRO de 1,0.** Se o Sharpe verdadeiro for maior, precisa de menos tempo; se for ≤ 0, nenhuma quantidade de tempo "prova" lucro.

## 2. Hipóteses embutidas (e o que mudaria com elas)
| Hipótese | Efeito se for falsa | Medido nos dados locais |
|---|---|---|
| Retornos i.i.d. | Autocorrelação positiva aumenta a variância do Sharpe (mais anos); negativa reduz | lag-1 de BTC −0,060 e ETH −0,073: **não infla**; a correção multiplicativa `1+2ρ` fica < 1 e foi **não aplicada** (usei máx(1, ·)) |
| Normalidade | Caudas pesadas e assimetria aumentam o erro (Mertens) | curtose BTC 14,4 / ETH 11,5, assimetria −0,38/−0,16; efeito no Sharpe anual 1,0 é pequeno: **10,77 anos** (vs 10,47) |
| Sharpe constante | Regimes mudam; o Sharpe médio histórico pode não valer no futuro | NÃO VERIFICÁVEL com um único histórico; é a limitação central |
| Poder 80%, teste unilateral | Poder 90% exige ~34% mais anos | convenção |
| Um único candidato | Escolher o melhor de N exige mais: o Sharpe deflacionado exige SR acima do "melhor por acaso" | N = 145: SR a superar por acaso = 3,76 (0,5 ano), 1,88 (2 anos), **0,94 (8 anos)**; N = 300: 1,02 (8 anos) |
**Conclusão:** a estimativa de ~10,5 anos está correta **dentro de suas premissas**, e as premissas mensuráveis (caudas e autocorrelação) não a alteram materialmente; a premissa não mensurável (estabilidade) é a que pode invalidá-la para qualquer lado.

## 3. O que o histórico público já disponível permite
* Há **7,96 anos** de diário local (2019-01 → 2026-12-14). Com isso o menor Sharpe verdadeiro detectável a 80% de poder é **0,88 (α = 0,05) ou 1,15 (Holm sobre 6 testes)**. Isto é: o histórico atual só confirma efeitos grandes; efeitos de 0,5–1,0 continuam indistinguíveis do acaso.
* Mas **todo esse histórico já foi consultado** (Fase 06: desenvolvimento 2022–2026 e holdout 2018–2021 usado uma vez). Reutilizá-lo para confirmar uma nova hipótese é seleção sobre dado visto: o tempo "disponível" não é tempo "limpo". O dado limpo é o prospectivo (≥ 2026-12-16), que acumula 1 ano por ano.

## 4. Alternativas científicas (nenhuma reduz o rigor)
1. **Mais frequência NÃO ajuda**: a variância do Sharpe depende dos anos de dados, não do número de candles; trocar diário por 1 h aumenta só o ruído e o custo.
2. **Mais ativos ajudam menos do que parece**: ativos correlacionados valem menos. Com 8 ativos e correlação média 0,7, o número efetivo é ≈ 1,4 (0,5 → 1,8; 0,85 → 1,15). Painel só com N_efetivo declarado.
3. **Efeitos maiores** são detectáveis cedo: Sharpe 1,5 em 4,65 anos (Holm) ou 2,75 (sem Holm). Pré-declarar o efeito mínimo de interesse reduz a necessidade, sem afrouxar α.
4. **Testes sequenciais** (SPRT, alpha-spending): permitem **parar cedo para rejeitar** (efeito nulo claro) ou para aprovar efeitos muito grandes, preservando o erro tipo I. Útil para abandonar rápido (o que o histórico já fez).
5. **Múltiplos regimes**: a história 2019–2026 tem inverno 2022, altas 2020–21 e 2024: dá para estratificar por regime causal, mas cada regime tem T menor e **menos** poder; serve para ver instabilidade, não para aprovar.
6. **Priors céticos / hierárquico bayesiano**: encolhem o Sharpe observado; reduzem falsos positivos; não aprovam mais rápido.
7. **Dados anteriores a 2019 ou de outras corretoras** (Binance spot desde 2017-08; outras bolsas desde antes): ampliam T, mas mudam microestrutura e liquidez; exigem download (autorização) e declarar o mercado como outro. Disponibilidade e qualidade: NÃO VERIFICADO.
8. **Não fazer**: reduzir o poder, α ou o número de testes declarados; trocar de hipótese após ver resultado; contar como independentes períodos que já viram o mesmo desenvolvimento.

## 5. Implicação para as decisões
* "10,5 anos" não é prazo de espera: é o preço de detectar um Sharpe 1,0. O sistema precisa antes de **um Sharpe líquido positivo com efeito grande**, o que o diagnóstico (bruto ≈ 0, custos 81,8%) não mostra.
* Reprovar é rápido (caixa vence); aprovar é lento. Isso é assimetria da estatística, não da implementação.
