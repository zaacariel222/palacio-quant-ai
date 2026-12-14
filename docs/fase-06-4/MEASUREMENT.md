# Medição de resultados — Fase 06.4 (14/12/2026)

Somente simulação. APIs pagas **desligadas**: o custo de IA da auditoria foi 0,00 USD.

## Regras em observação (congeladas)

Registro versionado em `research/fase063/observacao/regras_em_observacao.json`. **As versões e os parâmetros não mudaram nesta fase.**

| Regra | Versão | Parâmetros | Início |
|---|---|---|---|
| Tendência 20/50 diária — BTC | 1 | médias 20 e 50, 1d | 2026-12-13T22:52:35Z |
| Regime 200 em 4 h — ETH | 1 | média 200, 4h | 2026-12-13T22:52:35Z |

**Decisão antes do resultado.** É garantida pelo banco:
- `CHECK (registrado_em_ms < alvo_inicio_ms)`;
- `UNIQUE (config, alvo_inicio_ms)`.

Previsão retroativa é recusada, e isso tem teste. O resultado só é gravado depois do fim da janela-alvo.

## O que o relatório compara (novo nesta fase)

Para cada horizonte já transcorrido (24 h, 48 h, 72 h, 7 d, 15 d, 30 d, 60 d e 90 d) e cada regra:

| Campo | Significado |
|---|---|
| `regra_liquido_pct` | Retorno da regra depois dos custos (taxa 0,10% + deslizamento 0,05% por lado + impacto, a cada mudança de posição) |
| `caixa_pct` | 0,0 (ficar em caixa) |
| `comprar_e_manter_liquido_pct` | Mesmo período, pagando 0,15% na entrada e 0,15% na saída |
| `exposicao_pct` | Fração das janelas com posição comprada |
| `drawdown_max_regra_pct` / `drawdown_max_comprar_e_manter_pct` | Maior queda a partir do pico, nas duas curvas |
| `amostra` | `inconclusivo` enquanto houver menos de **30** previsões liquidadas por regra |

**Limite declarado: o spread não é medido à parte.** Não há histórico do livro de ofertas, então o deslizamento de 0,05% por lado o representa.

## Estado atual (14/12, 02:50 UTC)

- 4 previsões registradas e **0 vencidas com resultado**. Nenhum horizonte de relatório transcorreu; o primeiro (24 h) vence em 14/12 22:52 UTC.
- As 4 previsões até agora são **posição 0 (caixa)**. O resultado delas, quando vencerem, será igual ao do caixa; a diferença para comprar e manter será só o movimento do ativo.
- **Leitura atual: inconclusivo.** Ainda não há amostra.

## Contribuição incremental dos agentes

**Não medida nesta fase, por falta de amostra.** As regras em observação não usam os agentes: elas medem as próprias regras.

A medição exploratória da Fase 06.2 continua sendo a única referência, e nela nenhum agente teve contribuição robusta depois dos custos.

Para medir com honestidade daqui em diante, o protocolo é:
1. registrar antes, por ciclo do backend, a decisão com e sem cada agente (ablação);
2. medir só depois de ≥ 30 decisões vencidas por variante;
3. usar o teste pré-registrado da Fase 06.2.

## Resultados negativos preservados

Nada foi apagado nem reescrito:
- Fase 06.2: nenhuma estratégia aprovada;
- Fase 06.3: SENTINEL, custos por frequência;
- Fase 06.3b: replay em sombra.

O CHRONOS mostra na própria ficha um backtest SMA 10/30 da janela atual. Na auditoria, por exemplo, deu +7,16% contra −22,49% de comprar e manter. **É retrospectivo, sobre dados já vistos, e não é evidência de rentabilidade.**
