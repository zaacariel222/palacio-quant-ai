# Investigação individual dos maiores prejuízos (somente simulação)

> Estado: **PRÉ-DECLARAÇÃO** (commit anterior a qualquer resultado desta investigação). Os resultados serão acrescentados abaixo, sem alterar esta seção.
> Rótulo: **EXPLORATÓRIA**. Os dados (2025-03 a 2026-12-15) já foram examinados em fases anteriores; nada aqui confirma hipótese. As hipóteses H-A/H-B/H-C de `HIPOTESES_PRE_REGISTRADAS.md` continuam exigindo dados novos.

## Pré-declaração
- **Universo:** as 429 operações de `research/fase24/auditoria_24k/OPERACOES_24K.json` (já versionado). Candles 1 h BTC/ETH locais, fora do git; corte duro: nenhuma vela com data >= 2026-12-16; nenhuma semente de holdout.
- **Seleção das piores:** N = 20, as de menor `resultado_liquido` em US$ (critério fixado antes de olhar os dados; empates por ordem de entrada).
- **Ponto no tempo (point-in-time):** na entrada T (hora cheia) só existem velas com `open_time < T` (a última é a de T−1 h; o `preco_ref_entrada` do arquivo coincide com o fechamento dela). Teste automatizado trunca as velas e exige indicadores idênticos.
- **Divisão temporal (declarada antes):** treino = entradas até 2025-12-31; teste = entradas a partir de 2026-01-01. Os limiares dos filtros são FIXOS (não ajustados no treino); o treino serve para verificar estabilidade, e a aprovação exige os dois períodos.
- **Filtros (máximo 8, nenhum outro será testado):**
  - F1 lateral: ADX(14) 1 h < 20.
  - F2 sem vantagem: ATR(14)% × sqrt(24) < 3 × custo ida e volta (0,30%).
  - F3 incerteza: ATR(14)% no percentil >= 0,80 contra as 720 h anteriores.
  - F4 sem confirmação: fechamento <= SMA(50) 1 h.
  - F5 liquidez baixa: volume das últimas 24 h < 0,8 × média 24 h das 720 h anteriores.
  - F6 horário: hora UTC de entrada em [0, 6).
  - F7 sequência improdutiva: as 3 últimas operações encerradas antes da entrada (qualquer ativo) foram perdas líquidas.
  - F8 exposição desnecessária: o outro ativo já tem posição aberta na entrada.
- **Métricas por filtro:** operações evitadas, perdas evitadas (US$), ganhos eliminados (US$ e nº), efeito líquido em US$ vs. não filtrar e vs. caixa (0), taxa de captura entre as 20 piores vs. taxa-base nas 429.
- **Controle:** bloquear, ao acaso (2.000 sorteios, semente 20261221), o mesmo número de operações no mesmo período. Como o total é negativo, qualquer bloqueio "melhora" em média; só a diferença contra o bloqueio ao acaso conta. p unilateral; correção de Bonferroni para 8 filtros (alfa 0,05/8).
- **Aprovação de um filtro (todas):** efeito líquido > 0 no treino e no teste; p ajustado < 0,05 no teste; ganhos eliminados reportados. Resultado negativo é válido e será publicado.
- **Fora do escopo:** busca de limiares, combinações além das 8, uso de dados >= 2026-12-16.
