# Pré-registro M5 (commitado ANTES de qualquer execução da Missão 5)

Data: 2026-12-21. Branch `claude/m5-rentabilidade`. Complementa, sem alterar, `PRE_REGISTRO_BAIXA_FREQUENCIA.md` (congelado; este texto o herda). SIMULAÇÃO: sem dinheiro real, sem chamada paga, sem credencial, sem produção.
Nada foi calculado antes deste arquivo. Nenhum parâmetro será alterado depois de ver resultados; qualquer inexecutabilidade vira seção "Desvios" no relatório, sem apagar este texto.
**Todo o histórico (2019 → 2026-12-14) já foi consultado em fases anteriores. Nenhum período é usado como "validação independente". Os resultados são EXPLORATÓRIOS; só dados prospectivos (≥ 2026-12-16, ver `PROTOCOLO_PROSPECTIVO_CONGELADO.md`) podem confirmar.**

## 0. O que NÃO é rodado (reuso, ver `MATRIZ_HIPOTESES_GROK.md`)
M5-1 (TSMOM 30d com redução de exposição em crises) **está coberto por H-LF2** (`docs/homologacao/dados/baixa_frequencia.json`: +1 569,3%, queda −33,9%, REPROVADA no critério 2). Não é rodado de novo nem em variante de limiar. Regimes, reversão isolada, força relativa, rotação, caixa e redução de operações: reutilizados da matriz. Seu resultado entra no relatório por citação, e H-LF1/2/3 contam no N de testes.

## 1. Dados (idênticos ao pré-registro anterior)
* `PALACIO_DADOS_1D`: `BTCUSDT_1d.csv`, `ETHUSDT_1d.csv`, leitor `research/homologacao/baixa_frequencia/dados.py` (corte duro `open_time` ≤ 2026-12-14 00:00 UTC). O executor **deve falhar** se o SHA-256 das linhas ≤ corte diferir de: BTC `81152ff80d531f01c5ca301fe039601428cea173b96699a569828d82c21ec6fc`, ETH `ec41a1ae06bed8f460675c8919bd10e5459093d8d1e69a8da19fb354625ff726`.
* Campo de volume = coluna 6 do candle (volume em unidades do ativo-base).
* Nenhum dado ≥ 2026-12-16; sementes `24t-HOLDOUT` não usadas.

## 2. Execução, capital e custos (comuns, iguais ao pré-registro anterior)
Sinal no fechamento do dia d; ordem na abertura de d+1 (nunca no candle do sinal). Spot, sem alavancagem, sem venda a descoberto; US$ 10.000 em dois bolsos independentes 50/50 BTC/ETH; encerramento final com custo de saída; mesmo motor (`bf_motor.simular`, importado). Janela das hipóteses M5-2 e M5-3: do dia 30 (primeiro com 30 retornos) = 2019-01-31 até 2026-12-14, a mesma de H-LF1/2/3 (comparabilidade).
Cenários de custo por lado: `baixo` 0,075%+0,02%; `oficial` 0,10%+0,05%; `elevado` 0,10%+0,10%; `estresse` 0,15%+0,20%. Taxa = observada (tabela pública); slippage = **estimado** (premissa, não medido); spread não somado (embutido no slippage).

## 3. Hipóteses (parâmetros únicos, sem varredura)

### M5-2: momentum ponderado por volume
Por bolso: `r_i = close[i]/close[i-1] − 1`. `VWM30[d] = Σ_{i=d−29..d} r_i·vol_i / Σ_{i=d−29..d} vol_i`. Se `VWM30[d] > 0` → 100% do bolso comprado; senão → caixa. Parâmetro único: 30 dias (o mesmo de H-LF1). Sem histerese, sem banda. Pergunta: ponderar o retorno pelo volume do dia (dias com mais participação pesam mais) melhora o TSMOM puro? (Antecedente declarado: a família `volume` da Fase 06, formulação diferente, foi rejeitada: probabilidade a priori baixa.)

### M5-3: combinação de dois sinais de famílias opostas (tendência + reversão de curto prazo)
Por bolso: `s_mom = 1[close[d]/close[d−30] − 1 > 0]`; `s_rev = 1[close[d]/close[d−5] − 1 < 0]`. Posição-alvo do bolso = `0,5·s_mom + 0,5·s_rev` ∈ {0; 0,5; 1}, sem banda (negocia a cada mudança). Parâmetros únicos: 30 e 5 dias, pesos 0,5/0,5. Diagnóstico declarado: correlação de Pearson entre `s_mom` e `s_rev` na janela (se |ρ| > 0,30 o relatório diz que os sinais **não** são descorrelacionados; isso não altera o teste). Antecedentes: `reversao` (RSI) rejeitada na Fase 06 e `combinacao` da Fase 06 (sinais correlacionados) rejeitada; giro provavelmente alto (custo é parte do teste).

### M5-4: funding como filtro de crowding sobre H-LF1
Condicionada a dado público. Fonte (única): `GET https://fapi.binance.com/fapi/v1/fundingRate?symbol={BTCUSDT|ETHUSDT}&startTime=…&endTime=…&limit=1000`, endpoint público de leitura, sem chave, sem conta, **≤ 1 requisição por segundo**, host e rota fixos, timeout de 15 s por requisição, no máximo 40 requisições no total, programa auto-terminável (nenhum agendamento, nenhum laço sem limite), `endTime` ≤ 2026-12-14 23:59:59.999 UTC (nenhum funding ≥ 2026-12-15 solicitado ou gravado), resposta salva **fora do git** na pasta de dados locais. Se o host recusar (HTTP 451/403/429), exigir autenticação, o histórico não cobrir ≥ 80% das liquidações de 8 h desde o início, ou houver qualquer erro: **M5-4 = NÃO EXECUTADO / NÃO VERIFICADO**, com o motivo; não se tenta outra fonte, não se repete mais de uma vez.
Regra: `fm7[d]` = média das taxas de funding das liquidações com `fundingTime` em `[t_d + 1 dia − 7 dias, t_d + 1 dia)` (estritamente antes do fechamento do dia d; exige ≥ 18 das 21 liquidações, senão o filtro não bloqueia). Alvo do bolso = sinal H-LF1 (`ret30 > 0`) **e** `fm7 ≤ 0,0003` (0,03% por 8 h, ≈ 3× a taxa-base de 0,01%; fixo, não otimizado). Funding acima do limiar = posição saturada de comprados (crowding) → caixa. Janela de M5-4: do primeiro dia em que `fm7` existe para BTC **e** ETH até 2026-12-14; benchmarks e comparadores recalculados nesta janela (H-LF1 na mesma janela como referência descritiva). Fração de dias bloqueados é reportada. Se o limiar nunca bloquear, o resultado é idêntico a H-LF1 e declarado como tal.

## 4. Comparadores (todos com mesmos dados, custos, capital e janela de cada hipótese)
1. Caixa. 2. Comprar e manter 50/50 (compra no 1º dia, liquida no último, com custos). 3. Comprar e manter de **exposição equivalente** (fração constante = exposição média da estratégia no dia 1..n−1). 4. Controle aleatório de giro equivalente: 1.000 trajetórias, semente **20261222**, mesmo nº de entradas e mesmo tempo em posição por bolso (função `bf_analise.controle_giro`, importada). 5. Referências descritivas (fora do Holm): H-LF1 e SMA 20/50 na mesma janela. 6. Sistema original (429 operações, 2025-03-02→2026-12-14) só como contexto, rotulado janela curta.

## 5. Estatística (igual em rigor ao pré-registro anterior)
* IC95%: bootstrap estacionário em blocos (média 20), 5.000 reamostragens, semente 20261222, para (a) diferença de retorno diário médio contra B&H de exposição equivalente e contra o caixa, (b) diferença de Sharpe contra o B&H equivalente (descritiva).
* Família de testes fixada **antes**: {M5-2, M5-3, M5-4} × {contra caixa, contra B&H de exposição equivalente} = **6 testes**; correção de Holm, α = 0,05 unilateral. Se M5-4 não executar, seus 2 testes entram com p = 1 (família não encolhe).
* **Contagem de testes para o Sharpe deflacionado:** `N = 154` = 145 (pré-registro anterior, que já inclui H-LF1/2/3) + 3 hipóteses novas + 6 testes desta família; sensibilidade `N = 300`. Todas as hipóteses já testadas contam; M5-1 não acrescenta (reutilizada). Premissa de retornos independentes declarada como limitação (caudas pesadas, clusters de volatilidade).
* Regimes causais R1 (BTC acima/abaixo da SMA 200 do fechamento anterior), R2 (tercis expanding de vol20 do BTC), R3 (ano); folds anuais não sobrepostas a partir do 1º dia da janela; **todas** reportadas.
* Métricas: retorno líquido composto, anualizado, drawdown máx., Sharpe, Sortino, profit factor, nº de operações, meses +/−, pior sequência de perdas, custos totais (observado × estimado), exposição média, nocional.

## 6. Critério de aprovação como "candidata a teste prospectivo" (idêntico aos 6 do pré-registro anterior; todos obrigatórios)
(1) retorno líquido composto > 0 no cenário `oficial`; (2) limite inferior do IC95% da diferença de retorno diário médio contra B&H de exposição equivalente > 0 **e** p de Holm < 0,05 contra o caixa; (3) queda máxima ≤ a do B&H 50/50 (mesma janela); (4) retorno > 0 no cenário `elevado`; (5) regimes e folds: R2 positivo em ≥ 2 de 3 tercis, ≥ 3 de 5 grupos R1/R2 positivos, e ≥ 60% das folds anuais positivas; (6) percentil do retorno da estratégia no controle aleatório de giro equivalente ≥ 95%.
**Se qualquer um falhar: reprovada. Se todas reprovarem: "NENHUMA ESTRATÉGIA APROVADA".** Mesmo se passar: apenas "candidata a teste prospectivo" (histórico contaminado); promoção a produção exige sombra prospectiva e autorização do fundador.
Nenhum critério é flexibilizado por ter H-LF1/2/3 falhado no critério 2 (superar o B&H de mesma exposição).

## 7. Saídas
`docs/homologacao/dados/m5_resultados.json`, `m5_dados.json` (hashes e cobertura, sem preços) e `docs/homologacao/RENTABILIDADE_M5.md`. Agregados apenas; nenhum candle ou funding bruto no git. Execução determinística (sementes declaradas); duas execuções devem gerar SHA-256 idêntico.
