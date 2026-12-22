# Controladoria — auditoria do benchmark "comprar-e-manter de exposição equivalente"

> Simulação, candles diários reais locais (2019-01-31 a 2026-12-14), custo 0,15% por lado, **exploratório** (todo o histórico já foi consultado). Reprodução: `PALACIO_DADOS_1D=<pasta local> python research/homologacao/controladoria/fc_benchmark.py` → `research/homologacao/controladoria/benchmark_causal.json`. Testes: `tests/test_fc_controladoria.py`. O protocolo congelado e o veredito pré-registrado **não foram alterados**.

## Pergunta e resposta curta

O B&H equivalente de `bf_analise.py` usa a exposição média **do período inteiro** da estratégia (`exposicao_media(r[h])`), valor que só se conhece depois de observar todos os 2.875 dias. **Sim: é um benchmark retrospectivo**, útil para decompor o desempenho depois do fato, mas não é uma alternativa que alguém pudesse executar em t. Além disso, como não rebalanceia, a exposição **realizada** do benchmark deriva (BTC/ETH subiram muito) para 84–93%, contra 39–64% da estratégia: ele não era de exposição equivalente, e era mais exposto a um mercado que subiu.

## Três versões (mesmos dados, mesmo custo, mesmos retornos da estratégia, reproduzidos: LF1 +4.630%, LF2 +1.569%, LF3 +5.222%)

* **A — retrospectivo original** (reproduzido): fração constante = média do período inteiro, sem rebalancear.
* **B — retrospectivo rebalanceado**: mesma fração, rebalanceada todo dia (exposição realizada = a da estratégia).
* **C — causal**: fração em t = média da exposição da estratégia **até t−1** (conhecida), rebalanceada com custo; caixa nos primeiros 30 dias. `fracao_causal` é testada para não depender de nada posterior a t−1.

Diferença média diária (estratégia − referência), em pontos-base por dia, IC95% bootstrap estacionário (bloco 20, 2.000 reamostragens, semente 20261221), p unilateral:

| Estratégia | Exposição média da estratégia / realizada do B&H original | A original | B rebalanceado | C causal |
|---|---|---|---|---|
| LF1 | 55,4% / 90,3% | 4,27 [−2,64; 11,08] p=0,107 | 7,80 [2,07; 13,32] p=0,003 | 6,54 [1,28; 12,04] p=0,009 |
| LF2 | 39,0% / 84,0% | 0,47 [−6,65; 7,76] p=0,450 | 4,85 [0,99; 8,76] p=0,005 | 4,53 [0,73; 8,42] p=0,007 |
| LF3 | 64,1% / 92,8% | 5,29 [−2,27; 13,18] p=0,091 | 8,20 [1,50; 15,02] p=0,008 | 7,14 [0,90; 13,57] p=0,016 |

## Leitura (inclui o que NÃO se pode concluir)

1. A reprovação pelo critério 2 (IC inferior da diferença contra o B&H equivalente > 0) **depende de um benchmark mais exposto do que a estratégia e conhecido só ao final**. Com exposição realmente igual (B) e com a versão executável (C), o IC inferior fica acima de zero nas três.
2. **Isso não aprova nada.** (a) Janela única, em amostra, já consultada; (b) a diferença de C é positiva em 7 de 8 anos e negativa em 2024 nas três (sem teste por ano; descritivo); (c) p-valores sem correção para ~145 tentativas: DSR (N=145) 0,81 / 0,87 / 0,73 e DSR (N=300) 0,74 / 0,81 / 0,65, abaixo de 0,95; (d) PBO de uma família reduzida de 4 configurações = 0,33 (subestima o real); (e) a exposição causal realizada (C) fica 0 a 6 p.p. acima da da estratégia (conservador para a estratégia).
3. O custo do rebalanceamento diário do benchmark é parte do resultado (acumulado de 10–27% do capital inicial em equity composta); um benchmark de banda reduziria esse custo e é uma variante não testada aqui.
4. Consequência prática: a pergunta "a estratégia lenta supera uma alternativa causal de mesma exposição?" **continua em aberto** e só dados prospectivos podem responder (≈ 10,5 anos para Sharpe 1,0 com 80% de poder, `amostra_minima.py`). Recomendação: qualquer futura sombra de LF1/LF3 deve pré-registrar o benchmark C (e não o A) **antes** de olhar dados novos, com N de testes atualizado.
