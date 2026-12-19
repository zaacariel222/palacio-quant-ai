# 24-W — protocolo fixado ANTES de qualquer versão V2 (19/12/2026)

Tudo experimental. Os módulos de produção (`orchestrator/analysts.py`, `quant/neural.py`) **não são alterados**. Nenhum dado a partir de 16/12/2026. Sem chamada de IA.
Todo o histórico já foi examinado por fases anteriores: **nenhum resultado aqui prova rentabilidade**.

## Regras comuns
* Causalidade: a decisão no instante t usa somente velas fechadas até t. Teste obrigatório: alterar o futuro não muda a decisão.
* No máximo **3 hipóteses por agente**, escritas no relatório do agente antes de olhar o resultado no período de avaliação. Todas são relatadas, inclusive as que falharem.
* Parâmetros são escolhidos só no desenvolvimento. O período de avaliação é usado uma vez, para as versões finais.
* V1 e V2 pelos mesmos casos, custos e períodos. Proporções com intervalo de Wilson de 95%.
* O auditor usará **variações de teste não divulgadas** (outras distribuições, outros tamanhos de pico, outras sementes).

## NEURAL V2 — `src/palacio/aprimoramento/neural_v2.py`
`analisar(closes: list[float]) -> dict` com chaves: `vantagem` (bool), `abster` (bool), `prob_alta` (float ou None; None quando abster), `acerto_fora`, `base_fora`, `ic95_diferenca` ([inf, sup] ou None), `p` (float ou None), `sobreajuste` (bool), `motivo` (str).
| Critério | Exigido |
|---|---|
| Falsa vantagem em séries sem previsibilidade (passeio gaussiano, caudas pesadas, volatilidade agrupada, com deriva), ≥ 1000 séries no total | limite SUPERIOR do IC95 ≤ 5%, e nenhuma família com estimativa > 5% |
| Detecção de vantagem plantada (AR(1) φ = 0,2; 1000 retornos) | ≥ 80% (relatar também φ = 0,05; 0,1; 0,3) |
| Abstenção com amostra insuficiente (< 150) | 100% |
Desenvolvimento: sementes 0–99999. Sementes ≥ 1.000.000 são da auditoria.

## TREND V2 — `src/palacio/aprimoramento/trend_v2.py`
`sinal(candles: list[Candle]) -> "BUY" | "SELL" | "WAIT"` sobre a última vela fechada (usa no máximo as últimas 300).
| Critério | Exigido |
|---|---|
| Cenários diários da 24-V, partição validação: direção em tendência | ≥ 80% |
| Idem: abstenção (WAIT) em lateralização | ≥ 50% |
Financeiro (BTC e ETH 1 h; desenvolvimento **antes de 01/03/2025**; avaliação 01/03/2025 a 12/12/2026): compra quando o sinal é BUY e está fora; vende quando é SELL; custo de 0,15% por lado; execução na abertura seguinte (`aprimoramento/centro.py`). Relatar resultado líquido, operações, queda máxima, contra V1, caixa e comprar-e-manter. "Melhorou" = líquido maior que o V1 nos dois ativos. **"Vantagem demonstrada" só com líquido > 0 nos dois e intervalo da média por operação acima de zero.**
Investigar as 349 saídas por TREND (`research/fase24/auditoria_24k`): o que as distingue, sem usar o futuro na regra.

## VOLUME V2 — `src/palacio/aprimoramento/volume_v2.py`
`sinais(candles: list[Candle]) -> set[str]` dentre: `pico_anormal`, `colapso`, `divergencia`, `liquidez_insuficiente`, `padrao_suspeito`, `rompimento_sem_confirmacao`. `padrao_suspeito` é anomalia, **nunca** manipulação comprovada.
| Critério (partição validação) | Exigido |
|---|---|
| Pico seguido de colapso (simulação da 24-V) marcado como `padrao_suspeito` | ≥ 80% |
| Pico de volume injetado marcado como `pico_anormal` | ≥ 90% |
| Liquidez baixa (natural e simulada) marcada | ≥ 90% |
| `padrao_suspeito` em movimentos legítimos (tendência de alta, rompimento verdadeiro, lateralização) | limite superior do IC95 ≤ 5% |
