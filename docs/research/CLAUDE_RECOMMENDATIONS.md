# Recomendações ao Claude Code (retorno ao backend)

Contexto: laboratório independente `muse/quant-research-lab` auditou 55
ciclos de produção simulada e executou a QUANT ARENA sobre 3.000 candles 1h
reais. Backend oficial não foi alterado. Recomendações em ordem de
prioridade, com evidência e esforço estimado.

## P1 — Redesenhar a agregação de decisão (impacto: alto)

Hoje: `BUY = TREND.aligned_up ∧ RSI<70 ∧ ¬GUARDIAN.BLOCK`. Evidência: porta
aberta em 1,4% dos candles; 21 agentes sem caminho causal até a decisão;
NEURAL (72,2% de acurácia, p=0,0015) fora da decisão. Proposta: escore
ponderado por evidência com pesos aprendidos/validados no laboratório
(ex.: logistic stacking sobre sinais dos 6 emissores + regime), mantendo o
veto do motor de risco intacto. Validar na Arena com holdout antes de
promover. Não remover a proteção atual sem substituto validado: sem TREND,
o replay perde −38,8%.

## P2 — Corrigir a resolução de resultados dos agentes (impacto: alto)

`resolve_outcomes` resolve sinais de qualquer idade contra o preço do ciclo
seguinte e ignora sinais neutros. Proposta: horizonte declarado por agente
(1h/4h/24h), resolução apenas após o horizonte, e registro de neutros como
"sem previsão" fora do denominador de acurácia mas dentro da taxa de
cobertura. Sem isso, scorecards punem hipóteses de longo prazo (TREND 0/20).

## P3 — Investigar MULTIVERSE e o trio VISION/TREND/PULSE (impacto: médio-alto)

MULTIVERSE: 22,2% de acurácia (p=0,0001) — verificar se a probabilidade
reportada está invertida em relação ao desfecho medido ou se o horizonte do
Monte Carlo (bootstrap de retornos) não corresponde ao horizonte de
avaliação. VISION×TREND×PULSE têm correlação |1,0|: fundir em uma única
evidência de direção ou diversificar as fontes (ex.: PULSE só sentimento
externo, sem componente de preço).

## P4 — Dar caminho de saída e de venda simulada (impacto: médio)

Não há SELL executável sem posição aberta nem regra de saída além de CLOSE
manual. Proposta: regra de saída por invalidação de tendência e stop por
ATR, testadas na Arena; venda a descoberto apenas como experimento de
laboratório até validação completa.

## P5 — Dimensionamento de posição por volatilidade (impacto: médio)

Hoje: 5% fixo do equity. Proposta: tamanho inversamente proporcional ao
ATR% (volatility targeting), respeitando os limites atuais do
`risk_limits.yaml`. Testar na Arena com drawdown como critério primário.

## P6 — Portão de promoção de estratégias (impacto: médio)

Adotar o protocolo de `SCIENTIFIC_VALIDATION.md` (holdout + walk-forward +
Bonferroni + TEMPEST) como requisito no CI para qualquer mudança de regra
de decisão. Nenhuma promoção automática.

## P7 — Regime como contexto explícito (impacto: médio)

Adicionar o classificador de regime (tendência × volatilidade) ao contexto
dos agentes e registrar o regime em cada decisão de auditoria — permite
aprender "qual agente funciona em qual regime" (ex.: EMA crossover só foi
positivo na janela de alta do walk-forward).

## P8 — Custos no laço de decisão (impacto: baixo-médio)

Incorporar custo esperado (taxa+slippage) ao limiar de entrada: só propor
operação se a vantagem esperada superar 2× o custo de ida e volta. Na
Arena, estratégias frequentes pagaram US$ 466–754 em 750 candles.

## P9 — Ativar a camada LLM com orçamento controlado (impacto: baixo-médio)

A infraestrutura existe (`llm_providers.py`) com orçamento zero. Sugestão:
ativar apenas ORACLE e CHALLENGER com teto diário pequeno e grounding
numérico já implementado, medindo se a interpretação melhora a acurácia dos
sinais antes de expandir. Registrar custo por decisão no ledger (já há
suporte via `wallet.add_ai_cost`).

## P10 — Expansão multi-mercado por camadas (impacto: estratégico)

Ordem recomendada em `MULTI_MARKET_RESEARCH.md`: cripto multi-exchange
(Kraken/Coinbase, APIs públicas gratuitas) → ações/ETFs EUA → B3 (delayed)
→ índices via ETF proxy. Exige camada canônica de dados (símbolo, calendário
de pregão, ajustes corporativos) antes de qualquer novo agente.

## O que NÃO fazer

- Não forçar operações para "melhorar" estatísticas: a inatividade atual é
  proteção real (drawdown 3,2% vs 30,9% do buy-and-hold na janela).
- Não promover NEURAL direto à decisão sem validação em holdout: 72,2% em
  54 sinais de um único regime pode ser sorte de regime.
- Não otimizar parâmetros sobre a mesma janela usada para avaliar.
