# Custos reais de execução (HF-3): livro de ofertas público vs. premissas do simulador

Escopo: BTCUSDT e ETHUSDT, spot, Binance. Somente leitura de dados públicos; sem credenciais, ordens ou endpoints assinados. As medições descrevem **apenas custo de execução**; não foram usadas para testar estratégias nem para gerar sinais, e nenhuma série de preço foi guardada ou publicada (só estatísticas de custo em bps). Holdout `24t-HOLDOUT` não lido; klines usados só anteriores a 2026-12-16.

## Fontes e conferências

- Endpoints (documentação pública oficial, repositório `binance/binance-spot-api-docs`, arquivo `rest-api.md`, aberto em https://raw.githubusercontent.com/binance/binance-spot-api-docs/master/rest-api.md): `GET /api/v3/depth` (peso 5/25/50/250/500 para limite 1-100/101-500/501-1000/1001-5000/5001-7500; máximo 7500) e `GET /api/v3/ticker/bookTicker` (peso 2 por símbolo). 429 = limite excedido (recuar); 418 = banimento automático de IP (parar). Foi usado `limit=5000` (peso 250), em vez de 1000, porque 1000 níveis de BTC cobrem só dezenas de dólares e não alcançariam as faixas de 0,25% e 0,5%; o peso medido pelo cabeçalho foi 250 por chamada (limite da API: 6000/min); o coletor faz 2 chamadas a cada 2 min.
- Taxa: página oficial de tarifas (https://www.binance.com/en/fee/schedule, lida via ferramenta de leitura): usuário regular VIP 0 = **0,100% maker / 0,100% taker** (confirma a premissa de 0,10%/lado). Desconto BNB: a página mostra um rótulo promocional e uma coluna "0,095%" ambíguos; **o 0,075% (25% de desconto) do simulador NÃO foi confirmado** nesta leitura.
- Coleta: `research/homologacao/custos/coletar_livro.py` (só GET, hosts/caminhos/símbolos permitidos por lista, teto de tempo e de requisições, ≤ 1 req/s, backoff em 429, parada em 418). Execução em primeiro plano local, teto declarado de 2400 s: 20 snapshots por símbolo, intervalo 2 min, 40 requisições, nenhuma resposta 429/418, encerrou por tempo. Nenhum processo persistente, nada na VPS. Análise: `analisar_custos.py`; agregados em `dados/custos_execucao.json`; testes em `tests/test_custos_execucao.py` (sem rede).

## Medido (livro ao vivo, 2026-12-21, ~11:23 a 12:03 UTC, n = 20 por símbolo)

Definições: slippage "vs. meio" = preço médio da varredura vs. preço médio bid/ask (inclui meio spread; é o custo de cruzar o livro e é a comparação justa com a premissa de 5 bps/lado); "vs. toque" = vs. melhor preço do lado (impacto puro). Ordem a mercado a US$ X varrendo o livro.

| Métrica | BTCUSDT | ETHUSDT | Premissa |
|---|---|---|---|
| Spread (bps), mediana / máx. | 0,0022 / 0,0022 (1 tick) | 0,067 / 0,067 (1 tick) | não modelado (embutido nos 5 bps) |
| Profundidade até 0,05% (bid / ask), US$ | 1,51 mi / 1,32 mi | 1,08 mi / 0,63 mi | - |
| até 0,1% | 3,24 mi / 2,94 mi | 2,29 mi / 1,58 mi | - |
| até 0,25% | 8,00 mi / 7,54 mi | 5,00 mi / 4,12 mi | - |
| até 0,5% | 13,3 mi / 12,4 mi | 6,40 mi / 5,52 mi | - |

Slippage de market order, bps vs. meio, mediana (p95 entre as 20 amostras; amostra pequena, p95 é indicativo), compra e venda separadas.

| Ordem (US$) | BTC mediana (p95) compra | BTC venda | ETH mediana (p95) compra | ETH venda | Premissa/lado |
|---|---|---|---|---|---|
| 100 | 0,001 (0,001) | 0,001 | 0,033 (0,054) | 0,033 | 5,0 |
| 500 (posição típica: 5% de 10.000) | 0,001 (0,054) | 0,001 (0,001) | 0,033 (0,10) | 0,033 | 5,0 |
| 1.000 | 0,001 (0,17) | 0,001 | 0,033 (0,16) | 0,033 | 5,0 |
| 5.000 | 0,001 (0,55) | 0,001 | 0,033 (0,56) | 0,033 | 5,0 |
| 10.000 | 0,001 (0,66) | 0,001 | 0,033 (0,62) | 0,033 (0,035) | 5,0 |
| 50.000 | 0,044 (1,17) | 0,001 (0,59) | 0,156 (1,21) | 0,034 (0,71) | 5,0 |

Máximo observado em qualquer tamanho até US$ 50.000: cerca de 1,2 bps (0,012%), ou seja ~4 vezes abaixo da premissa. Todas as varreduras foram preenchidas por completo no livro baixado (±3% do preço). Obs.: os valores "vs. toque" medianos foram ~0; o custo mediano vem do meio spread.

### Variação por horário e dia (ao vivo)

Impossível medir com esta coleta: foram só ~40 minutos em duas horas UTC (11 e 12) de um único dia (segunda-feira). Em 11-12 UTC o spread e o slippage foram estáveis (mediana idêntica entre as horas). **Variação por horário/dia da semana ao vivo: NÃO MEDIDA.**

## Proxy histórico por horário, dia e regime (NÃO é spread observado)

Corwin-Schultz (2012) e Roll aplicados a klines horários públicos locais (2025-01-01 a 2026-12-15, 17.136 barras por ativo). Corwin-Schultz usa máximas/mínimas e confunde spread com volatilidade intrabarra: em ativos tão líquidos ele **superestima fortemente o nível** (aqui ~8 e ~14 bps contra 0,002 e 0,07 bps medidos ao vivo), então só é útil para o **padrão relativo** (quando o custo tende a ser maior), não para o valor. Roll na série inteira: BTC 7,0 bps, ETH 0 (covariância serial não negativa): também sem valor de nível.

| CS mediana (bps, proxy) | BTC | ETH |
|---|---|---|
| Geral | 8,4 | 13,8 |
| 00-06 UTC / 06-12 / 12-18 / 18-24 | 8,1 / 6,8 / 10,8 / 8,8 | 13,4 / 11,9 / 15,9 / 15,6 |
| Dias úteis / fim de semana | 10,2 / 6,0 | 16,3 / 10,0 |
| Regime de vol. mensal baixa / média / alta | 6,7 / 8,3 / 11,4 | 10,7 / 15,0 / 18,7 |

Leitura: o custo relativo sobe com a volatilidade (cerca de 1,7x de regime baixo a alto) e na janela 12-18 UTC (abertura dos EUA), e cai no fim de semana. Isso sugere, sem provar, que o slippage real é maior em estresse, mas a magnitude real em crise não foi medida. Esta é uma associação com volatilidade, não uma série de sinais.

## Conclusão

1. **O slippage de 0,05%/lado do simulador é conservador (pessimista) para ordens ≤ US$ 10.000 em BTC e ETH em condições normais**: o custo medido de cruzar o livro foi 0,001 a 0,2 bps (mediana ~0,001 BTC, ~0,03 ETH) e no máximo ~1,2 bps até US$ 50.000, ou seja 1 a 3 ordens de grandeza abaixo de 5 bps. Para o tamanho típico do projeto (US$ 500) a premissa superestima o custo em ~150x (mediana ETH) a ~5000x (BTC).
2. **Limites desta conclusão** (não verificado): (a) topo do livro de ~40 min num dia calmo, não estresse/crise/notícias; (b) o livro mede o preço no instante da consulta, não o que a ordem obteria após latência; o simulador executa na abertura da vela seguinte, e o salto entre sinal e execução (que os 5 bps podem estar cobrindo) não foi medido; (c) seleção adversa e ordens maiores que a profundidade visível; (d) as faixas p95 vêm de 20 amostras.
3. **Efeito no diagnóstico de rentabilidade** (aritmética sobre os números do diagnóstico, sem refazer simulação): o slippage simulado foi −202,64 (27,3% da perda de −743,51). Mesmo anulando-o por completo, o resultado seria −540,87; reduzindo também a taxa a 0,075% (desconto BNB, não confirmado), −439,6 aproximadamente. Como o resultado **bruto** já é −135,58 (antes de qualquer custo), nenhuma redução de custo transforma o sistema em lucrativo: o problema principal continua sendo a ausência de vantagem bruta, e a taxa (0,10%/lado, confirmada, 54,5% da perda) é o maior custo real.
4. **Hipótese HF-3** (custos de execução): fica **parcialmente refutada como explicação principal**: a taxa pesa, mas o slippage é superestimado no simulador; e custo menor não reverte o sinal negativo bruto. Recomendação: manter 0,05% como margem de estresse declarada (conservadora) em vez de tratá-la como medida, e se desejar realismo, parametrizar por regime (ex.: 1-2 bps normais, mais em alta volatilidade) somente após coleta mais longa e em estresse. Não ajustar o simulador com base apenas nesta medição.
