# DATA ACQUISITION — Dados reais Binance Spot (Fase 05.2, W3)

**Quant Research Lab — Palácio Quant AI** · Isaac Ariel (Palácio Digital) · 13/12/2026
**Importador:** `lab/data/binance_import.py` · **Datasets:** `lab/data/datasets/`
**Testes:** `python3 -m unittest test_binance_import` — **10 testes, OK**.

## 1. Resultado: dados reais obtidos — sem pendência de rede

**25 datasets obtidos, 0 falhas, 150 chamadas, peso final 1m = 2.**
Total: **149.975 candles fechados** (5 símbolos × 5 intervalos).
Recuperado em 13/12/2026, `serverTime` 2026-12-13T14:04:52Z, pelo importador
`binance_import.py` (urllib stdlib, sem chave, só leitura pública).

### 1.1 O endpoint

- `https://api.binance.com/api/v3/klines` devolve **HTTP 451** ("Service
  unavailable from a restricted location") a partir desta localização —
  verificado em `api.binance.com` e `api1–api4.binance.com` em 13/12/2026.
- `https://data-api.binance.vision/api/v3/klines` devolve **HTTP 200** com
  klines reais. É o domínio de dados públicos que o próprio backend usa
  (`REAL_DATA_AUDIT.md` §3.1: `BASE_URL = "https://data-api.binance.vision"`),
  o mesmo endpoint público, sem chave, só noutro domínio. É o padrão do
  importador (`--base-url` permite trocar). Limite publicado: 6000 de
  peso/min; o importador pausa aos 5000 e dorme 0,1 s entre chamadas
  (peso por chamada klines: 2).

### 1.2 Datasets (todos `source="real_binance"`)

| Símbolo | 5m | 15m | 1h | 4h | 1d |
|---|---:|---:|---:|---:|---:|
| BTCUSDT | 9.999 | 9.999 | 4.999 | 2.999 | 1.999 |
| ETHUSDT | 9.999 | 9.999 | 4.999 | 2.999 | 1.999 |
| SOLUSDT | 9.999 | 9.999 | 4.999 | 2.999 | 1.999 |
| BNBUSDT | 9.999 | 9.999 | 4.999 | 2.999 | 1.999 |
| XRPUSDT | 9.999 | 9.999 | 4.999 | 2.999 | 1.999 |

Cobertura (iguais para os 5 símbolos, por intervalo):

| Intervalo | Candles | Primeiro candle | Último candle |
|---|---:|---|---|
| 5m | 9.999 | 2026-11-08 | 2026-12-13 |
| 15m | 9.999 | 2026-08-31 | 2026-12-13 |
| 1h | 4.999 | 2026-05-19 | 2026-12-13 |
| 4h | 2.999 | 2025-07-31 | 2026-12-13 |
| 1d | 1.999 | 2021-06-23 | 2026-12-12 |

O alvo era o "maior histórico confiável": 1d chega a 5,5 anos (o limite
de 2.000 candles foi o teto definido, não o fim do histórico — a Binance
tem 1d mais antigo; ampliar o teto é trivial via `--max-candles`).
Os 5m/15m/1h/4h atingiram o teto definido (10.000/10.000/5.000/3.000).

## 2. Validação dos dados (todos os 25 datasets)

| Verificação | Resultado |
|---|---|
| Gaps (continuidade) | **0 em todos** — séries contínuas, sem candles ausentes |
| Rejeitados (integridade: preços > 0, `high ≥ max(open,close)`, `low ≤ min(open,close)`, `open_time` alinhado, `close_time = open_time + passo − 1`) | **0 em todos** |
| Duplicados (`open_time` repetido) | **0 em todos** |
| Candles incompletos excluídos (em formação, `close_time ≥ agora`) | **1 por dataset** (o candle corrente, excluído por desenho) |
| Candle com `close_time` no futuro | **0** — nenhum vazamento futuro |
| Origem | `source="real_binance"` no `manifest.json` por dataset |

Metadados por dataset em `datasets/manifest.json`: `source`, `symbol`,
`interval`, `retrieved_at`, `rows`, `gaps`, `duplicates`, `rejected`,
`incomplete_excluded`, `first/last_open_time` (+ ISO), `base_url`,
`server_time_ms`. Os CSVs têm as colunas da Binance
(`open_time, open, high, low, close, volume, close_time, quote_volume,
trades, taker_buy_base, taker_buy_quote`).

Sanidade cruzada (fechos do CSV vs. arena): SOL 1d vai de 30,84 a 57,11
USDT (B&H direto +85,20%; na arena +82,81% — a diferença é a execução
no fecho seguinte + custos, como desenhado). BTC 1d: 33.678,07 →
47.625,38 (máx. 124.658,54; mín. 15.781,29). BTC 1h (mai–dez/2026):
77.233,69 → 47.883,74 — o período recente é de queda forte, o que
explica os resultados OOS da validação (ver `VALIDATION_05_2.md`).

## 3. Arena com dados reais vs. sintéticos (série completa, descritivo)

Motor v2 (`lab/costs`), custos padrão 0,16% por perna, sem teto de
volume (ver `VALIDATION_05_2.md` §2 sobre o teto), capital 10.000 USDT.
**Estes números são de série completa (in-sample) e descritivos — não
são evidência de vantagem.** A decisão estatística está no OOS do
segmento de teste, em `VALIDATION_05_2.md`.

### 3.1 Dados reais — 1h (mai–dez/2026, mercado em queda)

Retorno líquido total por estratégia:

| Estratégia | BTCUSDT | ETHUSDT | SOLUSDT | BNBUSDT | XRPUSDT |
|---|---:|---:|---:|---:|---:|
| buy_and_hold | −38,05% | −30,82% | −32,84% | −29,97% | −43,42% |
| tendência (SMA 10/30) | −57,78% | −49,96% | −56,12% | −55,03% | −51,14% |
| reversão à média | −62,08% | −56,65% | −58,75% | −66,32% | −72,57% |
| rompimento (Donchian 20) | −17,67% | +8,21% | −12,09% | −18,01% | −12,66% |
| momentum (20) | −57,39% | −50,34% | −43,49% | −51,60% | −48,41% |
| volatilidade | −68,89% | −64,16% | −78,52% | −69,58% | −73,03% |
| volume | −65,89% | −37,07% | −44,75% | −50,24% | −67,47% |
| combinada (2 de 3) | −43,36% | −23,47% | −23,96% | −38,52% | −28,47% |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% |

Custos totais (ex.: tendência BTC 1h: 5.751,71 USDT em 272 trades;
volatilidade SOL 1h: 4.995,35 USDT em 242 trades). Em 1h, o caixa
(0,00%) supera **todas** as estratégias ativas nos 5 símbolos — e as
estratégias de maior giro são as que mais pagam e mais perdem.

### 3.2 Dados reais — 1d (jun/2021–dez/2026, 5,5 anos)

| Estratégia | BTCUSDT | ETHUSDT | SOLUSDT | BNBUSDT | XRPUSDT |
|---|---:|---:|---:|---:|---:|
| buy_and_hold | +36,96% | −26,93% | +82,81% | +45,27% | +15,16% |
| tendência (SMA 10/30) | −13,62% | +58,42% | +4.125,68% | +7,08% | +226,25% |
| reversão à média | −51,88% | −62,09% | −81,69% | −48,68% | −56,95% |
| rompimento (Donchian 20) | +102,53% | +120,54% | +1.238,58% | +224,31% | +60,94% |
| momentum (20) | +14,07% | −15,10% | +1.536,47% | +67,68% | +116,90% |
| volatilidade | +17,38% | −4,98% | −26,17% | −33,69% | −68,14% |
| volume | +77,11% | +281,87% | −8,02% | +5,75% | +112,11% |
| combinada (2 de 3) | +51,14% | +27,32% | +2.204,48% | +184,89% | +108,31% |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00% |

**Leitura obrigatória:** estes retornos de 1d são in-sample e dominados
pelo bull market 2021–2025 com reinvestimento total (ex.: SOL foi de
30,84 a 261,97 e depois a 9,64 — uma estratégia de tendência que evita
a queda e recompõe no repique compõe retornos extremos; os custos
acompanham: tendência SOL 1d pagou 71.671,09 USDT em 90 trades).
**Não são evidência de vantagem.** No segmento de teste final (últimos
400 dias, OOS), as mesmas estratégias perdem em quase todos os casos —
ver `VALIDATION_05_2.md`. A divergência 1h vs. 1d é, por si, um aviso:
o resultado depende do período, não da estratégia.

### 3.3 Dados sintéticos — Fase 05 (reprodução com custos v2)

| Estratégia | A-alta | B-regimes | C-queda |
|---|---:|---:|---:|
| buy_and_hold | +108,13% | +22,32% | −46,07% |
| tendência (SMA 10/30) | +29,10% | −16,31% | −15,06% |
| reversão à média | +16,85% | +38,03% | −28,88% |
| rompimento (Donchian 20) | +65,33% | −10,58% | −29,86% |
| momentum (20) | +58,69% | −9,74% | −20,72% |
| volatilidade | +50,81% | −10,88% | −27,84% |
| volume | +88,88% | +10,51% | −32,29% |
| combinada (2 de 3) | +74,29% | −10,51% | −21,51% |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% |

Pequenas diferenças face à Fase 05 (ex.: tendência A +29,10% vs.
+29,57%) devem-se ao spread de 0,01% por perna incluído na v2 — é o
efeito medido da unificação de custos, não erro.

## 4. Regras de uso dos datasets

- Todo uso deve citar `source` (`real_binance` ou `synthetic`) — nunca
  misturar sem etiquetar. `load_dataset()` devolve a origem do manifest;
  sem manifest, a origem é `"unknown"`, nunca assumida como real.
- O sinal executa sempre no período seguinte (regra da arena); nenhum
  candle em formação entra nos datasets.
- Reprodução: `cd lab/data && python3 binance_import.py` (mesmos
  parâmetros; o histórico cresce com o tempo — os números mudam com a
  data de recuperação, registada no manifest).

## 5. Pendências

- **Nenhuma pendência de aquisição.** Os 25 datasets foram obtidos.
- `api.binance.com` continua bloqueado (HTTP 451) nesta localização;
  o importador usa `data-api.binance.vision` (mesmo endpoint público).
  Se a localização mudar, testar `api.binance.com` de novo — o
  `--base-url` permite trocar sem tocar no código.
- Histórico 1d além de 2.000 candles: ampliar `--max-candles` se a
  validação precisar (a Binance tem 1d desde 2017 para BTCUSDT).
