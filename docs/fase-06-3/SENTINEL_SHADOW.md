# SENTINEL proporcional em modo sombra — Fase 06.3b (14/12/2026)

**A versão atual continua sendo a única decisora da simulação.** A versão proporcional só observa:
- não altera relatório, decisão, ordem nem o motor de risco;
- se falhar, o erro é ignorado e o fluxo segue.

## Onde está (site, `research/fase-06-3`)

| Peça | Arquivo / commit |
|---|---|
| Comparação (função pura) | `src/lib/agents/sentinel-shadow.ts` (`87b9fa3`) |
| Testes | `src/lib/agents/sentinel-shadow.test.ts`: 5 testes, 26/26 na pasta dos agentes |
| No fluxo da sessão | `src/lib/store.ts`, logo depois de `decide()`. Grava `EnvState.sentinelSombra` (as 200 últimas) |
| No replay histórico | `research/engine.ts` (`sentinelShadow: true`) e `research/sentinel-sombra.ts` |
| Resultado | `research/results/sentinel_sombra.json` |

## O que cada registro traz (mesmo contexto, mesma sessão)

- **`atual`**: veredito (`liberado` ou `HALT`), motivo e ação tomada.
- **`proporcional`**:
  - veredito (`liberado`, `bloquear_entradas` ou `HALT`);
  - motivos e ocorrências, cada uma com tipo, gravidade e **agentes afetados**;
  - agentes excluídos;
  - **ação contrafactual**, recalculada por `challenge` + `decide` com esses agentes excluídos.
- **`seriamBloqueadas`**: ordens simuladas que a versão atual executou e a proporcional bloquearia, cada uma marcada como **entrada** (BUY) ou **saída** (CLOSE/SELL), com valor e motivo.
- **`seriamLiberadas`**: ordens que o HALT atual impediu e a proporcional deixaria passar, também separadas em entrada e saída.
- **`decisora: "atual"`** em todos os registros.

## Replay histórico — exploratório (períodos já consultados; não é conjunto inédito)

Em todos os quatro casos, o resultado líquido com a sombra ligada é **idêntico** ao da variante original registrada em `sentinel_comparacao.json`. Isso confirma que a sombra não mudou nenhuma decisão.

| Período / ativo | Horas | HALT atual | HALT proporcional | Proporcional: só bloqueia entradas | Entradas que seriam liberadas | Saídas que seriam liberadas | Ordens executadas que seriam bloqueadas |
|---|---|---|---|---|---|---|---|
| 2018-07 → 2022-01, BTC | 30 644 | 9 604 | 0 | 6 209 | 192 | 0 | 0 |
| 2018-07 → 2022-01, ETH | 30 644 | 9 604 | 0 | 6 209 | 131 | 0 | 0 |
| 2022-01 → 2026-12, BTC | 43 343 | 498 | 0 | 300 | 18 | 0 | 0 |
| 2022-01 → 2026-12, ETH | 43 343 | 498 | 0 | 300 | 18 | 0 | 0 |

Os números de HALT são iguais nos dois ativos porque as lacunas da corretora caem nas mesmas horas.

**Motivos da versão proporcional:**
- quase todos são `falha_historica_dados` (lacuna antiga não confirmada);
- poucos são `candles_ausentes`;
- nenhum é falha atual de conexão, dado corrompido ou dado desatualizado, porque o histórico não tem esses casos.

### Leitura honesta

1. **Divergências.** Todas as divergências são horas em que a versão atual dá HALT por lacuna **antiga** e a proporcional não. Em cerca de 65% delas (6 209 de 9 604), a proporcional ainda bloqueia as entradas.
2. **Nenhuma saída liberada.** No BTC 2018–2022, a versão atual impediu 4 encerramentos por HALT. A proporcional também não os faria: a lacuna estava no alcance da TREND, a TREND foi excluída e, sem o sinal dela, `decide()` mantém a posição. Ou seja, a proposta não resolve por si só o bloqueio de saídas quando o próprio indicador de saída está comprometido. Isso é um ponto a decidir antes de qualquer troca.
3. **Nenhuma ordem executada seria bloqueada.** A proteção extra da proporcional (dado corrompido ou desatualizado no candle atual) não aparece no histórico, porque o arquivo da corretora é limpo. Ela só será medida com dados ao vivo da sombra (`EnvState.sentinelSombra`).
4. **Sem conclusão de rentabilidade.** Liberar entradas não é evidência de melhora.

**Decisão pendente do proprietário:** a troca da decisora é uma decisão separada, que deve se basear nos registros da sombra em uso real. Nada foi promovido.

**Detalhe técnico:** no replay, o relatório compacto do SENTINEL não guarda o texto do motivo. Por isso, nos exemplos gravados, `atual.motivo` está vazio. O código agora usa um texto de reserva explícito (commit seguinte a `87b9fa3`). Os números não mudam.
