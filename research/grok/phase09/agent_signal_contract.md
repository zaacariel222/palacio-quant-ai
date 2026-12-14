# Contrato de exportação de sinais históricos

Para ablation dos 24 agentes, o Claude deve exportar:

```json
{
  "agent": "ATLAS",
  "symbol": "BTCUSDT",
  "interval": "1d",
  "signals": [
    {"open_time": 1710892800000, "signal": 1, "confidence": 0.7},
    {"open_time": 1710979200000, "signal": 0, "confidence": 0.5}
  ],
  "sha256": "..."
}
```

- `signal`: -1, 0 ou 1 (causal, sem look-ahead).
- `open_time`: ms UTC do candle fechado.
- Um arquivo por agente/símbolo/intervalo.

Ferramenta de ablation pronta em `ablation.py` (aceita sinais externos).
Sem dados individuais, ablation permanece bloqueada.
