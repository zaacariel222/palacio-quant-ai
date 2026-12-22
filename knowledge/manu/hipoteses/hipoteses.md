# Palácio Quant AI — Hipóteses de Manu

Atualizado em 2026-12-22T03:01:49Z. Condições fixadas na formalização; não alterar retrospectivamente.

## Resumo do Histórico de Hipóteses

| Status | Quantidade |
|---|---|
| EM ABERTO | 4 |
| CONFIRMADA | 0 |
| REJEITADA | 0 |
| INCONCLUSIVA | 0 |
| NÃO VERIFICÁVEL | 0 |
| **Total** | **4** |

## Hipóteses Abertas

| ID | Criação (UTC) | Prazo (UTC) | Confirmação | Rejeição | Resultado |
|---|---|---|---|---|---|
| H-20261221-01 | 2026-12-22T02:37:00Z | 2026-12-26T05:00:00Z | O fluxo líquido diário dos ETFs spot de BTC (DefiLlama/Farside, total do dia em USD) é estritamente maior que +US$ 50 milhões em CADA um dos pregões 22/12, 23/12 e 24/12/2026. | O fluxo líquido diário dos ETFs spot de BTC é estritamente menor que -US$ 100 milhões (saída acima de US$ 100M) em pelo menos um dos pregões 22/12, 23/12 ou 24/12/2026. Se rejeição e confirmação ocorrerem na mesma janela, prevalece a REJEIÇÃO. | EM ABERTO |
| H-20261221-02 | 2026-12-22T02:37:00Z | 2026-12-23T21:54:00Z | Uma série pública e gratuita de reservas de BTC em corretoras, consultável sem login, mostra saldo total de BTC em corretoras no fim da janela (23/12/2026 21:54 UTC ou última leitura até esse horário) estritamente menor que o saldo da mesma série em 21/12/2026 21:54 UTC, E o Whale Alert não registrou na janela nenhuma transferência de carteira desconhecida para corretora identificada igual ou superior a 4.000 BTC. | O saldo total de BTC em corretoras na mesma série ao fim da janela é maior ou igual ao saldo em 21/12/2026 21:54 UTC, OU o Whale Alert registrou na janela transferência de carteira desconhecida para corretora identificada igual ou superior a 4.000 BTC ('transferência reversa de grande porte' do critério original, quantificada em 4.000 BTC, o tamanho do saque original). | EM ABERTO |
| H-20261221-03 | 2026-12-22T02:37:00Z | 2026-12-23T03:00:00Z | TODAS: (a) leilão de 20 anos de 22/12/2026 fraco (high yield > when-issued); (b) fechamento do US 10Y em 22/12/2026 estritamente acima de 5,05%; (c) mínima do BTC/USD em 22/12/2026 (dia BRT, velas de 5 min Kraken XBTUSD) estritamente abaixo de US$ 44.500. | Leilão de 20 anos de 22/12/2026 fraco (high yield > when-issued) E pelo menos uma falha: fechamento do US 10Y em 22/12 <= 5,05% OU mínima do BTC/USD em 22/12 (dia BRT, Kraken) >= US$ 44.500. | EM ABERTO |
| H-20261221-04 | 2026-12-22T02:37:00Z | 2027-01-05T10:00:00Z | Existe backtest fora da amostra documentado no repositório do Palácio Quant AI, em períodos de baixa liquidez (feriados), comparando a versão com detecção separada de mudança de regime vs. deriva de ruído com a versão de referência, e a taxa de falsos sinais da versão com detecção separada é estritamente menor que a da referência. | O mesmo backtest documentado mostra taxa de falsos sinais da versão com detecção separada maior ou igual à da versão de referência. | EM ABERTO |

## Evidências e Registro de Fontes

### H-20261221-01

- Fluxo líquido diário de ETFs spot de BTC em 21/12: +$9,7M (após +$12,6M em 18/12); saldo de 5 sessões: -$599,5M (DefiLlama/Farside), conforme relatório de 21/12. — https://defillama.com/etfs
- ETFs de Ethereum voltam a fluxo positivo após sequência de 11 semanas de saída (21/12). — https://cryptogazette.com/ethereum-etfs-turn-positive-after-record-11-week-outflow-streak-december-21/
- Casos não cobertos: Se nenhuma condição ocorrer até o prazo: INCONCLUSIVA. Se faltar o dado de algum pregão até o prazo: NÃO VERIFICÁVEL (dado indisponível). Dias sem pregão não contam.
- Nota de formalização: Apenas explicita critérios já publicados; limiares +50M e -100M inalterados. 'Em cada um dos 3 pregões' decorre de 'acima de +$50M/dia nos próximos 3 pregões'.

### H-20261221-02

- Whale Alert: 4.000 BTC (US$ 179,56M) da Kraken para carteira desconhecida às 21/12 18:54 BRT (21:54 UTC). — https://x.com/whale_alert/status/2135131875244904687
- Whale Alert: cunhagem de 250M USDC (US$ 249,93M) na USDC Treasury às 21/12 18:24 BRT (21:24 UTC). — https://x.com/whale_alert/status/2135124253104103525
- Casos não cobertos: Se nenhuma série pública gratuita de reservas estiver acessível ou o valor de 21/12 21:54 UTC não puder ser recuperado: NÃO VERIFICÁVEL (dado indisponível); não substituir a métrica depois do fato.
- Nota de formalização: O critério original não quantificava 'grande porte' nem fixava fonte de saldo de corretoras; a formalização fixa 4.000 BTC e exige série pública gratuita. Limitação: baseline de reservas não foi registrado na criação.

#### Fonte Complementar Registrada Antes do Resultado Final (definida após a criação da hipótese)

> **Nota de auditoria:** Hipótese original preservada integralmente. A fonte complementar abaixo foi definida **após a criação da hipótese** (`2026-12-22T02:37:00Z`) e registrada em `2026-12-22T03:01:49Z` (**~43 horas antes do prazo de avaliação** em `2026-12-23T21:54:00Z`), sem substituir reservas agregadas por fluxo líquido, volume, saldo de corretora única ou preço.

1. **Fonte escolhida:** Coin Metrics Community API — métrica `SplyExNtv` (*Exchange Supply, native units*), pública e gratuita, sem login e sem API key (`community: true`).
   - API testada (HTTP 200): https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=SplyExNtv&start_time=2026-12-18&end_time=2026-12-22
   - Catálogo v2: https://community-api.coinmetrics.io/v4/catalog-v2/asset-metrics?metrics=SplyExNtv
   - Documentação oficial: https://docs.coinmetrics.io/network-data/network-data-overview/exchange/exchange-supply
2. **Metodologia:** Soma de todas as unidades nativas de BTC mantidas em carteiras quentes (hot) e frias (cold) identificadas como controladas por corretoras ao final do intervalo diário UTC (`00:00:00Z` a `23:59:59.999999999Z`), convenção `beginning-of-interval` (`2026-12-21T00:00:00Z` = saldo no fechamento de `2026-12-21T23:59:59Z`). Série padrão (endereços atualmente conhecidos; `reviewable: true`, status `flash`).
3. **Cobertura de corretoras:** Agregado multi-corretora que inclui o universo de **21 corretoras nomeadas** na documentação oficial (Binance, Bitfinex, BitMEX, Bitstamp, Bittrex, Bybit, Coinbase, Crypto.com, Deribit, Gate.io, Gemini, HitBTC, Huobi, Korbit, **Kraken**, KuCoin, MEXC, NBX, OKX, Poloniex e SwissBorg) mais endereços adicionais sinalizados como controlados por corretoras mesmo com cobertura individual incompleta.
4. **Periodicidade:** Diária (`1d`, dias calendário UTC). Granularidade horária (`1h`) não é suportada (HTTP 400).
5. **Horário exato da observação e referência inicial congelada:**
   - Consulta ao vivo: `2026-12-22T02:58:45Z` (`21/12/2026 23:58:45 BRT`).
   - Referência inicial (`time = 2026-12-21T00:00:00.000000000Z`, fechamento `2026-12-21T23:59:59Z`, 2h06m após o saque de 4.000 BTC em `21:54:00Z`): **`2.426.066,77712065 BTC`** (`status: "flash"`, `status-time: 2026-12-22T01:34:06.705473000Z`).
   - Contexto pré-evento (`2026-12-20`, fechamento `23:59:59Z`): `2.502.250,01608019 BTC`.
   - Comparação primária fixada previamente: fechamento diário `2026-12-23` (cobre integralmente as 48h até `21:54:00Z`) vs. baseline congelado `2026-12-21` (`2.426.066,77712065 BTC`), registrando também `2026-12-22`.
6. **Limitações:**
   - Granularidade diária (não horária/minuto): `2026-12-21` (fechamento `23:59:59Z`) ocorre 2h06m após o saque de `21:54:00Z` e `2026-12-23` ocorre 2h06m após o fim exato de 48h.
   - Subestimação estrutural: heurísticas de rotulagem podem não descobrir todos os endereços de corretoras.
   - Revisões retrospectivas (`flash` / não `point-in-time`): baseline e `status-time` congelados antes da leitura final.
   - **A ausência de alertas no X (`@whale_alert`) NÃO constitui prova de ausência de transferências:** o feed depende de rotulagem própria, limiares e publicação voluntária; funciona apenas como sinal positivo de refutação quando houver alerta confirmado >= 4.000 BTC.
   - Fonte complementar definida após a criação da hipótese.
7. **Disponibilidade do histórico inicial:** **DISPONÍVEL** em periodicidade diária UTC (série contínua de `2011-04-24` até `2026-12-21`, sem paywall e sem login).
- **Outras fontes testadas ao vivo e descartadas:** Glassnode (HTTP 401), CryptoQuant (API 401 / Web 403 Cloudflare), CoinGlass (API `code 30001` sem chave; web 200 apenas snapshot ao vivo de 15 corretoras sem série histórica timestamped), BGeometrics (HTTP 404 / requer chave), Bitbo (HTTP 404), Bitcoin Magazine Pro / LookIntoBitcoin (HTTP 404), DefiLlama `/protocols` (HTTP 200 mas TVL em USD por CEX, sem série agregada nativa de BTC).

### H-20261221-03

- Calendário: leilão do US Treasury de 20 anos (US$ 13B) em 22/12/2026 às 15:00 BRT (18:00 UTC), conforme relatório de 21/12. — https://helious.io/calendar
- US 10Y em 5,01% no fechamento de 21/12/2026 (Ansaar Desk), conforme relatório de 21/12. — https://www.ansaar.in/desk/macro
- BTC ~US$ 45,5 mil em 21/12 23:35 BRT; auditoria de 22/12 02:50 UTC confirmou a faixa (velas de 5 min Kraken/Coinbase). — https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=5
- Casos não cobertos: Se o leilão NÃO for fraco (high yield <= when-issued): ANTECEDENTE NÃO OCORREU (nem confirmação nem rejeição). Se for impossível classificar o leilão: NÃO VERIFICÁVEL.
- Nota de formalização: Limiares originais (10Y > 5,05%; BTC < 44.500) mantidos. 'Leilão fraco' não tinha definição publicada; adotada a definição padrão de cauda. Referência de preço do BTC não mudou porque a auditoria confirmou o valor.

### H-20261221-04

- Building AI Agents for Nonstationary Environments in Finance and Beyond (arXiv:2612.30728, 18/12/2026): separar detecção de mudança de regime de deriva de ruído. — https://arxiv.org/abs/2612.30728
- TradingTeam: Programmatic Multi-Agent Orchestration for Financial Decision Making (arXiv:2612.23566, 15/12/2026). — https://arxiv.org/abs/2612.23566
- Casos não cobertos: Se não houver backtest documentado até o prazo de revisão, permanece EM ABERTO (não avaliada). Depende de experimento interno; Manu não altera produção.
- Nota de formalização: Prazo de revisão fixado em 05/01/2027 07:00 BRT porque não havia prazo original.

## Encerradas

Nenhuma.
