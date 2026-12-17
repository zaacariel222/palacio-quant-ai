# Fase 24-N — Testes de falhas (laboratório local isolado)

Executado por `research/fase24/resiliencia_24n/rodar_simulacoes.py` (resultado em `RESULTADO_SIMULACOES.json`) e `tests/test_fase24n_resiliencia.py` (53 testes).
**Tempo simulado ≠ disponibilidade observada.** Nada tocou a VPS, a rede, o Telegram ou a Anthropic.

## Falhas simuladas (12 tipos)
queda de internet, API de IA indisponível, timeout (passa na 3ª tentativa), banco indisponível, **reinício no meio do ciclo**, arquivo de estado incompleto, dados inválidos, esgotamento de tokens, resposta malformada, execução duplicada (agendador dispara 2×), falha simultânea de 4 agentes, perda do Telegram.

## Resultados (conjunto de falhas fixado antes de rodar, repetido a cada 100 ciclos)
| Horizonte | Ciclos | Execuções | Falhas injetadas | Duplicados | Perdidos sem causa | Decisões com dado inválido | Perda de estado | Máx. tentativas | Alertas enviados / suprimidos | Recuperações | Não recuperadas | CPU/ciclo | Memória pico* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 h | 48 | 864 | 5 | 0 | 0 | 0 | 0 | 3 | 10 / 4 | 4 | 0 | 107 ms | 0,4 MB |
| 7 d | 336 | 6.464 | 34 | 0 | 0 | 0 | 0 | 3 | 61 / 19 | 22 | 0 | 120 ms | 2,0 MB |
| 30 d | 1.440 | 27.576 | 155 | 0 | 0 | 0 | 0 | 3 | 270 / 85 | 99 | 0 | 113 ms | 8,2 MB |

\* medida antes de limitar o histórico do monitor; o crescimento restante vem da contabilidade do próprio laboratório (dicionário de execuções), não dos componentes. Checkpoint em disco: constante (≈ 12–13 KB). Não foi remedido depois da correção do histórico.

## O que os testes unitários provam
- Espera exponencial com jitter limitada pelo teto; só erro transitório é repetido; permanente sobe na hora; nenhum laço infinito.
- Disjuntor: abre, deixa passar UMA prova, reabre se a prova falha, fecha no sucesso.
- Checkpoint truncado → volta ao `.bak`; ambos corrompidos → `None`, sem exceção.
- Efeito externo sem chave de idempotência é recusado; com chave, sobrevive a reinício e não repete.
- ORACLE: entrada vazia/inválida não chama a IA; API fora, resposta incompleta, cota mensal → DEGRADADO com motivo; consumo por agente; orçamento mensal persistível.
- Alertas: agrupam 3 em 1, deduplicam, escondem segredo, respeitam limite por hora, enfileiram quando o canal cai e reenviam depois.
- Relatório diário: item não verificado aparece como "NÃO VERIFICADO", nunca verde.
- Supervisor independente: detecta 10 classes de problema, inclusive o monitor mudo.

## Limites da evidência
As falhas são sintéticas; um modo de falha que não imaginei não está coberto. Efeitos reais (disco cheio de verdade, rede parcial, Telegram bloqueando) **não foram exercitados**. Ver `PLANO_DE_IMPLANTACAO.md` para como medir isso com segurança.
