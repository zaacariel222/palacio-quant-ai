# Validação científica — metodologia do laboratório

## Princípios

1. **Sem lookahead**: o sinal do candle t só usa dados até t e rende t→t+1.
   Indicadores são calculados de forma causal (EMA/RSI recursivos).
2. **Holdout inédito**: os últimos 25% cronológicos de cada série são
   reservados e nunca usados para escolher parâmetros. Estratégia que ganha
   no treino e perde no holdout é marcada como suspeita de sobreajuste.
3. **Walk-forward**: além do holdout único, 4 janelas cronológicas
   sequenciais medem estabilidade temporal (`lab.arena.walk_forward`).
4. **Custos realistas**: taxa de 0,10% + slippage de 0,05% por mudança de
   posição, aplicados a todos os participantes igualmente. Sem custos, o
   controle aleatório pareceria apenas "ruim"; com custos, perde 41,9%.
5. **Intervalos de confiança**: bootstrap percentílico (500–2.000 réplicas,
   seed fixa) sobre os retornos por candle.
6. **Múltiplos testes**: p-valores binomiais corrigidos por Bonferroni ao
   comparar várias estratégias/agentes — com 7 estratégias, o limiar por
   teste é 0,05/7 ≈ 0,007.
7. **Controle negativo**: uma estratégia aleatória reprodutível participa de
   toda Arena; qualquer método que não a supere de forma consistente não
   demonstrou vantagem.
8. **Escore composto**: ranking combina Sharpe, consistência entre janelas,
   drawdown, holdout e significância — nunca apenas o maior lucro histórico.

## Vieses tratados explicitamente

- **Sobrevivência**: usamos apenas ativos líquidos atuais (BTC/ETH/SOL);
  resultados não generalizam para ativos deslistados.
- **Regime único**: a janela de ~41 dias é predominantemente de baixa
  (REGIME: 59,8% de baixa). Conclusões são condicionais ao regime.
- **Horizonte de avaliação**: acurácias de agentes medidas contra o próximo
  ciclo penalizam hipóteses de horizonte maior (TREND multiperíodo). O
  laboratório recomenda horizontes declarados por agente (1h, 4h, 24h).
- **Amostra pequena**: 55 ciclos de produção e 250 candles de holdout têm
  poder estatístico limitado; ausência de significância não prova ausência
  de efeito — prova apenas que o efeito, se existe, é menor que o ruído
  detectável nesta amostra.
- **Sobreajuste de parâmetros**: parâmetros (EMA 9/21, RSI 30/55/70) são os
  clássicos/de produção, não otimizados nesta amostra.

## Protocolo para promover uma estratégia (recomendado)

1. Superar buy-and-hold e o controle aleatório no treino **e** no holdout.
2. Sharpe positivo no holdout e IC95 do retorno sem incluir perdas grandes.
3. Consistência walk-forward ≥ 3 de 4 janelas não negativas.
4. Significância após Bonferroni.
5. Sobreviver aos choques do TEMPEST (−10%/−20%/−35%) dentro dos limites de
   risco vigentes (drawdown máx. 10%).
6. Período de observação em simulação contínua antes de qualquer uso
   operacional — promoção nunca automática.

Nenhuma estratégia testada até aqui cumpre o protocolo. Isso é um resultado
válido e importante: o sistema atual preserva capital por inatividade, e
nenhuma alternativa simples testada demonstrou vantagem estatística nesta
janela. Rentabilidade passada, mesmo quando positiva, não garante
rentabilidade futura.
