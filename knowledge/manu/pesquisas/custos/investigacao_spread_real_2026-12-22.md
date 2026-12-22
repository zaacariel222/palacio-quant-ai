# Investigacao de Spread Real e Custo Efetivo de Execucao (22/12/2026)

- **Autora:** Manu (Analista de Inteligencia Externa)
- **Data/Hora:** 2026-12-22 08:28 BRT
- **Status de representatividade:** **AMOSTRA PILOTO INTRADAY** (terca-feira 22/12/2026, ~08:20-08:25 BRT; N = 6 a 13 por par; total de 183 observacoes validas). **Insuficiente** ainda para representar finais de semana, todos os horarios e regimes extremos de alta/baixa volatilidade.

## 1. Disponibilidade de Fontes Historicas Gratuitas de Spread Spot

| Fonte Publica Testada | HTTP | BookTicker/Depth Spot Historico? | Evidencia Verificada |
|---|---:|---|---|
| Binance Public Data (data.binance.vision — spot/daily) | 200 | **Nao** | HEAD em spot/daily/bookTicker/BTCUSDT retornou HTTP 404; listagem S3 oficial confirma apenas aggTrades, klines e trades. |
| Binance Public Data (data.binance.vision — futures/um/daily) | 200 | **Nao** | Nao substitui spot nem cobre pares BRL (inexistentes em futuros USD-M). bookTicker recente em futures/um tambem retornou HTTP 404. |
| Bybit Public Historical Data (public.bybit.com/spot/) | 200 | **Nao** | Arquivo historico spot congelado em dez/2022; apenas trades, sem orderbook/quotes. Pares BTCBRL e ETHBRL nao suportados na Bybit spot. |
| APIs REST publicas de Orderbook ao vivo (Binance data-api, OKX, Bybit, Mercado Bitcoin, Foxbit) | 200 | **Nao** | Permitem coleta longitudinal passiva gratuita na VPS KVM 2 ja contratada (custo incremental R$ 0,00). |

## 2. Separacao: Spread Anunciado vs. Spread Observado vs. Custo Efetivo de Execucao

- **Spread anunciado:** Nenhuma das 5 corretoras anuncia spread fixo no livro spot (livro de ofertas aberto). Servicos Convert/Instant possuem spread embutido nao tabelado publicamente.
- **Spread observado (topo do livro):** (best_ask - best_bid) / mid * 10000 em bps.
- **Custo efetivo de execucao (taker, 1 lado):** (impacto_VWAP_no_livro_top20) + taxa_taker_oficial em bps (para ida-e-volta: compra + venda + 2 * taxa_taker).

## 3. Estatisticas da Amostra Piloto (Spread Observado no Topo do Livro — em bps)

| Corretora | Par | N | Media | Mediana | P90 | P95 | P99 | Taxa Taker (bps) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Binance | BTC/BRL | 13 | 0.5334 | 0.3486 | 0.9143 | 1.4100 | 1.9863 | 10.0 |
| Binance | BTC/USDT | 13 | 0.0022 | 0.0022 | 0.0022 | 0.0022 | 0.0022 | 10.0 |
| Binance | ETH/BRL | 12 | 5.6455 | 5.7556 | 6.8412 | 7.7036 | 8.5314 | 10.0 |
| Binance | ETH/USDT | 13 | 0.0677 | 0.0677 | 0.0678 | 0.0678 | 0.0678 | 10.0 |
| Bybit | BTC/USDT | 12 | 0.0219 | 0.0220 | 0.0220 | 0.0220 | 0.0220 | 10.0 |
| Bybit | ETH/USDT | 12 | 0.0677 | 0.0677 | 0.0677 | 0.0677 | 0.0677 | 10.0 |
| Foxbit | BTC/BRL | 12 | 0.9751 | 0.0387 | 2.1348 | 3.0421 | 3.8951 | 50.0 |
| Foxbit | BTC/USDT | 12 | 34.9251 | 35.4081 | 37.4782 | 37.7463 | 37.9393 | 50.0 |
| Foxbit | ETH/BRL | 12 | 0.5273 | 0.1791 | 1.4096 | 1.5404 | 1.6448 | 50.0 |
| Foxbit | ETH/USDT | 12 | 32.1553 | 31.7305 | 34.8480 | 35.0124 | 35.1452 | 50.0 |
| Mercado Bitcoin | BTC/BRL | 6 | 36.8592 | 36.9482 | 43.9716 | 44.9245 | 45.6868 | 70.0 |
| Mercado Bitcoin | ETH/BRL | 6 | 3.1724 | 2.3795 | 5.9477 | 6.5423 | 7.0180 | 70.0 |
| OKX | BTC/BRL | 12 | 5.8451 | 5.3870 | 8.1749 | 8.1749 | 8.1749 | 40.0 |
| OKX | BTC/USDT | 12 | 0.0219 | 0.0219 | 0.0220 | 0.0220 | 0.0220 | 40.0 |
| OKX | ETH/BRL | 12 | 21.6230 | 17.2210 | 39.6277 | 41.7885 | 42.0492 | 40.0 |
| OKX | ETH/USDT | 12 | 0.0677 | 0.0677 | 0.0678 | 0.0678 | 0.0678 | 40.0 |

## 4. Custo Efetivo de Execucao Taker (Mediana — Livro Top-20 + Taxa Taker Oficial, em bps)

| Corretora | Par | Ordem Menor (1 lado / Ida-Volta) | Ordem Maior (1 lado / Ida-Volta) |
|---|---|---|---|
| Binance | BTC/BRL | BRL 100: 10.17 / 20.35 bps | BRL 500: 10.46 / 20.92 bps |
| Binance | BTC/USDT | USDT 100: 10.00 / 20.00 bps | USDT 1.000: 10.00 / 20.00 bps |
| Binance | ETH/BRL | BRL 100: 12.88 / 25.76 bps | BRL 500: 13.19 / 26.39 bps |
| Binance | ETH/USDT | USDT 100: 10.03 / 20.07 bps | USDT 1.000: 10.03 / 20.07 bps |
| Bybit | BTC/USDT | USDT 100: 10.01 / 20.02 bps | USDT 1.000: 10.01 / 20.02 bps |
| Bybit | ETH/USDT | USDT 100: 10.03 / 20.07 bps | USDT 1.000: 10.03 / 20.07 bps |
| Foxbit | BTC/BRL | BRL 100: 50.79 / 101.59 bps | BRL 500: 51.19 / 102.38 bps |
| Foxbit | BTC/USDT | USDT 100: 68.95 / 137.91 bps | USDT 1.000: 68.97 / 137.95 bps |
| Foxbit | ETH/BRL | BRL 100: 50.40 / 100.80 bps | BRL 500: 51.14 / 102.28 bps |
| Foxbit | ETH/USDT | USDT 100: 65.88 / 131.76 bps | USDT 1.000: 65.88 / 131.76 bps |
| Mercado Bitcoin | BTC/BRL | BRL 100: 88.47 / 176.95 bps | BRL 500: 88.47 / 176.95 bps |
| Mercado Bitcoin | ETH/BRL | BRL 100: 83.65 / 167.29 bps | BRL 500: 92.36 / 184.71 bps |
| OKX | BTC/BRL | BRL 100: 42.69 / 85.39 bps | BRL 500: 44.09 / 88.17 bps |
| OKX | BTC/USDT | USDT 100: 40.01 / 80.02 bps | USDT 1.000: 40.01 / 80.02 bps |
| OKX | ETH/BRL | BRL 100: 48.79 / 97.58 bps | BRL 500: 48.79 / 97.58 bps |
| OKX | ETH/USDT | USDT 100: 40.03 / 80.07 bps | USDT 1.000: 40.07 / 80.15 bps |

## 5. Regimes de Volatilidade (14 dias de Klines 1h gratuitos — Binance)

Os klines 1h (336 horas) nao medem spread bid/ask, mas permitem estratificar dias uteis vs. fins de semana e regimes de alta (>= P90) vs. baixa (<= P25) volatilidade:

| Par | Dia Util Mediana (bps/h) | Fim de Semana Mediana (bps/h) | Limiar Baixa Vol P25 (bps/h) | Limiar Alta Vol P90 (bps/h) |
|---|---:|---:|---:|---:|
| ETHUSDT | 93.8 | 60.2 | 61.7 | 200.7 |
| BTCUSDT | 92.0 | 60.8 | 62.5 | 183.0 |
| BTCBRL | 94.6 | 58.1 | 60.7 | 175.6 |
| ETHBRL | 92.7 | 53.5 | 53.8 | 186.7 |

## 6. Proximo Passo para Amostra Representativa (Sem Custo Adicional)
- Executar coletor passivo leve (1 snapshot a cada 5 min por 14 dias = 4.032 observacoes/par) dentro da **VPS Hostinger KVM 2 ja contratada** (custo incremental **R$ 0,00**), sem criar nova rotina duplicada e somente apos autorizacao do fundador.
- Limitacoes observadas nesta sessao: Mercado Bitcoin teve N=6 (endpoint bloqueia o IP do box via Cloudflare e atingiu a cota de chamadas HTTP da sessao); Bybit nao suporta BTC/BRL nem ETH/BRL em spot.
