# WAIT — Diagnóstico e contrafactuais — Quant Research Lab, Fase 05.2 (P03)

Data: 13/12/2026. Trabalhador W2.
Base: `LOSS_INVESTIGATION.md` §6.7 (WAIT permanece válido) e H13
(excesso de WAIT por filtros de risco conservadores), §7.4 (resultado
posterior e contrafactual).

## O problema

WAIT não é falha — é o defeito sem IA, o resultado de objeções do
CHALLENGER, de veto do SENTINEL, de falta de dados e de risco. Mas há
três WAITs diferentes misturados no mesmo rótulo:

1. **WAIT legítimo** — protege o capital (sem oportunidade, sem edge,
   custos maiores que o retorno, volatilidade acima do limite, veto de risco).
2. **WAIT por falha operacional** — conexão caída, dados atrasados ou
   degradados. Isto não é proteção: é algo a corrigir.
3. **WAIT por desenho** — vetos redundantes (o mesmo facto contado
   várias vezes) ou divergência sem regra de desempate.

Sem tabular os motivos, não se pode dizer se o sistema está a proteger
o capital ou parado. Este módulo faz essa tabulação, caso a caso.

## Módulos (`lab/wait/`)

| Módulo | Função |
|---|---|
| `wait_diagnosis.py` | `diagnose(WaitRecord)` → `WaitDiagnosis` (motivo, legítimo?, evidências, ação sugerida); `summarize_diagnoses()` tabula motivos por frequência — o teste de H13 |
| `counterfactual.py` | `counterfactual(...)` → `CounterfactualResult` (o que teria acontecido com a oportunidade recusada, só em simulação) |
| `test_wait.py` | 19 testes |

## Os 9 motivos (ordem de prioridade do diagnóstico)

A primeira condição verdadeira na ordem abaixo vence; a ordem está
documentada no código porque duas causas podem coexistir (ex.: dados
atrasados E veto de risco — o diagnóstico primário é o dado, porque
sem dados íntegros nem o veto pode ser avaliado).

1. `falha_conexao` — sem conexão (legítimo: **não** — falha operacional)
2. `dados_insuficientes` — incompletos, atrasados (> 60 s por defeito)
   ou degradados (legítimo: **não** — falha operacional)
3. `bloqueio_legitimo_risco` — veto do motor de risco: exposição,
   drawdown, cooldown, volatilidade (legítimo: **sim**)
4. `volatilidade_excessiva` — ATR/preço acima do limite de 8%
   (legítimo: **sim**)
5. `custos_elevados` — custo estimado >= retorno esperado
   (legítimo: **sim**)
6. `divergencia_agentes` — favoráveis vs. contrários empatados, sem
   desempate (legítimo: **sim**, mas indica falta de regra)
7. `baixa_confianca` — confiança abaixo do limiar (legítimo: **sim**)
8. `vetos_redundantes` — ≥ 3 vetos com repetições do mesmo facto
   (legítimo: **sim**, mas indica redundância H4/H20)
9. `ausencia_oportunidade` — nenhum sinal segundo os critérios
   (legítimo: **sim**)

Sem nenhum motivo registado, o diagnóstico é `ausencia_oportunidade`
com a evidência "nenhum motivo de falha registado".

## Contrafactuais — regras e aviso

- **Exclusivamente em simulação.** A operação recusada é definida só
  com dados do momento da decisão (preço de entrada no candle seguinte
  à decisão, como na arena; stop 3% / take 6% do desenho; taxa +
  slippage por perna). Os preços posteriores servem só para medir o
  resultado — nenhum parâmetro é ajustado depois de ver o resultado.
- **O contrafactual NÃO prova que a decisão estava errada.** Cada
  resultado carrega o disclaimer: uma decisão correta ex ante (sem
  edge, sem dados, com risco) pode ter um contrafactual positivo por
  sorte — e vice-versa. O contrafactual mede custo de oportunidade,
  não erro de decisão (LOSS_INVESTIGATION.md §7.4).
- Se a decisão está no fim da série (sem candle seguinte para
  executar), o resultado é `sem_execucao` com PnL `None` — nunca
  inventado.

## Testes

```bash
cd lab/wait && python3 -m unittest test_wait -v
```

**Resultado real (13/12/2026): 19 testes, OK, 0,001 s.**
Inclui: prioridade de `falha_conexao` sobre os demais motivos,
staleness de dados, cada um dos 9 motivos, resumo de frequências e
contrafactuais (take, stop, horizonte sem stop/take, SELL, sem
execução, ausência de look-ahead na entrada, entradas inválidas).

## Evidências — demonstração (dados sintéticos, seed 123)

4 WAITs de demonstração tabulados:

| Motivo | n | Legítimo |
|---|---|---|
| falha_conexao | 1 | não |
| bloqueio_legitimo_risco | 1 | sim |
| ausencia_oportunidade | 1 | sim |
| volatilidade_excessiva | 1 | sim |

Legítimos: 75%; falhas operacionais: 25%. Motivo dominante: empate
(`falha_conexao`, primeiro na ordem de desempate do resumo).
Amostra de demonstração (n=4) — **não é conclusão sobre o sistema
oficial**; o valor do módulo é o método, não estes 4 casos.

Contrafactual de demonstração (oportunidade `w3`, BUY no índice 10 da
série sintética): saída por `take_profit`, PnL líquido +5,7% — com o
disclaimer de que isto não prova que o WAIT estava errado.

## Pendências

- Aplicar o diagnóstico aos `risk_reasons` reais das ordens recusadas
  (leitura de registros, outra frente) — é o teste de H13.
- Ligar o contrafactual ao REGIME (29) para medir custo de
  oportunidade por regime.
