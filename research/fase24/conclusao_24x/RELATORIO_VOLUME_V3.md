# 24-X — VOLUME V3 para velas de 1 h (experimental)

**Parecer: REPROVADO no protocolo.** Detecta as injeções do caso principal e respeita o limite de alertas em velas naturais,
mas marca rompimentos legítimos acima do permitido. Não deve ir para a produção como alerta acionável.
A produção não foi alterada.

Código: `src/palacio/aprimoramento/volume_v3.py`. Testes: `tests/test_fase24x_volume.py`. Números completos e a lista de
episódios: `RESULTADO_VOLUME_V3.json`. Reprodução (cerca de 4 minutos, 2 processos, sem rede):
`python research/fase24/conclusao_24x/avaliar_volume_v3.py dev PASTA_1H`, depois `confirmar PASTA_1H`
(o script recusa uma segunda confirmação; para reproduzir, apague o JSON).

**Leia antes dos números:** as injeções são artificiais, desenhadas pelo mesmo autor do detector. Não há gabarito de
manipulação. `padrao_suspeito` é anomalia, nunca manipulação. O histórico já tinha sido examinado. Nada prova rentabilidade.

## Janela de produção
`service._candles` entrega **300 velas de 1 h fechadas**. O V3 usa só essas 300: cerca de 12 dias por hora do dia (o
protocolo injeta o volume sobre 30 dias) e desvio dos retornos sobre no máximo 299 (o protocolo usa 720). Com menos de 193
velas ele se abstém.

## Candidatos (3, escritos antes de rodar) e escolha
| | Referência de volume | Excursão | Volume | Devolução |
|---|---|---|---|---|
| A_hora | mediana da mesma hora | 4 sigma | 3x | 70% |
| **B_hora_estrito** | mediana da mesma hora | 5 sigma | 4x | 75% |
| C_mista | média geométrica: mesma hora e 168 velas | 4 sigma | 3x | 70% |

Todos olham alta devolvida e queda recomprada, com devolução na mesma vela ou em até 3. As definições de injeção, legítimo
e a regra de escolha estão no topo do script.

## Desenvolvimento (2022-01 a 2025-02)
| | k6 m6 | Média da grade | Naturais (<= 0,5%) | Legítimos (IC sup. <= 5%) |
|---|---|---|---|---|
| A | 99,4% | 77,1% | 1,12% falha | 36/122 = 29,5% (sup. 38,1%) falha |
| B | 87,3% | 51,1% | 0,40% passa | 20/122 = 16,4% (sup. 24,0%) falha |
| C | 98,6% | 76,0% | 1,15% falha | 36/122 = 29,5% (sup. 38,1%) falha |
| V2 | 0% | 0,7% | 0% | 0/122 (sup. 3,1%) |

Nenhum candidato cumpriu os três critérios. Pela regra fixada, B foi escolhido (o único dentro do limite de naturais), já
sabendo que reprovava em legítimos.

## Confirmação (2025-03 a 2026-12-11), rodada uma vez
| Critério | V3 (B) | V2 em 1 h |
|---|---|---|
| Alta k=6, m=6 (>= 80%) | **88,5%** (1062/1200; 86,6–90,2) passa | 0% (0/1200) falha |
| Queda e recompra k=6, m=6 | 88,0% (86,0–89,7) | 0% |
| Alertas naturais (<= 0,5%) | **0,31%** (98/31248; 0,26–0,38) passa | 0,01% (3/31248) |
| Rompimentos legítimos (IC sup. <= 5%) | **6,2%** (4/65; sup. 14,8%) **falha** | 0/65 (sup. 5,6%) falha |
| Legítimos, definição secundária | 1/51 (sup. 10,3%) | 0/51 (sup. 7,0%) |

* A amostra é pequena demais para o critério: com zero alertas, o limite superior de Wilson só fica <= 5% a partir de 73
  casos, e há 65 (0/65 = 5,6%). Nesta amostra ele não podia passar. Mesmo assim o V3 reprova também pela estimativa pontual
  (6,2%) e, no desenvolvimento, por larga margem (16,4%).
* O resultado em legítimos da confirmação é bem melhor que o do desenvolvimento; não sabemos se isso se repete.

### Grade de detecção, V3 (alta; a queda é quase igual)
| k \ m | 3 | 6 | 12 |
|---|---|---|---|
| 4 | 7,9% | 27,2% | 27,3% |
| 6 | 12,2% | **88,5%** | 92,8% |
| 10 | 12,3% | 92,4% | 99,9% |

Fora do caso principal a detecção é baixa: os limiares são 5 sigma e 4x o volume. Com m = 3 quase nada é visto (os ~12%
podem vir em parte de alertas que já existiriam sem injeção). O candidato A detectava bem mais (77% de média na grade no
desenvolvimento), ao custo de 1,1% de alertas naturais.

### Diagnóstico com 744 velas (não usado para escolher)
O mesmo B com janela de 744: k6 m6 = 100%, naturais 0,39%, legítimos 9/65 = 13,8%. Mais histórico melhora a detecção, mas
**não resolve** os falsos positivos em rompimentos. A produção hoje entrega 300.

## Demais alertas, confirmação (taxa em velas naturais / em legítimos, n = 65)
| Sinal | V3 | V2 em 1 h |
|---|---|---|
| `pico_anormal` | 4,0% / 76,9% | 4,0% / 56,9% |
| `colapso` | 2,1% / 9,2% | 2,7% / 13,8% |
| `liquidez_insuficiente` | 10,0% / 1,5% | 4,5% / 0% |
| `divergencia` | 0,06% / 1,5% | 0% / 0% |
| `rompimento_sem_confirmacao` | 1,7% / 0% | 0,8% / 1,5% |

Em legítimos, "alerta" é qualquer vela do salto até 3 depois. `pico_anormal` em rompimento forte é esperado: é um fato, não
uma suspeita. `liquidez_insuficiente` dispara em 10% das velas no V3 (mais que o dobro do V2): é ruidoso, inclusive porque
fins de semana não são tratados à parte. Nenhum desses cinco tem positivos rotulados; não sabemos se são úteis.

Custo: cerca de 0,6 ms por decisão.

## Episódios sinalizados (confirmação)
21 em BTC e 21 em ETH (velas marcadas a até 3 h uma da outra contam como um). O JSON traz data, excursão, sigmas e múltiplo
de volume. Alguns exemplos (UTC, sem atribuir causa):

| Ativo | Alerta | Excursão | Volume x mesma hora (30 d) |
|---|---|---|---|
| BTC | 2025-10-10 21:00 | -10,7% | 83x |
| BTC | 2026-12-04 23:00 | -8,7% | 36x |
| BTC | 2026-02-06 00:00 | -4,6% | 41x |
| ETH | 2025-10-10 21:00 | +13,1% | 54x |
| ETH | 2026-12-04 23:00 | -7,7% | 27x |

A "vela do salto" da lista é a de maior volume relativo entre o alerta e as 3 anteriores; pode ser a vela da recuperação
(o sinal da excursão então descreve essa vela). Alguns episódios têm volume abaixo de 4x na medida de 30 dias, porque o
detector mede contra cerca de 12 dias. O desenvolvimento não tem lista de episódios. **Não há como afirmar que algum deles
foi manipulação**; podem ser notícias, liquidações ou movimentos normais de mercado.

## O que não foi provado
* Nada sobre manipulação real; manipulação lenta (devolução em mais de 3 velas) e devolução menor que 75% não geram alerta.
* Injeções em 600 velas por ativo, reutilizadas nas 9 células: as células não são independentes, e BTC e ETH são
  correlacionados, então os intervalos são otimistas.
* A injeção altera só a vela do salto no volume; as velas da devolução mantêm o volume original.
* Sem medida de efeito financeiro nem de integração com os agentes.
