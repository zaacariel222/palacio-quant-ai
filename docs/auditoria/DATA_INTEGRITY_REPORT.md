> Cópia do relatório mantido no repositório do frontend (`research/DATA_INTEGRITY_REPORT.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Relatório de integridade dos dados (ETAPA 05)

Auditoria de rentabilidade — branch `research/profitability-audit`. Tudo em simulação; nenhum dado foi inventado.

## 1. Fonte e período

| Item | Valor |
|---|---|
| Fonte | API pública `https://data-api.binance.vision/api/v3/klines` (sem chave, a mesma usada pelo frontend e pelo backend) |
| Ativos | BTCUSDT e ETHUSDT, candles de 1 hora, horário UTC |
| Período baixado | 2021-12-11 04:00 → 2026-12-11 23:00 UTC (500 candles de aquecimento antes de 2022-01-01) |
| Candles | 43.843 por ativo |
| Reprodutibilidade | `research/fetch-binance.mjs` baixa de novo; `research/data/MANIFEST.json` guarda o SHA-256 de cada arquivo; `research/run.ts` recusa rodar se o hash não conferir |

Os CSV não vão para o GitHub (`.gitignore`): são grandes e qualquer pessoa os recria com o script. O hash prova que a análise usou exatamente esses dados.

## 2. Verificações e resultados

| Verificação | BTCUSDT | ETHUSDT | Consequência |
|---|---|---|---|
| Candles duplicados | 0 | 0 | — |
| Fora de ordem | 0 | 0 | — |
| Lacunas | 1 (falta o candle de 2023-03-24 13:00 UTC) | 1 (mesmo horário) | Falha real da Binance naquele dia, não erro de download. Ver seção 3 |
| OHLC incoerente (máxima < abertura/fechamento, mínima > abertura/fechamento, valores ≤ 0) | 0 | 0 | — |
| Candles não fechados | 0 | 0 | O último candle baixado já estava fechado |
| Volume zero | 1 | 1 | Candle sem negociação; não altera preços |
| Fuso horário | UTC em milissegundos (padrão da Binance) | idem | Datas dos relatórios em UTC |
| Precisão decimal | Preços em texto convertidos para `number` de 64 bits (≈15 dígitos) | idem | Suficiente para preços de 2 a 6 casas; nenhum arredondamento adicional |

## 3. Consequência da lacuna de 2023-03-24 no código

A lacuna é um dado verdadeiro, mas o modo de os sistemas reagirem a ela é um **defeito de implementação**:

- **Frontend (modo local):** o SENTINEL (`src/lib/agents/pipeline.ts`, linhas 240–245) conta lacunas em **toda a janela de 499 candles**. Enquanto a lacuna estiver dentro da janela (≈ 499 horas, cerca de 21 dias), o SENTINEL fica em alerta e `decide()` devolve **HALT antes de olhar a posição**. Resultado: nesse período nenhuma compra acontece e **nenhum encerramento por decisão** acontece; só o stop/alvo automático pode tirar uma posição aberta. O efeito medido está em `LOSS_INVESTIGATION.md`.
- **Backend (modo regras):** o SENTINEL (`orchestrator/analysts.py`, `find_gaps` nos últimos 200 candles) vira objeção por ≈ 200 horas. Isso só bloqueia compras; encerramentos continuam possíveis. Comportamento mais seguro que o do frontend.

## 4. Antecipação de dados futuros (lookahead)

| Ponto verificado | Situação |
|---|---|
| Replay do frontend | Decisão no fechamento do candle `i` usando só candles até `i`; ordem executada ao preço de fechamento de `i` com taxa e deslizamento; stop e alvo avaliados a partir do candle `i+1` (máxima/mínima). Se os dois forem tocados no mesmo candle, conta o stop (hipótese pessimista). Se o candle abrir além do stop, a saída é pela abertura. |
| Replay do backend | Mesmas regras; janela de 300 candles fechados (o serviço real pode incluir o candle em formação; o replay usa só fechados). |
| `backtest.ts` (CHRONOS do frontend) | Sinal em `i`, execução na abertura de `i+1`: sem antecipação. |
| `splitSample` 70/30 do CHRONOS | É feito sobre a mesma janela de 499 candles a cada sessão, então a "parte fora da amostra" é reaproveitada em sessões seguintes. Não antecipa o futuro, mas o rótulo "fora da amostra" é enganoso ao longo do tempo. |
| Modo demonstração do frontend | Usa `demoCandles` (passeio aleatório sintético com semente). **Qualquer lucro ou prejuízo obtido em demonstração é fictício** e não pode ser usado como evidência. |

## 5. Erros de cálculo de retorno verificados

- `submitMarketOrder` (frontend) e `SimulatedBroker._project` (backend) aplicam deslizamento contra o operador nos dois lados e cobram taxa sobre o valor executado; os replays separam **resultado bruto**, **deslizamento** e **taxas**, e a soma confere com a variação do patrimônio.
- O custo médio do backend inclui a taxa de compra; por isso o stop de 3% e o alvo de 6% são medidos sobre o custo com taxa (documentado no código).
- No frontend, o valor permitido pelo CAPITAL é lido de um texto formatado (`"1.000,00 USDT"`) e convertido de volta para número em `decide()`. Funciona, mas é frágil (depende do formato pt-BR). Registrado como risco de implementação, sem efeito medido nos dados auditados.

## 6. Limitações declaradas

- **FLOW** depende do livro de ofertas, que não tem histórico público gratuito: no replay ele fica "sem dados" em todas as sessões.
- **Viés de sobrevivência:** só BTC e ETH, que sobreviveram e são os maiores ativos; resultados não valem para ativos menores.
- Notícias, sentimento, on-chain e macro não têm histórico gravado nos sistemas: os agentes dessas fontes não podem ser avaliados historicamente.
- O histórico real do modo local fica no `localStorage` do navegador do usuário e **não está disponível** para esta auditoria. O replay reproduz o código atual sobre dados reais; não reconstrói operações passadas do usuário.
