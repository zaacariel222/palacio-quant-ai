# Revisão do SENTINEL — Fase 06.3

Estudo **exploratório**: os períodos de 2018–2021 e 2022–2026 já tinham sido consultados. Somente simulação. O motor de risco oficial **não foi alterado**. A versão nova (v2) **não está ativada** no site: só existe no laboratório de replay, até o proprietário decidir.

## 1. Por que havia 31% de HALT

Regra original do SENTINEL do site (`ANALYSTS.sentinel` em `src/lib/agents/pipeline.ts`):
- qualquer lacuna nos 499 candles da janela deixa o status em "alerta";
- `decide()` transforma esse alerta em **HALT**, que bloqueia inclusive saídas.

Em 2018-07 → 2021-12:
- 9.604 das 30.644 horas (31%) ficaram em HALT;
- 9.621 horas tinham lacuna na janela de 499;
- as lacunas são **históricas** e antigas: a Binance ficou fora do ar, e a lacuna aparece ao mesmo tempo em vários ativos.

Uma lacuna de meses atrás bloqueava o sistema por até 499 horas (~21 dias), mesmo sem afetar nenhum indicador em uso. Também bloqueou **4 encerramentos** de posição no BTC.

## 2. Classificação proporcional (v2)

Arquivo do site: `src/lib/agents/sentinel-integrity.ts`.

| Situação | Como é reconhecida | Gravidade |
|---|---|---|
| Falha de conexão atual | Idade do dado ausente ou acima do limite | **HALT** (mantido) |
| Dado desatualizado | Agora − fechamento do último candle > 1,1 × intervalo | **HALT** (mantido) |
| Ordem de tempo inválida / candle duplicado | Timestamps fora de ordem ou repetidos | **HALT** (mantido) |
| Série vazia | — | **HALT** (mantido) |
| Dado corrompido recente | OHLC incoerente ou não finito nos últimos candles | **HALT** |
| Dado corrompido antigo | Idem, mais velho | Bloqueia entradas, se atinge um agente crítico (TREND); senão alerta ou informativo |
| Candles ausentes recentes | Lacuna nos últimos 3 candles | Bloqueia entradas |
| Falha histórica de dados | Lacuna antiga dentro do alcance de algum indicador | Exclui os agentes afetados (`sem_dados`). Se o afetado é crítico, bloqueia entradas; senão alerta |
| Falha histórica fora do alcance | Lacuna mais velha que o alcance de todos os indicadores | Informativo |
| Manutenção da corretora | Lacuna confirmada | Informativo |
| Fonte secundária indisponível | Informado pela chamada | Alerta |
| Histórico curto | Menos de 200 candles | Bloqueia entradas |

Ponto central: **uma falha histórica não é ignorada quando compromete um indicador**. Cada agente tem o próprio alcance (`LOOKBACK`), por exemplo:
- vision: 3 candles;
- atlas: 42;
- levels: 51;
- TREND: 300, porque a EMA200 pesa menos de 5% além disso;
- quantum, chronos e monte-carlo: 499.

Se a lacuna cai dentro do alcance de um agente, ele é excluído da reunião. Se esse agente é crítico, as entradas ficam bloqueadas. **Saídas nunca são bloqueadas** por integridade histórica.

### Recuperação segura de dados

`recoverGaps(candles, intervalo, buscar)`:
- consulta de novo o trecho faltante;
- insere só candles válidos, contíguos e no horário exato;
- resposta vazia **confirma manutenção**;
- erro ou dado incoerente deixa a lacuna sem resolver (falha fechado);
- os indicadores afetados são recalculados automaticamente na próxima reunião, porque usam a série corrigida.

Há testes para os três casos. No replay histórico a recuperação não muda nada: as lacunas são quedas reais da corretora, e a API devolve vazio.

### Testes

`src/lib/agents/sentinel-integrity.test.ts` tem 15 testes, todos passando. Eles cobrem cada condição da tabela, a recuperação e a comparação direta: a regra original dá "alerta" (HALT) para uma lacuna antiga, e a v2 não.

## 3. Comparação no replay do sistema do site

Arquivo `research/sentinel-comparacao.ts`. Resultados em `research/results/sentinel_comparacao.json`. Os hashes dos CSV foram conferidos com o `MANIFEST` do backend. Capital de 10.000 USDT, custos do site.

Três versões:
- **Original:** a regra atual.
- **v2 sem confirmação:** toda lacuna antiga é "falha histórica" e é graduada pelos indicadores afetados.
- **v2 com confirmação:** a lacuna que aparece ao mesmo tempo em pelo menos 3 de 6 ativos é tratada como manutenção da corretora (informativo). **Limite:** isso é consenso entre mercados da mesma corretora, não uma segunda fonte independente.

| Período | Ativo | Versão | Operações | Líquido (USDT) | Bruto | Custos | DD máx. | Horas em HALT | Entradas bloqueadas (h) |
|---|---|---|---|---|---|---|---|---|---|
| 2018–2021 | BTC | original | 338 | **−474,7** | 520,8 | 995,5 | 6,0% | 9.604 | — |
| | | v2 sem conf. | 400 | **−352,6** | 850,6 | 1.203,2 | 6,7% | 0 | 6.209 |
| | | v2 com conf. | 541 | **−580,5** | 1.017,0 | 1.597,5 | 10,0% | 0 | 66 |
| 2018–2021 | ETH | original | 532 | **−200,2** | 1.417,1 | 1.617,3 | 8,2% | 9.604 | — |
| | | v2 sem conf. | 584 | **−144,7** | 1.627,4 | 1.772,1 | 8,2% | 0 | 6.209 |
| | | v2 com conf. | 666 | **−733,1** | 1.247,2 | 1.980,3 | 10,2% | 0 | 66 |
| 2022–2026 | BTC | original | 402 | **−418,6** | 785,1 | 1.203,6 | 7,1% | 498 | — |
| | | v2 sem conf. | 403 | **−347,9** | 865,7 | 1.213,6 | 7,1% | 0 | 300 |
| | | v2 com conf. | 404 | **−394,6** | 817,5 | 1.212,1 | 7,1% | 0 | 3 |
| 2022–2026 | ETH | original | 509 | **−722,2** | 752,0 | 1.474,2 | 8,4% | 498 | — |
| | | v2 sem conf. | 512 | **−652,0** | 839,4 | 1.491,4 | 7,7% | 0 | 300 |
| | | v2 com conf. | 516 | **−751,6** | 739,7 | 1.491,3 | 8,7% | 0 | 3 |

### Leitura honesta

1. **A v2 sem confirmação perde menos que a original nos 4 casos** (de 70 a 122 USDT a menos de prejuízo), sem nenhuma hora de HALT histórico e sem bloquear saídas. **Continua negativa em todos.** Os custos seguem maiores que o bruto. A melhora vem de ficar menos tempo travado, não de decidir melhor.
2. **A v2 com confirmação é pior em 3 dos 4 casos** e tem drawdown maior (até 10,2%). Ao liberar quase todas as horas, aumenta a exposição de um sistema que perde com custos. Tratar lacuna como manutenção **sem uma segunda fonte independente** não é recomendado.
3. No ETH 2018–2021 com confirmação houve 1.630 decisões BUY para 666 operações. As demais foram recusadas pelo motor de risco ou ocorreram com a posição já aberta. O motor continuou vetando como antes.
4. Nada disto torna o sistema do site lucrativo. A conclusão da Fase 06.2 continua valendo: **nenhuma estratégia aprovada**.

## 4. Recomendação (decisão do proprietário)

- Adotar a **classificação proporcional sem confirmação** como candidata para o SENTINEL do site, mantendo todos os HALT de condição atual: conexão, atraso, ordem, série vazia e corrupção recente. Ela é mais correta como proteção: não bloqueia saídas e não trava o sistema por 21 dias por causa de uma lacuna antiga. Não é motivo para esperar lucro.
- **Não** usar "confirmação por consenso entre ativos" como manutenção. Só uma segunda fonte independente e gratuita poderia confirmar.
- O SENTINEL do **backend** já se comporta de forma proporcional: olha lacunas só nos últimos 200 candles e objeta em vez de dar HALT. O motor de risco oficial não foi tocado.
