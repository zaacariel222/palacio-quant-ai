# Validação do teste KPSS de estacionariedade

**Arquivo:** `src/palacio/quant/unit_root.py`  
**Branch:** `grok/global-quant-research`  
**Data:** 2026-12-14

## Ambiente

```
Python 3.10.21
numpy 2.2.6
statsmodels 0.15.0
scipy 1.15.3
```

## Hipótese

- **H0:** a série é estacionária (ao redor de constante ou tendência).
- **Rejeitar H0 (p < 0.05):** evidência contra estacionariedade (raiz unitária ou tendência estocástica).

Complementar ao ADF (cujas H0 são opostas).

## Tamanho e poder (100 sementes, n=200, α=0.05)

| DGP | H0 verdadeira? | Rejeições | Taxa |
|-----|----------------|-----------|------|
| Ruído branco | Sim | 6/100 | 6.0% |
| Random walk | Não | 84/100 | 84.0% |

- Tamanho próximo do nominal (6% vs 5%).
- Poder de 84% no random walk com n=200.

## Sensibilidade a `regression`

| regression | Descrição | p (ruído branco) |
|------------|------------|-------------------|
| `'c'` | Constante (level stationarity) | 0.1000 |
| `'ct'` | Constante + tendência | 0.1000 |

## Limitações

- p-valores de KPSS em statsmodels são interpolados e **truncados em [0.01, 0.1]**.
- Warning de depreciação futura do retorno de tupla.
- Referência: `statsmodels.tsa.stattools.kpss`.
- Simulação apenas; não altera PBO/CSCV.
- Módulo no laboratório, fora do fluxo de ordens.
- Main preservada.

## Uso combinado com ADF

| ADF | KPSS | Interpretação típica |
|-----|------|----------------------|
| Rejeita | Não rejeita | Estacionária |
| Não rejeita | Rejeita | Não-estacionária |
| Ambos rejeitam ou nenhum | — | Inconclusivo |
