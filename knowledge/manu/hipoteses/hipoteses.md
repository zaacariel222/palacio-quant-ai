# Palácio Quant AI — Hipóteses de Manu

Atualizado em 2026-12-22T02:50:00Z. Condições fixadas na formalização; não alterar retrospectivamente.

| ID | Criação (UTC) | Prazo (UTC) | Confirmação | Rejeição | Resultado |
|---|---|---|---|---|---|
| H-20261221-01 | 2026-12-22T02:37:00Z | 2026-12-26T05:00:00Z | O fluxo líquido diário dos ETFs spot de BTC (DefiLlama/Farside, total do dia em USD) é estritamente maior que +US$ 50 milhões em CADA um dos pregões 22/12, 23/12 e 24/12/2026. | O fluxo líquido diário dos ETFs spot de BTC é estritamente menor que -US$ 100 milhões (saída acima de US$ 100M) em pelo menos um dos pregões 22/12, 23/12 ou 24/12/2026. Se rejeição e confirmação ocorrerem na mesma janela, prevalece a REJEIÇÃO. | EM ABERTO |
| H-20261221-02 | 2026-12-22T02:37:00Z | 2026-12-23T21:54:00Z | Uma série pública e gratuita de reservas de BTC em corretoras, consultável sem login, mostra saldo total de BTC em corretoras no fim da janela (23/12/2026 21:54 UTC ou última leitura até esse horário) estritamente menor que o saldo da mesma série em 21/12/2026 21:54 UTC, E o Whale Alert não registrou na janela nenhuma transferência de carteira desconhecida para corretora identificada igual ou superior a 4.000 BTC. | O saldo total de BTC em corretoras na mesma série ao fim da janela é maior ou igual ao saldo em 21/12/2026 21:54 UTC, OU o Whale Alert registrou na janela transferência de carteira desconhecida para corretora identificada igual ou superior a 4.000 BTC ('transferência reversa de grande porte' do critério original, quantificada em 4.000 BTC, o tamanho do saque original). | EM ABERTO |
| H-20261221-03 | 2026-12-22T02:37:00Z | 2026-12-23T03:00:00Z | TODAS: (a) leilão de 20 anos de 22/12/2026 fraco (high yield > when-issued); (b) fechamento do US 10Y em 22/12/2026 estritamente acima de 5,05%; (c) mínima do BTC/USD em 22/12/2026 (dia BRT, velas de 5 min Kraken XBTUSD) estritamente abaixo de US$ 44.500. | Leilão de 20 anos de 22/12/2026 fraco (high yield > when-issued) E pelo menos uma falha: fechamento do US 10Y em 22/12 <= 5,05% OU mínima do BTC/USD em 22/12 (dia BRT, Kraken) >= US$ 44.500. | EM ABERTO |
| H-20261221-04 | 2026-12-22T02:37:00Z | 2027-01-05T10:00:00Z | Existe backtest fora da amostra documentado no repositório do Palácio Quant AI, em períodos de baixa liquidez (feriados), comparando a versão com detecção separada de mudança de regime vs. deriva de ruído com a versão de referência, e a taxa de falsos sinais da versão com detecção separada é estritamente menor que a da referência. | O mesmo backtest documentado mostra taxa de falsos sinais da versão com detecção separada maior ou igual à da versão de referência. | EM ABERTO |

## Evidências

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
