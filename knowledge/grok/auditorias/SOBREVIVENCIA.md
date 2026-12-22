# Análise de Sobrevivência em Operações

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:30:00Z

## Aplicabilidade

- **Kaplan-Meier:** estimável com duração e evento (saída) dos 429 registros. Censura não se aplica se todas as operações foram encerradas.
- **Competing risks / Aalen-Johansen:** adequado para separar saída por alvo, stop e TREND.
- **Cox:** exige covariáveis no momento da entrada (disponíveis: ativo, regime, ATR).
- **MAE/MFE:** exigem candles intermediários (não disponíveis nos registros atuais).

## Protocolo sem vazamento

1. Definir covariáveis exclusivamente com informação até o instante da entrada.
2. Estimar curvas de sobrevivência e incidência por causa em amostra de treino.
3. Validar em período posterior (walk-forward).
4. Não usar duração ou resultado como preditor.

Referências: Kaplan & Meier (1958); aplicação a trading em MQL5 articles e literatura de momentum survival.
