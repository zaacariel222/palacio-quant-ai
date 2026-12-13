# GROK_GLOBAL_RESEARCH.md
## Pesquisa Internacional — Plataformas Quantitativas

**Data:** 13/12/2026

### Microsoft Qlib
- **Link:** https://github.com/microsoft/qlib
- **Licença:** MIT
- **Última atualização:** Dezembro 2026 (ativo)
- **Arquitetura:** Pipeline completo de pesquisa ML (dados, features, modelos, backtest)
- **Tecnologias:** Python, LightGBM, LSTM, Transformers
- **Evidências de desempenho:** Benchmarks internos; sem claims de alpha real
- **Aproveitável:** Pipeline de features e modelos; não engine de execução
- **Limitação:** Foco em ações chinesas; complexidade alta

### QuantConnect LEAN
- **Link:** https://github.com/QuantConnect/Lean
- **Licença:** Apache 2.0
- **Arquitetura:** Event-driven, modular, C# core + Python
- **Valor:** Backtest rigoroso, ausência estrutural de look-ahead
- **Limitação:** Uso completo frequentemente exige cloud pago

### Freqtrade + FreqAI
- **Link:** https://github.com/freqtrade/freqtrade
- **Licença:** GPL-3.0
- **Arquitetura:** Retraining adaptativo, suporte a XGBoost/LightGBM/PyTorch
- **Evidências:** Mistas; comunidade ativa, poucos resultados auditados publicamente
- **Aproveitável:** Mecanismo de retraining periódico

### NautilusTrader
- **Link:** https://github.com/nautechsystems/nautilus_trader
- **Licença:** LGPL-3.0
- **Arquitetura:** Rust-native event-driven, determinístico
- **Valor:** Alta performance e replay determinístico
- **Limitação:** Curva de aprendizado

### Outros
- Hummingbot (Apache 2.0): Market making
- FinRL (MIT): RL baselines
- TradingAgents (Apache 2.0): Multiagente LLM — risco de look-ahead em papers

**Conclusão:** Nenhuma plataforma oferece evidência pública robusta de rentabilidade líquida consistente em crypto após custos.