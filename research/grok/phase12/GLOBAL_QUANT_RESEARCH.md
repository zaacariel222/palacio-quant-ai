# GLOBAL_QUANT_RESEARCH.md
## Pesquisa quantitativa internacional — FASE 12

**Branch:** `grok/phase12-advanced-research`  
**Data:** 2026-12-15  
**Fontes:** primárias verificadas

---

## Metodologias investigadas

### 1. Adaptive Markets Hypothesis (Lo, 2004)

**Fonte:** Lo, A.W. (2004). "The Adaptive Markets Hypothesis." *Journal of Portfolio Management*, 30(5), 15-29. DOI: 10.3905/JPM.2004.442611

**Fundamentação:** Mercados evoluem; eficiência é dinâmica, não estática. Estratégias decaem à medida que são exploradas.

**Dados necessários:** Séries longas de retornos, regimes identificáveis.

**Limitações:** Qualitativa; não prescreve estratégia específica.

**Viabilidade VPS:** Alta. Conceito guia para seletor adaptativo.

**Risco de sobreajuste:** Baixo (framework, não modelo).

---

### 2. Time-Series Momentum (Moskowitz, Ooi, Pedersen, 2012)

**Fonte:** Moskowitz, T.J., Ooi, Y.H., Pedersen, L.H. (2012). "Time series momentum." *Journal of Financial Economics*, 104(2), 228-250.

**Fundamentação:** Retornos passados preveem retornos futuros em múltiplos ativos e horizontes.

**Dados necessários:** Retornos diários/mensais, múltiplos ativos.

**Limitações:** Decai em períodos de reversão; custos reduzem edge.

**Viabilidade VPS:** Alta. SMA é aproximação simples.

**Risco de sobreajuste:** Médio. Parâmetros (lookback) sensíveis.

---

### 3. Volatility Targeting (Moreira & Muir, 2017)

**Fonte:** Moreira, A., Muir, T. (2017). "Volatility-Managed Portfolios." *Journal of Finance*, 72(4), 1611-1644.

**Fundamentação:** Reduzir exposição quando vol alta melhora Sharpe.

**Dados necessários:** Volatilidade realizada.

**Limitações:** Pode perder rallies pós-crise.

**Viabilidade VPS:** Alta. Implementação simples.

**Risco de sobreajuste:** Baixo.

---

### 4. Meta-Labeling (López de Prado, 2018)

**Fonte:** López de Prado, M. (2018). *Advances in Financial Machine Learning*. Wiley.

**Fundamentação:** Modelo secundário decide se executar sinal primário.

**Dados necessários:** Sinais primários, features, labels.

**Limitações:** Requer dados suficientes; risco de overfitting.

**Viabilidade VPS:** Média. Computacionalmente leve se features simples.

**Risco de sobreajuste:** Alto sem purged CV.

---

### 5. Triple Barrier Method (López de Prado, 2018)

**Fonte:** Ibid.

**Fundamentação:** Labels baseados em barreiras de lucro, perda e tempo.

**Dados necessários:** Preços, volatilidade.

**Limitações:** Parâmetros (barreiras) afetam labels.

**Viabilidade VPS:** Alta.

**Risco de sobreajuste:** Médio.

---

## Conclusão

Nenhuma metodologia oferece edge garantido após custos em crypto. A Fase 11 confirmou: SMA 10/30 candidata em ETH/SOL, mas walk-forward perdeu para buy-and-hold com drawdowns de -54% a -83%. Não há evidência suficiente para promover.
