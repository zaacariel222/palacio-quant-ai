# Investigação de prejuízos e do WAIT excessivo (SHERLOCK)

Ambiente: simulação, sem dinheiro real. Fontes: `data/agent_history.db`,
`data/audit.jsonl`, `data/wallet.db`, `data/service_status.json` do backend
(leitura somente), código em `src/agents/implementations.py` e replay na
QUANT ARENA sobre 1.000 candles 1h reais da Binance (BTC/ETH/SOL).

## Fato central

Não há prejuízo realizado: a carteira virtual permanece em **10.000 USDT,
0 operações, drawdown 0%**. O problema é o oposto — **100% das 38 decisões
auditadas foram WAIT** em 55 ciclos registrados. O custo é de oportunidade e
de aprendizado: o caminho de execução (ordem → fill → fechamento) nunca foi
exercitado em operação contínua, só em testes unitários.

## Evidências numéricas

| Métrica | Valor |
|---|---|
| Ciclos registrados | 55 |
| Decisões WAIT | 38/38 (100%) |
| Operações executadas | 0 |
| Registros de agente sem sinal direcional | 973/1.296 (75,1%) |
| Agentes que emitem sinal direcional | 6 de 24 |
| Integridade dos dados (verificação) | OK (desvio de relógio ≈1,2 s) |
| Erros de agente registrados | 0 |

## Causa estrutural (confirmada no código e em replay)

A decisão executável depende de **um único caminho conjuntivo**:

```
BUY somente se  TREND.aligned_up  E  RSI_14 < 70  E  GUARDIAN != BLOCK
```

- `aligned_up` exige que 15m, 1h, 4h e 1d estejam **todos** em alta
  (EMA9 > EMA21 em cada período). É uma condição rara: no replay de 1.000
  candles 1h do BTC, a porta completa ficou aberta em **14 candles (1,4%)**,
  gerando 2 operações simuladas.
- Não existe caminho de venda a descoberto nem de entrada por outros
  departamentos: ORACLE, PULSE, LEVIATHAN, MACRO, EINSTEIN, CHRONOS e
  MULTIVERSE produzem evidências que **não alteram** a porta. NEURAL — o
  agente com melhor acurácia medida (72,2%, p=0,0015) — também não participa
  da decisão.
- Ablation (BTC, 1.000 candles): remover o TREND abre a porta em 96,3% dos
  candles e o resultado simulado cai para −38,8% (drawdown 48,4%) — ou seja,
  **a porta é hoje a principal proteção de capital**, mas ao custo de quase
  nunca operar. Remover RSI ou GUARDIAN muda 2 e 0 decisões,
  respectivamente, nesta janela: são componentes quase inertes no regime
  observado. Relaxar para maioria (2 de 3 períodos) gera 10 operações e
  −15,5%: mais atividade, pior resultado nesta janela de baixa.

## Sinais dos agentes (janela de 55 ciclos)

| Agente | Sinais resolvidos | Acurácia | p-valor binomial | Leitura |
|---|---|---|---|---|
| 14_NEURAL | 54 | 72,2% | 0,0015 | único significativamente acima do acaso |
| 03_PULSE | 33 | 45,5% | 0,73 | indistinguível do acaso |
| 06_VISION | 54 | 35,2% | 0,040 | abaixo do acaso |
| 13_MULTIVERSE | 54 | 22,2% | 0,0001 | significativamente **anti**-preditivo nesta janela |
| 07_TREND | 20 | 0,0% | <0,0001 | 0/20: todos os sinais de baixa precederam alta |
| 21_STRATEGIST | 0 resolvidos | — | — | emite sinal, nunca resolvido (sempre neutro) |

Redundância: correlação de sinais **VISION × TREND = +1,0** e
**PULSE × TREND = −1,0** — na prática, os três expressam a mesma direção de
EMA com sinais opostos; não são três evidências independentes.

## Problemas de medição encontrados

1. **Resolução de resultados sem horizonte fixo**: `resolve_outcomes` resolve
   todos os sinais pendentes contra o preço do ciclo seguinte, qualquer que
   seja a idade do sinal. Sinais neutros (0) nunca são resolvidos, o que
   distorce denominadores de acurácia entre agentes.
2. **Amostra pequena e regime único**: 55 ciclos em ~2 dias, com BTC entre
   47,8 mil e 48,6 mil USDT. Acurácias de 0% e 22% refletem também o regime
   (reversões de curto prazo contra a tendência), não necessariamente
   inversão de sinal — mas 0/20 (p≈2×10⁻⁶ sob moeda honesta) exige
   investigação de horizonte: o sinal de tendência multiperíodo é avaliado
   contra o movimento do ciclo seguinte, horizonte curto demais para a
   hipótese do agente.
3. **Custos não são a causa do WAIT**: nenhuma operação foi tentada e
   recusada por custo; a carteira nem chegou a propor ordem.

## O que NÃO foi encontrado

- Dados desatualizados: não — verificação de integridade OK, WebSocket
  saudável, candles contínuos (ARGUS: conjuntos íntegros).
- Erros de cálculo de rentabilidade: não aplicável (0 operações; ledger
  reconciliado em 10.000 USDT).
- Falhas de comunicação entre agentes: não — 1.296 registros completos,
  0 erros; o gargalo é a **regra de agregação**, não a comunicação.

## Conclusão

O sistema não perde dinheiro porque quase nunca decide operar; e quase
nunca decide operar porque a decisão é uma conjunção rígida dominada por um
único agente (TREND), ignorando os demais 23 — inclusive o único com
acurácia significativamente positiva (NEURAL). A correção não é forçar
operações: é redesenhar a agregação (ver CLAUDE_RECOMMENDATIONS.md) e
validá-la na Arena com holdout antes de qualquer promoção.
