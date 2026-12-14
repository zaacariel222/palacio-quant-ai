# Quant Research Lab — Fase 05.2

Laboratório de pesquisa independente do **Palácio Quant AI** (Palácio Digital),
na branch `muse/quant-research-lab`. Todo o conteúdo aqui é **pesquisa e
simulação**: sem credenciais financeiras, sem ordens reais, sem dinheiro real
e sem promessa de rentabilidade.

> **Nota de publicação (13/12/2026):** esta fase é publicada em `lab-05-2/`
> para preservar o `lab/` paralelo já existente na branch (commit c3bd80c),
> evitando colisões de namespace (`data.py`×`data/`, `audit.py`×`audit/`,
> `specialists.py`×`specialists/`). Referências internas a `lab/` nos
> documentos da fase correspondem a esta pasta, `lab-05-2/`.

**Resultado central da fase:** nenhuma estratégia testada demonstrou vantagem
estatística após custos — também com dados reais da Binance Spot
(Holm-Bonferroni: 0 rejeições em 117 testes). A arena continua sem vencedor.
Detalhes e estados por módulo em [`../READINESS_05_2.md`](../READINESS_05_2.md).

## Mapa dos módulos

| Diretório | Conteúdo | Testes |
|---|---|---|
| `audit/` | Matriz completa dos 24 agentes (`AGENT_MATRIX_05_2.md`) | — |
| `specialists/` | 8 especialistas de pesquisa (SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME, VALIDATOR, COST, JUDGE), registro experimental próprio 25–32 | 54 |
| `wait/` | Diagnóstico dos motivos de WAIT e contrafactuais só em simulação | 19 |
| `costs/` | Modelo de custos unificado com reconciliação PnL = variação patrimonial | 14 |
| `collective/` | Scorecard por regime com incerteza e poder estatístico | 25 |
| `validation/` | Walk-forward, Monte Carlo, bootstrap em blocos, sensibilidade, estresse e múltiplas comparações | 17 |
| `data/` | Importador público de candles Binance Spot (sem chave) e hashes dos datasets | 10 |
| `coverage/` | Full Coverage Engine: manifesto, ledger append-only, retomada e idempotência (provado sobre 100 documentos sintéticos) | 7 |
| `continuous/` | Protótipo de funcionamento contínuo experimental | 10 |
| `memory/` | Protótipo de memória permanente experimental | 10 |
| `demo/` | Ambiente demonstrativo | 7 |
| `infra/` | Arquitetura de exemplo para VPS (nada contratado ou implantado; backup local testado) | — |

Total re-verificado em 13/12/2026: **204 testes, 0 falhas** (inclui os 31 da
Quant Arena da Fase 05, em `../quant-arena/`).

## Como rodar os testes

Em cada diretório de módulo:

```bash
python3 -m unittest discover -p "test_*.py"
```

Os testes não usam rede nem credenciais.

## Dados

Os datasets são candles públicos Binance Spot (BTCUSDT, ETHUSDT, SOLUSDT,
BNBUSDT, XRPUSDT × 5m/15m/1h/4h/1d), obtidos por `data/binance_import.py`
sem chave de API, a partir de `https://data-api.binance.vision`.
Os 25 CSVs brutos são publicados junto, por decisão do proprietário em
13/12/2026, em `data/datasets/`.

Origem e hashes:

- `data/datasets/manifest.json` — manifesto com origem (`source:
  real_binance`), símbolo, intervalo, `base_url`, horário de recuperação
  (`retrieved_at`), janela exata (`first_open_time`/`last_open_time`),
  linhas, gaps e duplicados de cada dataset.
- `data/DATASETS_SHA256.txt` — SHA-256 dos 25 CSVs e do `manifest.json`
  (26 entradas), para conferência byte a byte.

### Reprodução

Conferir os arquivos publicados:

```bash
cd lab-05-2/data
sha256sum -c DATASETS_SHA256.txt
```

Recoletar os dados públicos da Binance (sem chave) e conferir:

```bash
cd lab-05-2/data
python3 binance_import.py \
  --symbols BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT \
  --intervals 5m 15m 1h 4h 1d \
  --base-url https://data-api.binance.vision
sha256sum -c DATASETS_SHA256.txt
```

A janela exata analisada é a do `manifest.json` publicado. Uma recoleta
posterior pode divergir se houver candles novos ou revisão histórica da
Binance — é exatamente essa divergência que os hashes detectam.
Ver `data/DATA_ACQUISITION.md`.

## Limites honestos

- Análise dos agentes oficiais foi estática (leitura via API); desempenho ao
  vivo e IA conectada não foram verificados (IA ao vivo verificada: 0).
- Custos não foram calibrados contra execução real.
- Especialistas, WAIT e scorecard ainda não foram validados com atas reais.
- Nada aqui está promovido ao sistema oficial; qualquer promoção exige
  decisão do responsável pelo backend.
