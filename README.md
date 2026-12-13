# PALÁCIO QUANT AI — Intelligence Research Lab 5.0

Branch: `muse/quant-research-lab` · Laboratório independente de pesquisa.
Não altera a `main`, o backend oficial nem as branches do Claude Code.
Ambiente sempre de **simulação e pesquisa**: sem dinheiro real, sem chaves
privadas, sem serviços pagos. Nenhum resultado aqui promete rentabilidade.

## Estrutura

- `lab/` — código experimental determinístico:
  - `data.py` — candles públicos Binance + leitura somente-leitura do banco
    do backend; divisão treino/holdout; validação de qualidade (ARGUS).
  - `metrics.py` — Sharpe, Sortino, drawdown, profit factor, bootstrap,
    teste binomial, Bonferroni.
  - `strategies.py` — estratégias da Arena (buy-and-hold, EMA crossover,
    RSI, MACD, réplica da porta atual, variante relaxada, controle aleatório).
  - `arena.py` — QUANT ARENA: carteiras independentes, custos, escore
    composto, walk-forward.
  - `specialists.py` — os 8 especialistas de pesquisa (25–32).
  - `audit.py` — ablation da porta de decisão e classificação dos 24 agentes.
  - `config/` — YAMLs dos especialistas (system prompt, ferramentas,
    permissões restritas ao laboratório).
  - `reports/` — relatórios JSON de execuções reais (Arena, ablation,
    especialistas, classificação).
  - `visual/` — módulo 3D procedural do laboratório (`lab-room.gltf`,
    gerador `build-lab.mjs`, prévia `preview.html`).
  - `tests/` — testes (pytest).
- `docs/research/` — documentos da missão:
  `MARKET_RESEARCH.md`, `LOSS_INVESTIGATION.md`, `AGENT_AUDIT.md`,
  `QUANT_ARENA.md`, `SCIENTIFIC_VALIDATION.md`, `MULTI_MARKET_RESEARCH.md`,
  `CLAUDE_RECOMMENDATIONS.md`.

## Como executar

```bash
python -m pytest lab/tests -q
python -m lab.run_lab   # baixa candles públicos, roda Arena/ablation/especialistas
```

Requer: Python 3.12, numpy, pandas, httpx (mesmo ambiente do backend).
Dados de produção são lidos em modo somente-leitura de
`~/workspace/palacio-quant-ai/data/`.

## Especialistas (somente laboratório)

25 SHERLOCK (causas dos prejuízos) · 26 DARWIN (evolução de estratégias) ·
27 ARGUS (qualidade de dados) · 28 TEMPEST (cenários extremos) ·
29 REGIME (regimes de mercado) · 30 VALIDATOR (validação estatística) ·
31 COST (custos) · 32 JUDGE (avaliação de agentes).
Nenhum possui credenciais nem autorização para executar operações.
