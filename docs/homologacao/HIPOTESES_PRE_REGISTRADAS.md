# Hipóteses pré-registradas (laboratório; somente simulação)

> **Congeladas antes de qualquer execução.** Nenhuma foi executada. Não devem ser testadas em dados anteriores a 2026-12-16 (já examinados). Qualquer alteração depois de ver um resultado invalida a hipótese e exige novo registro com data. Nenhuma garante rentabilidade; o resultado negativo será publicado integralmente.
> Origem: `docs/homologacao/DIAGNOSTICO_RENTABILIDADE.md` e H1–H5 de `docs/fase-24l/RELATORIO_24L.md` §10.

## Regras comuns a todas
- **Dados:** só velas **posteriores a 2026-12-15** (prospectivas), coletadas depois do registro, nunca antes usadas; o arquivo é lacrado (sha256) antes da avaliação. O teste oficial, as sombras e o V3 permanecem intocados.
- **Custos totais:** 0,15% por lado (0,10% taxa + 0,05% deslizamento) como caso-base; **sensibilidade obrigatória** com 0,25% por lado. Resultado líquido sempre; bruto só como diagnóstico.
- **Execução:** decisão no fechamento, ordem na abertura seguinte (como `palacio.coletivo.replay`).
- **Controle de sobreajuste:** parâmetros fixados abaixo, **sem otimização**; 1 execução por hipótese; controle aleatório com mesma frequência, durações e taxas (≥ 1.000 sorteios, semente 20270101); reporte do número de testes e Sharpe deflacionado (Bailey e López de Prado, 2014) com N = total de testes de todo o laboratório (≥ 130 anteriores + 3 hipóteses = 133; se contarmos os 6 testes por ativo, o valor seria 136 — a diferença não altera as conclusões esperadas, mas o número a usar na execução é **136**, o mais conservador).
- **Número de testes:** 3 hipóteses × 2 ativos (BTC, ETH) = **6 testes**. Significância com Holm sobre os 6 (α = 0,05).
- **Tamanho mínimo:** ≥ 100 operações fechadas **e** ≥ 180 dias; abaixo disso o veredito é **INCONCLUSIVO**, nunca aprovado. (Para H2, com giro baixo, a exigência de 100 operações pode exigir mais de 180 dias; se não houver, é inconclusivo.)
- **Reprovação por padrão:** a hipótese só é aprovada se **todos** os critérios dela forem cumpridos.

## H-A: a expectativa bruta da tendência horária é zero (hipótese nula; exige dados novos)
- **Justificativa econômica:** em mercado líquido e competitivo, regras públicas simples de tendência de 1 h não deveriam ter vantagem após custos; 24-L e o controle local indicam bruto indistinguível de zero.
- **Regra:** `sma_20_50` em velas de 1 h, BTC e ETH (parâmetros do `replay.py`).
- **Aprovação da hipótese nula:** IC95% bootstrap do bruto médio por operação contém 0 **e** líquido médio < 0. (Falha da nula, isto é, achado positivo, exige: bruto médio > custo de ida e volta de 0,30% **e** p ajustado de Holm < 0,05.)
- **Drawdown:** reportar; nenhuma aprovação de estratégia é derivada de H-A.
- **Estabilidade:** sinal do líquido igual em ≥ 4 de 6 blocos mensais não sobrepostos.
- **Dados novos exigidos:** sim.

## H-B: horizonte maior com giro menor melhora a razão vantagem/custo (exige dados novos)
- **Justificativa econômica:** o custo por operação é fixo (0,30%), então reduzir operações dilui o custo; a literatura de momentum de séries temporais (Moskowitz et al., 2012; Liu e Tsyvinski, 2021) reporta persistência em horizontes de semanas a meses, não de horas.
- **Regra (fixa):** `sma_20_50` calculada em velas **diárias** (equivalente de 20/50 dias), BTC e ETH, mesma execução na abertura seguinte. O sinal "positivo acima de 48 h" visto antes foi em dados examinados, por isso só vale como hipótese nova.
- **Aprovação (todas):** retorno líquido > 0 **e** > comprar e manter ajustado ao risco (Sharpe líquido maior); Sharpe líquido anualizado > 1; Sharpe deflacionado (N=133) > 0,95 de probabilidade; profit factor líquido > 1,3; **queda máxima ≤ 25%**; p ajustado de Holm < 0,05 contra o controle aleatório de mesma frequência; resultado positivo também com custo de 0,25% por lado; sinal positivo em ≥ 2 dos 3 blocos de 60 dias.
- **Dados novos exigidos:** sim (≥ 180 dias; com giro baixo, provavelmente inconclusivo em < 100 operações).

## H-C: filtro de regime lateral (volatilidade baixa e ADX baixo) muda a expectativa (exige dados novos)
- **Justificativa econômica:** em regime sem tendência, regras de seguimento de tendência pagam custo sem receber o prêmio; ficar fora (WAIT) é uma decisão de risco. Dado já visto: o regime "lateral" teve líquido +41,76 em 123 operações (RELATORIO_24L), mas é corte pós-hoc: serve só para formular, não para confirmar.
- **Regra (fixa):** `sma_20_50` 1 h, com entradas permitidas **somente quando ADX(14) de 1 h >= 20** (filtro de tendência mínima, que bloqueia o regime lateral). Direção e limiar 20 definidos antes de qualquer execução e não serão variados.
- **Aprovação (todas):** líquido médio por operação > 0 com IC95% bootstrap inferior > 0; menos operações que H-A (mesmo período) **e** líquido melhor que H-A com diferença pareada significativa (Holm); queda máxima ≤ 25%; resultado positivo com custo 0,25%; sinal positivo em ≥ 4 de 6 blocos mensais; Sharpe deflacionado (N=133) > 0,95.
- **Dados novos exigidos:** sim.

## Quais exigem dados novos
Todas as três (A, B e C). Nenhuma pode ser avaliada em dados até 2026-12-15 sem violar o pré-registro. Qualquer análise exploratória em dados antigos deve ser rotulada **exploratória** e não conta como confirmação.

## Pendência de registro
Data e hash do commit deste arquivo são o carimbo do pré-registro (o commit que o contém). Mudança posterior só por novo arquivo datado.
