# M8 Missão 4: Mega Brain (24 agentes) contra sistemas simples, em condições equivalentes

Branch `claude/m8-pesquisa-grok`. SIMULAÇÃO; nenhuma chamada paga, nenhuma rede, nenhuma IA. Pré-registro congelado antes do código (`PRE_REGISTRO_M8.md` §4, SHA-256 `7c9914b3...2ed8`; arquitetura B, janelas, família de 5 testes e regras de decisão fixadas sem olhar resultado). Resultados: `dados/m8_mega_brain.json` (duas execuções, SHA-256 idêntico). Código: `research/homologacao/m8_pesquisa/gk_mega.py`.

## Conclusão primeiro
1. **A inteligência coletiva com IA (A) NÃO PODE ser comparada: NÃO VERIFICADO.** Seis agentes de IA não têm sinal histórico e sete não têm sinal direcional; só existe o resultado real do sistema original (−US$ 743,51; −7,44% se capital US$ 10.000; 429 operações; 2025-03→2026-12), sem série diária de patrimônio, portanto sem teste pareado.
2. **O conselho determinístico sem IA reconstruível (C, 4 vozes de código) perdeu: −20,0% líquido em W2 contra +63,4% da referência simples (TSMOM 30) e 0% do caixa**; custo US$ 1.745,66 em 121 operações. Não justifica a complexidade (T3: p Holm 1,0).
3. **A arquitetura simplificada de 6 módulos (B) não justifica complexidade sobre a referência simples D1:** Sharpe igual em W1 (1,26 contra 1,26), retorno líquido muito menor (+746,9% contra +4 629,9%), com **drawdown bem menor (−19,7% contra −49,1%)** porque opera com menos da metade da exposição (24,1% contra 55,4%). Contra o B&H de mesma exposição não há vantagem (T5: −0,11 pb/dia, p Holm 1,0). B é uma **redução de risco por menor exposição, não alfa**.
4. Regras de decisão pré-registradas: B justifica sobre D? **NÃO**. C justifica? **NÃO**. A com IA justifica o custo? **NÃO VERIFICADO**.

## Sistemas e janelas (condições equivalentes: mesmos candles, motor, custos oficiais, capital US$ 10.000, 2 bolsos 50/50, execução em d+1)
* **W1** 2019-01-31→2026-12-14 (2.875 dias): B, D, E. **W2** 2025-03-01→2026-12-14 (654 dias): A (agregado), B, C, D, E.
* **A** completo (24 agentes): ver acima; NÃO VERIFICADO. **B** 6 módulos: M1 dados; M2 sinal `ret30 > 0`; M3 filtro de regime `close > SMA200`; M4 dimensionamento `min(1, 40%/vol20)` com banda de 10 pp (parâmetros de H-LF2); M5 risco independente (alvo 0 se queda > 25% da máxima de 30 dias, só preço); M6 execução simulada. Módulo de IA: ausente (seria NÃO VERIFICADO). **C** conselho de código reconstruído do cache local de sinais reais (TREND, VOLUME, EINSTEIN, NEURAL; regra `regra_conselho`), reexecução igual ao publicado (−19,9956%). **D1** TSMOM 30 (limiar 0); **D2** comprar e manter 50/50. **E** caixa.

## Resultados (cenário oficial)
| Sistema | W | Retorno líq. % | Bruto % | Queda máx. % | Sharpe | Ops | Expo. média % | Custos US$ |
|---|---|---|---|---|---|---|---|---|
| B (6 módulos) | W1 | 746,9 | 899,0 | −19,7 | 1,26 | 125 | 24,1 | 6 740 |
| D1 TSMOM 30 | W1 | 4 629,9 | 6 425,6 | −49,1 | 1,26 | 219 | 55,4 | 70 180 |
| D2 B&H 50/50 | W1 | 1 212,3 | n/d | −77,1 | 0,83 | 2 | 100 | 212 |
| B&H exposição equiv. a B | W1 | 292,4 | n/d | −70,2 | 0,60 | 2 | 74,6 | 51 |
| E caixa | W1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B | W2 | +31,3 | +34,3 | −13,0 | 0,97 | 16 | 21,3 | 280 |
| C conselho determinístico | W2 | −20,0 | −4,4 | −32,8 | −0,59 | 121 | 17,3 | 1 746 |
| D1 TSMOM 30 | W2 | +63,4 | +76,2 | −38,5 | 0,96 | 52 | 48,9 | 1 081 |
| D2 B&H 50/50 | W2 | −42,4 | n/d | −69,2 | −0,27 | 2 | 100 | 24 |
| B&H exposição equiv. a B | W2 | −9,0 | n/d | −22,5 | −0,36 | 2 | 22,5 | 5 |
| A sistema original real | W2 (agregado) | −7,44 se US$ 10.000 | bruto −US$ 135,58 | n/d | n/d | 429 | n/d | 607,93 |
| E caixa | W2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
Observações: (i) em W2 a janela é curta (21 meses) e dominada por mercado em queda; B&H 50/50 perdeu 42,4%; (ii) "B&H de mesma exposição" usa fração inicial igual à exposição média da estratégia; a fração efetiva deriva para cima com a valorização (74,6% em W1), o que é generoso ao B&H; (iii) A (original) e C usam janelas e carteiras diferentes e **não são comparáveis em pareado**: A tem execução e dimensionamento próprios, não reproduzidos aqui; só a ordem de grandeza (ambos negativos, custos de giro) é informativa.

## Inferência (diferença de retorno diário líquido médio; bootstrap estacionário, bloco 20, 5.000, semente 20261223; Holm sobre 5 testes)
| Teste | Dif. (pb/dia) | IC95% | p / p Holm |
|---|---|---|---|
| T1 B − D1 (W1) | −8,38 | (−15,57; −1,71) | 0,994 / 1,000 |
| T2 B − D1 (W2) | −4,58 | (−15,29; +5,90) | 0,800 / 1,000 |
| T3 C − D1 (W2) | −12,12 | (−27,91; +1,83) | 0,954 / 1,000 |
| T4 B − C (W2) | +7,54 | (−0,61; +16,43) | 0,034 / 0,172 |
| T5 B − B&H equiv. (W1) | −0,11 | (−7,78; +7,52) | 0,539 / 1,000 |
Descritivos fora do Holm: B − caixa em W1 +8,21 pb (3,13; 13,67; p 0,0016); em W2 +4,59 (−2,35; 12,52; p 0,105); D1 − B&H equiv. a B (W1) +8,28 (1,95; 14,97); C − caixa (W2) −2,95 (−10,0; +5,27). Sharpe deflacionado em W1 (N = 164 / 300): B 0,800 / 0,739; D1 0,797 / 0,738 (nenhum passa 0,95).
Leitura: nenhum sistema complexo vence o simples; B reduz risco (drawdown e pior fase) com o preço de abrir mão do retorno. B só bate C em W2 de forma nominal (p bruto 0,034), que não sobrevive a Holm (0,172).

## O custo da complexidade
| Sistema | Módulos/agentes | Parâmetros livres | Custo de IA citado |
|---|---|---|---|
| D1 | 1 regra | 1 (L = 30) | 0 |
| B | 6 módulos | 7 (L, SMA, vol-alvo, janela de vol, banda, janela e limite do disjuntor) | 0 |
| C | 4 vozes de código de 24 agentes | internos de cada voz (não contabilizados) | 0 |
| A | 24 agentes (6 de IA) | não contabilizados | ≈ US$ 2,8/mês projetado (~10% do custo fixo), 0 decisões mudadas em 36 h (`COMPLEXIDADE.md`) |
Custo computacional dos 24 agentes: ~118 ms por ciclo de 1 ativo (`COMPLEXIDADE.md`), irrelevante em dinheiro; o custo relevante é o de IA e o de manutenção.

## O que falta para decidir A contra B/C/D (evidências exatas)
1. **Votos históricos reais, gravados na hora, de ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS** (contrato de exportação em `bf_agentes.contrato_exportacao`); só existem dados prospectivos (≥ 2026-12-16), sem retroalimentação.
2. **Sinais direcionais de CHRONOS, MULTIVERSE, ATLAS, SENTINEL, GUARDIAN, CAPITAL e SHIELD** (sem sinal próprio) e dos demais agentes sem série histórica: NÃO VERIFICADO.
3. **Série diária de patrimônio do sistema original** (hoje só 429 operações e totais) para teste pareado.
4. **Poder estatístico:** em 30/60/90 dias prospectivos o poder para Sharpe verdadeiro 1 é de 1,8% a 2,9% (`RENTABILIDADE_M5.md` §7); decidir A contra D exige ≥ 365 dias e, para 80% de poder, anos.
5. **Slippage medido** (hoje estimado) e custo de IA por decisão no mesmo período.

## Limitações
Exploratório (todo o histórico já foi consultado); BTC/ETH com viés de sobrevivência; W2 curta; C só com 4 vozes de código (a versão de 6 vozes consta em `dados/baixa_frequencia_agentes.json`, descritiva); parâmetros de B (SMA 200, 25%) são escolhas únicas declaradas e não otimizadas; premissa iid no Sharpe deflacionado; sem dados prospectivos.
