# Campeonato experimental (somente simulação)

> Estado: **PRÉ-DECLARAÇÃO** (commit anterior a qualquer resultado). Resultados serão acrescentados abaixo. Rótulo: **EXPLORATÓRIO** (janela já examinada); nenhum vencedor aqui vale como validação.

## Pré-declaração
- **Dados:** velas 1 h BTCUSDT e ETHUSDT locais (fora do git). Decisões de 2025-03-01 00:00 a 2026-12-15 23:00 UTC; aquecimento anterior. Corte duro < 2026-12-16; o período reservado nunca é lido.
- **Divisão temporal:** treino 2025-03-01 a 2025-12-31 (só sanidade, nada é ajustado); teste 2026-01-01 a 2026-12-15 (métrica principal).
- **Motor único:** patrimônio inicial US$ 10.000; posição = 5% do patrimônio por entrada (nocional médio da produção); máx. 10% por ativo, 30% total, 3 posições; custo 0,15% por lado (`palacio.custos`); decisão no fechamento da vela i, ordem na abertura de i+1; stop 3% e alvo 6% sobre o preço de entrada, checados no fechamento (limites de `config/risk_limits.yaml`), com cooldown de 4 h após qualquer saída; igual para todos os competidores ativos (menos comprar e manter e caixa).
- **Competidores:** originais (TREND, LEVELS, VISION, EINSTEIN, NEURAL: funções reais de `orchestrator.analysts`/`quant`, sem IA); núcleo determinístico (regra de produção: TREND em alta sem objeção de TREND/VOLUME; saída TREND em baixa); conselho Mega Brain (`coletivo.conselho.deliberar`, vozes determinísticas dos agentes, SIMULADO); aprimorados rotulados experimentais (TREND, núcleo e conselho + critérios de `nao_operar`); referências: caixa, comprar e manter, SMA 20/50, Donchian 20/10, controle aleatório (20 sementes fixas).
- **Contribuição individual:** valor de coalizão = retorno líquido no teste do conselho com apenas os agentes da coalizão; Shapley exato (determinístico) e remoção de um por vez.
- **Intervalos:** bootstrap em blocos (7 dias) sobre retornos diários, 2.000 reamostragens, semente fixa.
- **Critério de vencedor (pré-declarado):** o IC95% da diferença de retorno no teste contra o caixa **e** contra o melhor controle (maior retorno no teste entre referências e média dos controles aleatórios) deve excluir 0, com sinal positivo. Caso contrário: **sem vencedor**.
