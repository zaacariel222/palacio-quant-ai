# M8 Missão 2: TSMOM de 30 dias com filtro de +0,5% (BTCUSDT e ETHUSDT)

Branch `claude/m8-pesquisa-grok`. SIMULAÇÃO (sem dinheiro real, sem chamada paga, sem rede). Pré-registro congelado antes do código: `PRE_REGISTRO_M8.md` (SHA-256 `7c9914b39c49b70b1b99136951ae119ad4735c5989a47c81364dfe92219d2ed8`, gravado em `dados/m8_pre_registro.sha256`; o executor aborta se divergir). Resultados: `dados/m8_filtro05.json` (duas execuções seguidas, SHA-256 idêntico). Código: `research/homologacao/m8_pesquisa/gk_filtro.py`, `gk_executar.py`; testes: `tests/test_m8_pesquisa.py`.

## Veredito

**REPROVADA (critério 2).** O filtro de +0,5% **não reduz custos de forma demonstrada** (IC95% da diferença de custo contém zero; operações subiram de 219 para 224) e **piora** o retorno líquido contra o mesmo sinal sem filtro (+3 699,7% contra +4 629,9%). Não supera o comprar-e-manter de mesma exposição (IC95% inclui zero). Resultado **exploratório**: todo o histórico já foi consultado; não existe "fora da amostra".

## Classificação prévia (declarada antes de rodar)
**PARCIALMENTE TESTADA.** H-LF1 (`dados/baixa_frequencia.json`) já testou TSMOM de 30 dias com limiar 0. M8-1 muda só o limiar de 0 para +0,5%: é variação de um parâmetro de mecanismo já testado e reprovado no critério 2, rodada **com um único valor (0,5%), sem varredura**, porque o fundador pediu essa hipótese. Contagem de testes para Sharpe deflacionado e Holm: N anterior 154 (`PRE_REGISTRO_M5.md`) + 2 hipóteses (M8-1, arquitetura B) + 3 testes (Missão 2) + 5 testes (Missão 4) = **N = 164** (sensibilidade 300).

## Dados e método
Candles diários fechados BTCUSDT/ETHUSDT, 2019-01-31 a 2026-12-14 (2.875 dias, 7,87 anos); hashes SHA-256 conferidos contra os pré-registrados (`dados/m8_dados.json`). Regra por bolso: comprado 100% se `close[d]/close[d-30]-1 > 0,005`, senão caixa; sinal no fechamento de d, ordem na abertura de d+1; US$ 10.000 em dois bolsos 50/50; spot, sem alavancagem, sem short; liquidação final com custo. Mesmo motor e mesmos custos do pré-registro de baixa frequência (oficial: 0,10% taxa observada + 0,05% slippage estimado por lado; elevado 0,20%; estresse 0,35%; baixo 0,095%). Walk-forward: zero parâmetros ajustados, logo nada é reotimizado; avaliação por folds anuais (todas reportadas) e acumulado expansivo contra H-LF1. A reexecução de H-LF1 reproduziu o publicado (+4 629,94%; 219 operações).

## Resultados (cenário oficial)
| Estratégia | Retorno líq. % | Bruto (custo 0) % | Queda máx. % | Sharpe | Operações | Giro (nocional/capital/ano) | Expo. média % | Custos US$ |
|---|---|---|---|---|---|---|---|---|
| **M8-1 (limiar +0,5%)** | 3 699,7 | 5 211,2 | −46,7 | 1,23 | 224 | 557,8 | 54,3 | 65 886 |
| Momentum 30d sem filtro (H-LF1) | 4 629,9 | 6 425,6 | −49,1 | 1,26 | 219 | 594,2 | 55,4 | 70 180 |
| Comprar e manter 50/50 | 1 212,3 | n/d | −77,1 | 0,83 | 2 | n/d | 100 | 212 |
| B&H de exposição equivalente a M8-1 | 659,4 | n/d | −75,1 | 0,73 | 2 | n/d | 89,9 | 115 |
| Caixa | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Sistema original do Palácio (citado, não reexecutado; janela 2025-03→2026-12) | −US$ 743,51 (−7,44% se capital US$ 10.000) | bruto −US$ 135,58 | n/d | n/d | 429 | n/d | n/d | 607,93 |
Fonte do original: `RENTABILIDADE_M5.md` §6 e `research/fase24/auditoria_24k/OPERACOES_24K.json`. Os retornos de quatro dígitos são juros compostos de 7,9 anos de dois ativos que subiram muito (ciclo 2020-2021 domina); **não são projeção** e não são comparáveis em janela com o original.

Sensibilidade de custo (retorno líquido %): baixo 4 196,1; oficial 3 699,7; elevado 3 298,5; estresse 2 331,8 (H-LF1: 5 222,1; 4 629,9; 4 149,1; 2 981,3).

## O filtro reduz custos? Teste pareado M8-1 − H-LF1 (bootstrap estacionário, bloco médio 20, 5.000, semente 20261223)
| Medida | M8-1 | H-LF1 | Diferença (IC95%) | Conclusão |
|---|---|---|---|---|
| Custo total (US$) | 65 886 | 70 180 | −4 294 (−9 630; +516) | IC contém 0: **sem redução demonstrada** |
| Operações | 224 | 219 | +5 (−6; +15) | filtro **não** reduz operações |
| Giro nocional/capital/ano | 557,8 | 594,2 | −36 | queda pequena e explicada por menor exposição (54,3% contra 55,4%) |
| Retorno diário bruto (pb) | | | −0,95 (−2,23; +0,24) | sem ganho de sinal |
| Retorno diário líquido (pb) | | | −1,00 (−2,29; +0,21), p 0,942 | **não vale a pena** |
O alvo difere de H-LF1 em apenas 81 dos 2.875 dias (2,8%): o limiar de 0,5% remove as entradas marginais e cria ruído em torno do próprio limiar (mais entradas e saídas); o efeito líquido no custo é indistinguível de zero. A razão de patrimônio M8-1/H-LF1 ao fim de cada ano cai de 1,04 (2019) para 0,80 (2026): o filtro perdeu terreno de forma contínua na amostra, sem evidência de vantagem em nenhuma fase.

## Inferência (cenário oficial; Holm sobre 3 testes; α = 0,05 unilateral)
| Teste | Dif. média diária (IC95%, pb) | p / p Holm |
|---|---|---|
| M8-1 − caixa | +15,60 (+6,24; +25,87) | 0,0010 / 0,0030 |
| M8-1 − B&H de exposição equivalente | +3,37 (−3,30; +10,47) | 0,1722 / 0,3443 |
| M8-1 − H-LF1 | −1,00 (−2,29; +0,21) | 0,9422 / 0,9422 |
ΔSharpe contra B&H equivalente (descritivo): +0,50 (0,05; 0,97). Sharpe deflacionado: 0,774 (N = 164) e 0,711 (N = 300); abaixo de 0,95, não rejeita Sharpe nulo após a deflação. Premissa de retornos independentes é limitação (caudas pesadas, clusters de volatilidade).

## Critérios de aprovação (todos obrigatórios)
| 1 retorno > 0 | 2 IC inferior > 0 vs B&H equiv. e Holm < 0,05 vs caixa | 3 queda ≤ B&H 50/50 | 4 retorno > 0 (elevado) | 5 regimes e folds | 6 percentil ≥ 95 | Veredito |
|---|---|---|---|---|---|---|
| passa | **FALHA** (IC inferior −3,30 pb) | passa | passa | passa (folds 7/8; R2 e R1/R2 ok) | passa (99,5%; controle: média 402%, p5-p95 1,7 a 1 254%) | **REPROVADA** |
Folds anuais de M8-1 (retorno %): +88, +446, +98, −16, +27, +32, +11, +20; H-LF1: +81, +465, +105, −14, +25, +34, +26, +25. Em 2025 e 2026 (as duas folds mais recentes), M8-1 fica abaixo de H-LF1.

## Leitura honesta e limites
* Estar comprado em BTC/ETH nesse período rendeu muito; o teste contra o caixa passa em qualquer variante, e é o teste contra B&H de mesma exposição que importa e reprova.
* O filtro não é "inédito": é o mesmo sinal com limiar deslocado; a rejeição era a previsão a priori. Nenhum limiar adicional foi testado (varrer limiares para achar aprovação é proibido).
* Exploratório; slippage estimado (não medido); um ciclo dominante; BTC/ETH com viés de sobrevivência. Nada autoriza dinheiro real, promoção ou ligação à produção. Só dados ≥ 2026-12-16 confirmam.
