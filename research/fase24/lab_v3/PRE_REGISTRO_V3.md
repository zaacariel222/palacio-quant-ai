# Fase 24-H — Laboratório Quantitativo V3: PRÉ-REGISTRO

Registrado em 16/12/2026, **antes** de qualquer código, teste ou dado do V3. Este documento só pode ser alterado por emendas datadas, em commits separados. Uma emenda feita depois do início da confirmação não vale para a própria confirmação.

## 1. Lições que motivam o V3 (24-C, 24-F e 24-G)
- As 7 famílias do V2 perderam de 84% a 99% em 2023–2026. O motor foi auditado e **não há erro** (24-F).
- As causas medidas foram:
  - universo em colapso (mediana −82%);
  - exposição permanente de 84–97%;
  - compra de picos de volume e de alta;
  - custo nas famílias de alto giro;
  - viés de sobrevivência no universo da Fase 22 (exige 3 anos de vida até 2026).
- O filtro de amplitude reduziu as perdas nos dois períodos, mas **não** tornou nada positivo em 2023–2026 (24-G).
- **Expectativa declarada agora:** é provável que **nenhuma** estratégia do V3 seja aprovada. Um resultado nulo também é resultado e será publicado.

## 2. Separação entre exploração e confirmação
| Etapa | Dados | Uso permitido |
|---|---|---|
| Exploração | 4 h e diário de 2019-01-01 a 2026-12-16 (**já examinados**) | Escolher parâmetros dentro das grades abaixo. Nunca apresentar como evidência |
| Confirmação | **Candles ainda não existentes**: abertos a partir de 2027-01-04 00:00 UTC (segunda-feira) | Única base para aprovar ou rejeitar |

- Os parâmetros escolhidos na exploração entram em commit (`ESCOLHAS_V3.json`) **antes** de 2027-01-04 00:00 UTC. Se o commit atrasar, a confirmação começa na segunda-feira seguinte ao commit.
- Execução da confirmação em sombra:
  - roda em contêiner de pesquisa;
  - usa só os dados públicos da Binance;
  - carteiras virtuais;
  - **sem** acesso à carteira oficial, ao Testnet, a credenciais ou a dinheiro real.
- O registro de cada barra é encadeado por hash.
- **Proibido:** olhar os resultados da confirmação para mudar parâmetros, critérios, universo ou custos. Os resumos intermediários são só descritivos.

## 3. Universo pontual (corrige o viés de sobrevivência)
A cada rebalanceamento, usando só informação disponível naquele momento:
- todos os pares spot com cotação em USDT na Binance;
- excluídos: stablecoins, moedas fiduciárias, tokens alavancados (UP, DOWN, BULL, BEAR) e os 6 ativos já examinados (BTC, ETH, SOL, BNB, XRP, ADA);
- histórico mínimo de 90 dias **até aquela data**;
- mediana do volume diário em USDT dos 30 dias anteriores ≥ 2 milhões;
- dentre esses, os **N mais líquidos** (N definido por hipótese);
- ativo deslistado: sai ao último preço negociado, com taxa e deslizamento.

## 4. Hipóteses (6, fechadas)
Todas somente compradas, no spot, sem alavancagem, sem martingale e sem recuperação compulsória de prejuízo.

| Id | Hipótese | Regra | Grade de exploração (máx. 3 valores por parâmetro) |
|---|---|---|---|
| H1 | Rotação ativo/caixa por amplitude (defensiva) | Pesos iguais nos N mais líquidos quando a amplitude (fração do universo acima da média de A dias) ≥ 50%; senão, 100% caixa. Decisão diária | N ∈ {10, 20, 30}; A ∈ {20, 50, 100} |
| H2 | Momentum transversal com filtro | Os K de maior retorno de L dias entre os 30 mais líquidos, só com retorno > 0 e amplitude ≥ 50%; rebalanceamento semanal | K ∈ {3, 5, 10}; L ∈ {14, 28, 56} |
| H3 | Tendência de horizonte longo com peso por volatilidade | Cada ativo dos 20 mais líquidos fica investido se fechamento > média de M dias **e** a média está subindo; peso ∝ 1/volatilidade de 30 dias; exposição total ≤ 100%. Decisão diária | M ∈ {50, 100, 200} |
| H4 | Multitemporal | H3 exigindo também fechamento 4 h > média de 120 barras de 4 h | herda M de H3 |
| H5 | Combinação de sinais independentes | Média igual das carteiras H1, H2 e H3 | sem parâmetro livre |
| H6 | Gestão dinâmica de risco | H5 com volatilidade-alvo de carteira V ao ano (exposição = min(1, V / vol. de 30 dias)) e freio de queda: metade da exposição se a queda desde o pico passar de 15%, até recuperar 50% da queda | V ∈ {20%, 30%, 40%} |

- **Regra de escolha na exploração:** maior Sharpe líquido mediano entre os 8 anos civis de 2019 a 2026; desempate pelo menor giro.
- **Número total de configurações:** H1 9 + H2 9 + H3 3 + H4 0 + H5 0 + H6 3 = **24**. Esse N entra no Sharpe deflacionado.

## 5. Execução e custos
- Sinal no fechamento diário (00:00 UTC) ou 4 h; execução na **abertura seguinte**.
- Taxa: **0,15% por lado + deslizamento de 0,05% por lado**.
- Teste adicional com custo em dobro (0,40% por lado no total).
- Contabilidade em unidades (motor de referência da 24-F): sem rebalanceamento implícito; o reajuste paga taxa.
- Benchmarks:
  - caixa (0%);
  - **comprar e manter sem rebalanceamento** dos 20 mais líquidos do universo pontual na data de início;
  - BTC comprado e mantido, só como referência descritiva (ativo examinado; nunca entra no universo).

## 6. Critérios de aprovação na confirmação (todos obrigatórios)
1. Duração mínima de **180 dias** e **≥ 30 operações completas**. Antes disso, o estado é "em observação" ou "amostra insuficiente".
2. Retorno líquido > 0 **e** maior que o comprar e manter sem rebalanceamento.
3. Sharpe líquido > Sharpe do comprar e manter.
4. Bootstrap estacionário pareado (bloco de 5 dias, 5000 reamostragens, semente 24) da diferença de Sharpe contra o comprar e manter: p < 0,05 **após Holm** sobre as 6 hipóteses.
5. Sharpe deflacionado > 0,95 com N = 24.
6. Queda máxima **≤ 25%**.
7. Positiva com custo em dobro.
8. Nenhum mês isolado responde por mais de 50% do lucro total.

Uma hipótese aprovada vai **só para a Quant Arena** (sombra). Qualquer uso fora da sombra exige:
- ≥ 90 dias adicionais na Arena;
- autorização explícita do dono.

**Nunca há promoção automática.**

## 7. Réplica opcional fora do mercado
Se houver capacidade antes de 2027-01-04, as hipóteses H1, H3 e H6 (sem alterar regras nem parâmetros) poderão ser replicadas em outro mercado com dados públicos e gratuitos que o projeto nunca examinou.
- A fonte e a lista de ativos serão registradas em emenda **antes** do download.
- A réplica é secundária: **não substitui** a confirmação prospectiva.

## 8. O que pode dar errado (declarado antes)
- Poucas operações em 180 dias (H1 e H3 ficam em caixa em mercado de baixa). Nesse caso: "inconclusivo por amostra", sem estender por conta própria.
- Mudança de regime durante a confirmação.
- Paradas da API pública: barras ausentes são registradas, nunca inventadas.
- A VPS expira em 14/01/2027 se não for renovada; a confirmação pararia, e o problema seria registrado.

## 9. Regras permanentes reafirmadas
Somente simulação. Dinheiro real desativado. Nenhuma API paga. Nenhuma alteração da operação oficial. Nenhuma promoção automática. Nenhuma manipulação de resultados. Nenhuma promessa de rentabilidade.

---

## Emenda 1 — 16/12/2026 (antes de qualquer exploração e da confirmação)
Detalhes de implementação que o texto original deixava abertos. Foram fixados antes de rodar qualquer configuração do V3, inclusive nos dados já examinados.

1. **Barras e horários:** diárias (abertura às 00:00 UTC). Decisão no fechamento do dia i e execução na abertura do dia i+1. "Semanal" significa decidir no fechamento de **segunda-feira** (UTC).
2. **Universo pontual:** "histórico de 90 dias" significa ≥ 90 candles diários até o dia; a liquidez é a mediana de 30 dias do volume em USDT (coluna de volume em moeda de cotação da Binance). Fonte da lista: os 713 pares USDT elegíveis da Fase 22, ou seja, os 323 incluídos mais os 390 excluídos por histórico curto, todos baixados de 2018-01-01 a 2026-12-16. Na confirmação, a lista é atualizada a cada dia pela exchangeInfo pública, com as mesmas regras de elegibilidade. Viés residual declarado: pares removidos por completo da exchangeInfo antes de 15/12/2026 não aparecem.
3. **Amplitude:** fração dos ativos **elegíveis** no dia com fechamento acima da própria média de A dias. Em H2, A = 50 (fixo, valor central da grade de H1).
4. **H3:** "média subindo" significa média de M dias maior que ela própria 5 dias antes. A volatilidade é o desvio dos retornos diários de 30 dias. O peso de cada ativo investido é (1/vol) ÷ Σ(1/vol) **dos 20 mais líquidos** (investidos ou não). Assim, a exposição total vai até 100% só quando todos os 20 estão em tendência.
5. **H4:** a barra de 4 h considerada é a das 20:00 UTC, que fecha junto com o dia. Exige fechamento > média de 120 barras de 4 h.
6. **H5:** média simples dos pesos-alvo de H1, H2 e H3 a cada dia, executada como uma carteira única.
7. **H6:** volatilidade da carteira H5 nos 30 dias anteriores, anualizada por √365. O freio liga quando o patrimônio próprio do H6 cai ≥ 15% desde o pico, e desliga quando recupera 50% da distância entre o pico e o fundo registrado durante o freio.
8. **Carteira:** contabilidade em unidades com caixa explícito. Uma posição mantida só é reajustada quando o valor se afasta mais de 20% do alvo (banda), para evitar giro inútil. As compras são limitadas ao caixa disponível. Ativo sem abertura na execução é vendido ao último fechamento.
9. **Operação completa:** cada saída total de uma posição (a quantidade volta a zero). Os ajustes dentro da banda não contam.
10. **Exploração:** ver `explorar_v3.py`. H4 usa o M escolhido em H3. H5 usa as escolhas de H1, H2 e H3. H6 escolhe V sobre a H5 escolhida. Total: 24 configurações.

---
## Emenda 2 (17/12/2026, autorizada pelo dono, ANTES de qualquer dado de confirmação; a confirmação começa em 2027-01-04)
**Motivo:** o pré-registro exclui stablecoins e fiat, mas a lista herdada da Fase 22 não incluía moedas atreladas listadas depois (encontrado na auditoria 24-I, `docs/fase-24/AUDITORIA_24I.md` §3.1).
- **U** e **USDE** chegaram a ficar entre os 20 mais líquidos.
- Com volatilidade quase zero, recebiam peso enorme nas regras de peso inverso à volatilidade.

**Correção (restaura a regra pré-registrada; nenhum outro parâmetro, grade ou critério muda):**
1. **Lista de exclusão:** passam a ser excluídos U, USDE, RWUSD, KGST e USDSOLD. São os 5 pares com comportamento atrelado em todo o histórico baixado.
2. **Regra causal para moedas atreladas listadas no futuro:** um ativo é inelegível no dia i se ≥ 90% dos últimos 60 dias tiveram variação diária < 0,3% (`motor_v3.atrelados`). Em 2018–2026, a regra marca **apenas** U e USDE entre os ativos que seriam elegíveis, sem nenhum falso positivo.
3. **Escolhas:** a exploração (mesmos dados examinados, mesma regra de escolha) foi refeita com a correção.
   - O resultado substitui `ESCOLHAS_V3.json`; a versão original fica preservada em `ESCOLHAS_V3_ORIGINAL.json`.
   - Única mudança esperada: **H2 de K3 L14 para K5 L28**. H1, H3, H4 e H6 não mudam.
4. **Dados da sombra:** os arquivos desses pares na pasta da sombra são **movidos** (não apagados) para `excluidos_emenda2/`.

**Por que não há contaminação:** em 17/12 não existe nenhum dia de confirmação, e o registro da sombra só contém linhas de "aguardando".
