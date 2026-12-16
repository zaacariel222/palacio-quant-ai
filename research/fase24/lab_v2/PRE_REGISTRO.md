# Fase 24-C — Laboratório Quantitativo V2: pré-registro

Este pré-registro entrou em commit antes de baixar qualquer dado de 4 h deste universo e antes de rodar qualquer teste.
Depois desta data, mudanças só entram como emendas datadas e com o motivo. O laboratório é **isolado da operação oficial**: roda em contêiner próprio, sem rede durante a avaliação, sem acesso ao banco da produção e sem nenhuma carteira (nem oficial, nem Testnet).

## 1. Dados

- **Universo:** os 323 pares incluídos na Fase 22 (`research/fase22/dados/MANIFESTO.json`), entre eles os 113 já deslistados (BREAK), o que evita viés de sobrevivência.
- **Fonte e frequência:** candles de **4 h** do endpoint público `data-api.binance.vision`, de 2019-01-01 até **2026-12-16 00:00 UTC (exclusivo)**. Nenhum dado da janela do teste oficial entra.
- **Regra de defeito, fixada antes de ver qualquer resultado:**
  - um ativo sai inteiro se tiver uma barra de 4 h com retorno acima de +300% ou abaixo de −90%, ou se o preço não for positivo (o critério pega saltos de ticker e redenominação, como os de LUNA, COCOS e DREP na Fase 22);
  - um ativo também sai se tiver mais de 2% de barras faltantes no seu período.
- **Ativos já examinados:** BTC, ETH, SOL, BNB, XRP e ADA ficam fora da confirmação, como na Fase 22.
- **Divulgação de contaminação:** a Fase 22 já examinou os fechamentos diários deste universo e período, mas só para cruzamento de médias (tendência). Por isso, o resultado da família de tendência na confirmação conta como **replicação**, e não como hipótese inédita. As demais famílias são hipóteses novas nestes dados.

## 2. Períodos

| Uso | Período | O que acontece |
|---|---|---|
| Desenvolvimento | 2019-01-01 → 2022-12-31 | Walk-forward com 12 meses de treino e 3 meses de teste, em rolagem. Escolhe-se **uma** configuração por família, a de melhor Sharpe líquido mediano nas janelas de teste. |
| Confirmação | 2023-01-01 → 2026-12-15 | Os parâmetros ficam congelados. Cada família é avaliada **uma única vez**. |

## 3. Execução e custos

- **Sinal e ordem:** o sinal sai no fechamento da barra *t*, e a execução ocorre na **abertura da barra t+1** (latência de 1 barra).
- **Custo por lado:** taxa de 0,10% mais derrapagem de 0,05%.
- **Sensibilidade de custo:** o custo também é testado em dobro (0,30% por lado).
- **Restrições:** só compra no mercado à vista, sem venda a descoberto, sem alavancagem, sem martingale e sem aumentar a posição para recuperar perdas.
- **Carteira:** pesos iguais entre as posições abertas, com no máximo 10 posições, e o restante em caixa.
- **Referências:** caixa (0%) e comprar-e-manter com pesos iguais no mesmo universo, com os mesmos custos.

## 4. Famílias e grades (no máximo 60 configurações no total, fixadas aqui)

| # | Família | Regra | Grade |
|---|---|---|---|
| F1 | Seguimento de tendência | Rompimento de Donchian de N barras; sai na mínima de N/2 barras | N ∈ {20, 55, 120} |
| F2 | Reversão à média | Compra com o z-score de 20 barras < −k e preço acima da SMA de 200 barras; sai com z ≥ 0 ou após 10 barras | k ∈ {1,5; 2; 2,5} |
| F3 | Rompimento de volatilidade | Compra com o fechamento > máxima anterior + m·ATR(14), após compressão (ATR/preço no quintil inferior de 120 barras); sai com stop de 2·ATR ou após 30 barras | m ∈ {0,5; 1} |
| F4 | Momentum entre ativos | A cada 42 barras (7 dias), compra os 10 de maior retorno em L barras; só entra se o retorno for positivo | L ∈ {42, 168} |
| F5 | Regime de mercado | Filtro aplicado a F1–F4: opera só com o índice do universo acima da sua SMA de R barras | R ∈ {300, 1200} |
| F6 | Adaptativa | A cada 3 meses, escolhe entre F1–F4 a de melhor Sharpe líquido nos 12 meses anteriores (só com dados passados) | sem parâmetro livre |
| F7 | Combinação | Pesos iguais entre as famílias F1–F4 escolhidas no desenvolvimento | sem parâmetro livre |

O total é de 3 + 3 + 2 + 2 + (2 × 4 combinações com o regime) = 18 configurações-base, contadas com folga como **N = 60** para a correção. Qualquer configuração extra exige emenda antes de ser testada.

## 5. Critérios de aprovação (na confirmação; todos obrigatórios)

1. Sharpe líquido maior que o do comprar-e-manter de pesos iguais.
2. Retorno líquido acima do caixa.
3. Bootstrap estacionário em blocos de 30 barras de 4 h (5 dias), 5000 reamostras e semente 24, sobre o excesso diário contra o comprar-e-manter: p < 0,05 **depois de Holm** sobre as 7 famílias.
4. Sharpe Deflacionado (DSR) > 0,95 com N = 60.
5. Retorno líquido positivo em pelo menos 3 dos 4 anos (2023, 2024, 2025 e 2026).
6. Queda máxima menor que a do comprar-e-manter e não pior que −35%.
7. Profit factor > 1,10 e pelo menos 100 operações.
8. Estabilidade: os vizinhos imediatos na grade mantêm pelo menos 50% do Sharpe líquido.
9. Continua positiva com o custo em dobro.

Toda família reprovada vai para o relatório com os seus números. Nada é escondido.

## 6. Destino de uma família aprovada

- A família aprovada **não** vai para a carteira oficial nem para a Testnet. Ela entra na **Quant Arena (24-D)** como carteira virtual em sombra, com parâmetros congelados. Lá roda de forma prospectiva, só com dados de depois da sua entrada.
- **Promoção** para qualquer uso operacional só com tudo isto:
  - pelo menos 90 dias e 30 operações na Arena;
  - critérios 1, 2, 6 e 7 também válidos na Arena;
  - autorização expressa do proprietário.
- Os resultados do teste oficial da Fase 24 **não** são usados para escolher nem ajustar nada neste laboratório.

## 7. Resultado esperado, declarado antes

Pela Fase 22 (tendência sem vantagem significativa depois dos custos) e pela 24-B (as regras atuais têm profit factor de 1,06 a 1,13 em 8 anos), o resultado esperado é que **nenhuma ou no máximo uma** família seja aprovada. Se nenhuma passar, a decisão é WAIT, que já é o estado atual.

## Emenda 1 (16/12/2026): detalhes de implementação, fixados antes de qualquer dado real deste universo

Registrada **antes** de rodar o desenvolvimento ou a confirmação com dados reais. Nenhuma linha dos dados de 4 h foi lida por um teste até aqui. Arquivos: `motor_v2.py` e `lab_v2.py`.

1. **Carteira:** 10 vagas de 1/10 cada, rebalanceadas a pesos iguais por vaga a cada barra. O custo incide sobre o giro. Se houver mais candidatos que vagas, ficam os que já estão na carteira e depois os de maior retorno em 20 barras.
2. **Retorno:** a posição decidida no fechamento de *t* rende de abertura t+1 a abertura t+2. Um ativo que deixa de negociar é encerrado.
3. **Critério 3 (bootstrap):** o mesmo teste T1 da Fase 22, ou seja, bootstrap estacionário pareado da **diferença de Sharpe** contra o comprar-e-manter, sobre retornos diários, com bloco médio de 5 dias, 5000 reamostras e semente 24.
4. **F6 (adaptativa):** troca a cada 546 barras (cerca de 3 meses), olhando 2190 barras para trás (cerca de 12 meses). Cada troca custa 2 × 0,15%. Como não tem livro próprio de operações, o critério 7 não se aplica a ela.
5. **F7 (combinação):** média dos retornos de F1 a F4. As operações contadas são a soma das quatro.
6. **Critério 8:** os vizinhos são os parâmetros adjacentes na grade. Para F5, o vizinho é o outro valor de R. F6 e F7 não têm vizinhos.
7. **Validação do próprio teste, com dados sintéticos:**
   - em passeio aleatório (sem vantagem), **nenhuma** das 7 famílias foi aprovada;
   - com tendência persistente embutida, foram aprovadas as famílias de tendência, momentum, regime, adaptativa e combinação, todas com p_holm de 0,0014;
   - reversão à média e rompimento de volatilidade foram reprovados, como deveriam.
   - Ou seja, o teste rejeita o ruído e detecta uma vantagem real.
