# STRATEGY COMPARISON — Comparação de Estratégias na Quant Arena

**QUANT RESEARCH LAB — Palácio Quant AI** · Isaac Ariel (Palácio Digital, GitHub `zaacariel222`) · 13/12/2026 — FASE 05

> **Resultado real dos testes unitários:** `python3 -m unittest -v` em `quant-arena/` — **31 testes, todos passaram (OK, 0,580 s)** em 13/12/2026.
>
> **Branch:** `muse/quant-research-lab` **existe**, criada a partir de `main b1ca974` em 13/12/2026. Este trabalho continua só em `~/workspace/quant-research-lab/` (staging); **nenhum push foi feito**.
>
> **Aviso central — leia antes da tabela:** todos os valores abaixo foram **realmente calculados** por `quant-arena/run_experiment.py` sobre **dados sintéticos determinísticos** (seeds fixas). Não são dados reais, não são dados da Binance, e **nenhum valor é evidência de rentabilidade real**. Células sem valor calculado estão marcadas como **não calculado / não verificado** — nenhum número foi inventado.

---

## 1. Método do experimento

- **Código:** `quant-arena/run_experiment.py` (Python puro, stdlib, sem rede). Reprodução: `cd quant-arena && python3 run_experiment.py`.
- **Capital:** 10.000 USDT por experimento. **Custos:** taxa 0,1% + slippage 0,05% por operação, em todos os runs. Posição 0 (caixa) ou 1 (100% comprado); execução do sinal no preço do período seguinte (sem look-ahead).
- **Períodos distintos (n = 252 cada, dados sintéticos):**
  - **A — alta:** `generate_prices(drift=+0,001, vol=0,02, seed=42)`.
  - **B — regimes:** `generate_regime_prices(seed=7)` (alta → lateral → queda).
  - **C — queda:** `generate_prices(drift=−0,001, vol=0,02, seed=99)`.
  - Volumes sintéticos: `generate_volumes(seed=11)`, usados só pela estratégia de volume.
- **Fora da amostra (OOS):** últimos 30% de cada série (76 períodos), com parâmetros fixos — nenhuma otimização foi feita no trecho de teste. Os parâmetros de todas as estratégias foram fixados **antes** dos experimentos e são arbitrários (janelas 10/30/20, limiares 0,5 desvio, Donchian 20, momentum 20, volume 1,5× a média de 20).
- **Walk-forward:** cada série dividida em 4 janelas sequenciais de 63 períodos; cada estratégia roda em cada janela com capital reiniciado em 10.000 USDT.
- **Controle de sobreajuste:** nenhum parâmetro foi ajustado após ver resultados; 9 estratégias × 3 períodos foram testadas e **todas** são reportadas (sem selecionar só as que "ficaram boas"); a regra do vencedor de `QUANT_ARENA.md` §8 é aplicada no §5.
- **Sharpe/Sortino:** sem anualização (`periods_per_year=1`); taxa livre de risco 0. IC 95% = bootstrap determinístico (seed 42, 1.000 reamostragens) da média dos retornos por período, sobre o período total.
- **Limitação conhecida:** o período A tem drift positivo embutido no gerador (+0,1% por período) e o C, drift negativo — por isso `buy_and_hold` lucra muito em A e perde muito em C. Isso é artefato do gerador sintético, não comportamento de mercado.

## 2. Tabela comparativa — período total e fora da amostra

Retorno líquido e drawdown em %; expectativa em USDT por trade; custos em USDT; IC 95% em fração por período.

### Período A — alta sintética (n = 252)

| Estratégia | Ret. líq. total | Ret. líq. OOS (30%) | DD máx. | Acerto | Profit Factor | Sharpe | Sortino | Expectativa | Nº ops. | Custos | IC 95% média retorno |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| buy_and_hold | 108,17% | 14,36% | 11,17% | 100,00% | inf | 0,16 | 0,26 | 10.817,41 | 1 | 46,27 | [0,0006; 0,0055] |
| tendência (SMA 10/30) | 29,57% | −6,21% | 12,29% | 50,00% | 1,93 | 0,07 | 0,12 | 164,27 | 18 | 616,75 | [−0,0008; 0,0032] |
| reversão à média | 16,96% | −2,21% | 6,50% | 80,00% | 7,41 | 0,09 | 0,15 | 339,26 | 5 | 168,84 | [−0,0003; 0,0016] |
| rompimento (Donchian 20) | 65,43% | 3,59% | 11,72% | 66,67% | 13,82 | 0,12 | 0,19 | 2.180,84 | 3 | 97,94 | [−0,0000; 0,0044] |
| momentum (20) | 58,98% | 9,27% | 13,07% | 66,67% | 5,00 | 0,11 | 0,18 | 655,30 | 9 | 329,07 | [−0,0002; 0,0043] |
| volatilidade | 51,30% | −1,07% | 9,96% | 62,50% | 4,52 | 0,13 | 0,23 | 320,61 | 16 | 603,39 | [0,0001; 0,0034] |
| volume | 89,03% | 0,00% | 8,57% | 100,00% | inf | 0,18 | 0,31 | 2.225,81 | 4 | 157,73 | [0,0008; 0,0046] |
| combinada (2 de 3) | 74,50% | 9,00% | 11,72% | 83,33% | 15,60 | 0,13 | 0,22 | 1.241,66 | 6 | 210,67 | [0,0002; 0,0047] |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00 | 0,00 | 0,00 | 0,00 | 0 | 0,00 | [0,0000; 0,0000] |

Nota: volume com 0,00% no OOS de A = **0 sinais e 0 trades no trecho de teste** (ficou em caixa); verificado separadamente.

### Período B — regimes (alta / lateral / queda) (n = 252)

| Estratégia | Ret. líq. total | Ret. líq. OOS (30%) | DD máx. | Acerto | Profit Factor | Sharpe | Sortino | Expectativa | Nº ops. | Custos | IC 95% média retorno |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| buy_and_hold | 22,34% | 12,34% | 14,70% | 100,00% | inf | 0,05 | 0,07 | 2.234,31 | 1 | 33,38 | [−0,0013; 0,0033] |
| tendência (SMA 10/30) | −16,04% | −6,47% | 17,57% | 37,50% | 0,43 | −0,06 | −0,08 | −100,27 | 16 | 451,25 | [−0,0020; 0,0006] |
| reversão à média | 38,31% | 21,61% | 12,58% | 80,00% | 5,38 | 0,11 | 0,17 | 383,07 | 10 | 349,07 | [−0,0001; 0,0029] |
| rompimento (Donchian 20) | −10,49% | 0,98% | 14,70% | 40,00% | 0,39 | −0,03 | −0,03 | −209,74 | 5 | 140,60 | [−0,0021; 0,0013] |
| momentum (20) | −9,49% | −6,82% | 17,56% | 50,00% | 0,63 | −0,02 | −0,03 | −67,76 | 14 | 398,29 | [−0,0021; 0,0016] |
| volatilidade | −10,49% | −3,07% | 15,10% | 45,45% | 0,68 | −0,02 | −0,03 | −47,67 | 22 | 627,41 | [−0,0021; 0,0016] |
| volume | 10,62% | 6,74% | 12,02% | 80,00% | 5,56 | 0,04 | 0,05 | 212,48 | 5 | 153,75 | [−0,0012; 0,0022] |
| combinada (2 de 3) | −10,35% | 1,85% | 14,79% | 22,22% | 0,48 | −0,03 | −0,03 | −115,03 | 9 | 250,39 | [−0,0020; 0,0013] |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00 | 0,00 | 0,00 | 0,00 | 0 | 0,00 | [0,0000; 0,0000] |

### Período C — queda sintética (n = 252)

| Estratégia | Ret. líq. total | Ret. líq. OOS (30%) | DD máx. | Acerto | Profit Factor | Sharpe | Sortino | Expectativa | Nº ops. | Custos | IC 95% média retorno |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| buy_and_hold | −46,06% | −11,27% | 48,22% | 0,00% | 0,00 | −0,12 | −0,15 | −4.605,79 | 1 | 23,10 | [−0,0046; 0,0001] |
| tendência (SMA 10/30) | −14,94% | 0,00% | 16,33% | 28,57% | 0,06 | −0,08 | −0,10 | −213,38 | 7 | 192,29 | [−0,0016; 0,0002] |
| reversão à média | −28,78% | −8,82% | 31,06% | 42,86% | 0,24 | −0,08 | −0,10 | −411,13 | 7 | 192,59 | [−0,0031; 0,0009] |
| rompimento (Donchian 20) | −29,80% | −6,13% | 30,01% | 0,00% | 0,00 | −0,14 | −0,16 | −745,00 | 4 | 99,98 | [−0,0027; −0,0001] |
| momentum (20) | −20,55% | −6,92% | 20,55% | 18,18% | 0,14 | −0,08 | −0,10 | −186,80 | 11 | 294,95 | [−0,0022; 0,0004] |
| volatilidade | −27,59% | −7,70% | 30,53% | 47,06% | 0,35 | −0,08 | −0,11 | −162,31 | 17 | 424,16 | [−0,0030; 0,0005] |
| volume | −32,22% | −9,72% | 37,73% | 40,00% | 0,12 | −0,09 | −0,12 | −644,42 | 5 | 116,49 | [−0,0033; 0,0004] |
| combinada (2 de 3) | −21,40% | −6,13% | 21,64% | 0,00% | 0,00 | −0,10 | −0,11 | −305,73 | 7 | 183,78 | [−0,0022; 0,0003] |
| caixa (wait_only) | 0,00% | 0,00% | 0,00% | 0,00% | 0,00 | 0,00 | 0,00 | 0,00 | 0 | 0,00 | [0,0000; 0,0000] |

## 3. Walk-forward — 4 janelas sequenciais por período

Retorno líquido médio por janela (após custos), pior janela e nº de janelas positivas.

| Estratégia | A — média | A — pior | A — pos. | B — média | B — pior | B — pos. | C — média | C — pior | C — pos. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| buy_and_hold | 18,93% | 10,97% | 4/4 | 5,22% | −2,29% | 3/4 | −13,87% | −19,68% | 0/4 |
| tendência (SMA 10/30) | 2,37% | −8,41% | 2/4 | −3,32% | −6,47% | 1/4 | −0,39% | −2,86% | 1/4 |
| reversão à média | 2,22% | −2,21% | 2/4 | 6,08% | 1,53% | 4/4 | −3,43% | −9,73% | 1/4 |
| rompimento (Donchian 20) | 6,38% | −0,60% | 3/4 | 0,12% | −3,57% | 2/4 | −4,46% | −9,64% | 0/4 |
| momentum (20) | 9,33% | −1,64% | 3/4 | 0,85% | −0,91% | 3/4 | −2,44% | −4,62% | 0/4 |
| volatilidade | 8,50% | 1,14% | 4/4 | −0,72% | −3,77% | 1/4 | −0,54% | −4,73% | 2/4 |
| volume | 12,16% | 0,00% | 3/4 | 0,88% | −2,33% | 2/4 | 0,12% | −9,72% | 3/4 |
| combinada (2 de 3) | 8,92% | 2,73% | 4/4 | −1,14% | −4,48% | 2/4 | −2,79% | −6,68% | 0/4 |
| caixa (wait_only) | 0,00% | 0,00% | 0/4 | 0,00% | 0,00% | 0/4 | 0,00% | 0,00% | 0/4 |

Leitura: nenhuma estratégia tem média positiva nos três períodos **e** maioria de janelas positivas nos três. Reversão à média é 4/4 em B, mas 1/4 em C; volume tem média positiva nos três, mas de apenas 0,12% em C com pior janela de −9,72% — ruído, não consistência.

## 4. Custos líquidos e choque de custos (período B)

Retorno líquido total no período B, com custos padrão vs. custos dobrados (taxa 0,2% + slippage 0,1% por operação). Custos totais do período total já constam nas tabelas do §2.

| Estratégia | Base | Custos dobrados |
|---|---:|---:|
| buy_and_hold | 22,34% | 21,98% |
| tendência (SMA 10/30) | −16,04% | −19,99% |
| reversão à média | 38,31% | 34,21% |
| rompimento (Donchian 20) | −10,49% | −11,82% |
| momentum (20) | −9,49% | −13,22% |
| volatilidade | −10,49% | −16,22% |
| volume | 10,62% | 8,97% |
| combinada (2 de 3) | −10,35% | −12,75% |
| caixa (wait_only) | 0,00% | 0,00% |

Custos pesam mais onde há giro: tendência pagou 616,75 USDT em A (18 trades) e volatilidade 627,41 USDT em B (22 trades), contra 46,27 USDT de `buy_and_hold` em A (1 trade). Nenhuma inversão de sinal no choque de custos altera a conclusão do §5 — as estratégias perdedoras continuam perdedoras e nenhuma passa a superar caixa e `buy_and_hold` fora da amostra em todos os períodos.

## 5. Conclusão — declaração expressa

**Nenhuma estratégia mostrou vantagem estatística após custos nestes testes sintéticos.**

Aplicando a regra do vencedor (`QUANT_ARENA.md` §8):

1. **Superar caixa e `buy_and_hold` fora da amostra em todos os períodos:** nenhuma. Em C, o caixa (0,00%) supera **todas** as estratégias ativas no OOS (a melhor, tendência, empata em 0,00% por ficar fora do mercado); em A, `buy_and_hold` (14,36% no OOS) supera todas as ativas; em B, reversão à média (21,61%) supera `buy_and_hold` (12,34%), mas perde em A (−2,21% vs. 14,36%) e em C (−8,82% vs. −11,27% — ainda negativa).
2. **IC 95% que não inclua zero:** no período B, **todos** os ICs incluem zero; em C, quase todos incluem zero (rompimento é inteiramente negativo, [−0,0027; −0,0001] — desvantagem, não vantagem). Em A, alguns ICs excluem zero, mas são in-sample e decorrem do drift positivo embutido no gerador — e o desempenho OOS correspondente não se sustenta (ex.: tendência: IC total inclui zero e OOS é −6,21%).
3. **Consistência entre janelas:** nenhuma estratégia é positiva na maioria das janelas nos três períodos (§3).
4. **Robustez a custos:** o choque de custos não cria nenhum vencedor (§4).

**Portanto, a arena não tem vencedor nesta rodada.** O resultado mais robusto do experimento é negativo: as estratégias ativas testadas não demonstraram vantagem sobre o caixa depois de custos quando o regime muda — e `buy_and_hold` só "vence" em A por artefato do drift sintético, perdendo 46,06% em C com drawdown de 48,22%.

## 6. O que não foi calculado / não verificado

- **Monte Carlo:** não calculado nesta rodada — **não verificado**. Previsto no procedimento (`QUANT_ARENA.md` §7), a executar antes de qualquer conclusão definitiva.
- **Reserva de dados inéditos para validação final:** não aplicada — **não verificado**. Os três períodos foram todos usados na comparação; não há trecho intocado reservado.
- **Dados reais / Binance:** não utilizados, não verificados — fora do escopo desta fase.
- **Testes de significância formais (p-valor):** não calculados — **não verificado**; a avaliação de vantagem usou apenas IC bootstrap e consistência OOS/walk-forward.
- **Sensibilidade a parâmetros (±20–50%):** não calculada — **não verificado**.

Enquanto esses itens estiverem pendentes, a conclusão do §5 é "sem evidência de vantagem nestes testes sintéticos", e não uma afirmação sobre qualquer estratégia real.

## 7. Arquivos

- Experimento: `quant-arena/run_experiment.py` · Motor: `quant-arena/arena.py` · Estratégias: `quant-arena/strategies.py` · Métricas: `quant-arena/metrics.py` · Dados sintéticos: `quant-arena/data.py` · Testes: `quant-arena/test_arena.py` (31 testes, OK).
- Método: `QUANT_ARENA.md` · Validação: `SCIENTIFIC_VALIDATION.md`.
