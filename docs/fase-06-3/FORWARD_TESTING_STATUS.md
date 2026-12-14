# Teste prospectivo — estado em 14/12/2026 01:02 UTC

Somente simulação. Cada previsão é gravada **antes** do período previsto. O banco recusa previsão com registro posterior ao início do alvo (CHECK) e resultado anterior ao fim do alvo (gatilho). As tabelas são somente acréscimo: UPDATE e DELETE são recusados.

## Configurações em observação (`configs.json`, escrito por pessoa)

| Regra | Ativo | Timeframe | Origem |
|---|---|---|---|
| Tendência 20/50 | BTCUSDT | 1d | Referência das fases 06 e 06.2 |
| Regime (média 200) | ETHUSDT | 4h | Observação prospectiva |

Nenhuma das duas foi aprovada como estratégia. Elas estão só em observação.

## Previsões registradas (todas)

| # | Registrada (UTC) | Ativo | Horizonte | Previsão | Período previsto (UTC) | Estado | Origem do detalhe |
|---|---|---|---|---|---|---|---|
| 1 | 13/12 22:52:35 | BTCUSDT | 1d | em caixa (posição 0) | 14/12 00:00 → 15/12 00:00 | aguardando fim | derivado do registro original |
| 2 | 13/12 22:52:35 | ETHUSDT | 4h | em caixa | 14/12 00:00 → 04:00 | aguardando fim | derivado do registro original |
| 3 | 14/12 00:43:16 | BTCUSDT | 1d | em caixa | 15/12 00:00 → 16/12 00:00 | aguardando fim | registro original |
| 4 | 14/12 00:43:18 | ETHUSDT | 4h | em caixa | 14/12 04:00 → 08:00 | aguardando fim | registro original |

- As previsões 1 e 2 foram gravadas antes desta fase e estão **inalteradas**. Ganharam só a tabela de detalhe, derivada do que foi gravado na época.
- As previsões 3 e 4 já têm todos os campos pedidos:
  - horário UTC, ativo, horizonte e versão da estratégia (`código e7b495c`);
  - dados considerados: fonte, número de candles, primeiro e último candle fechado, SHA-256 dos fechamentos;
  - previsão e motivo;
  - agentes participantes: lista vazia. As regras são congeladas, nenhum agente participa, e isso é dito em vez de inventado.
- O resultado observado e os custos são preenchidos quando o período termina.
- Latência conservadora de 1 candle: a decisão no fechamento de t vale para a abertura de t+2.
- Todas as 4 previsões estão "em caixa". As regras estão fora do mercado agora, então o resultado imediato é de custo zero e sem exposição.

## Relatórios automáticos (`relatorios_prospectivos.json`)

Contados a partir do início do teste (13/12 22:52:35 UTC):

| Horizonte | Termina (UTC) | Estado |
|---|---|---|
| 24h | 14/12 22:52 | não transcorrido |
| 48h | 15/12 22:52 | não transcorrido |
| 72h | 16/12 22:52 | não transcorrido |
| 7d | 20/12 | não transcorrido |
| 15d | 28/12 | não transcorrido |
| 30d | 12/01/2027 | não transcorrido |
| 60d | 11/02/2027 | não transcorrido |
| 90d | 13/03/2027 | não transcorrido |

**Não há resultado real ainda.** Um horizonte não transcorrido não tem número. Mesmo concluídos, horizontes curtos terão poucas previsões e nenhuma significância estatística.

Para um horizonte concluído, o relatório mostra por configuração:
- número de previsões;
- retorno líquido;
- comprar e manter no mesmo período;
- custos;
- acertos de direção;
- previsões ainda sem resultado (estado `concluido_com_pendencias`).

## Saúde do trabalhador agora

`worker.py --saude` → `saudavel: true`.

| Item | Valor |
|---|---|
| Batimento | 22 s |
| Falhas nas últimas 24 h | 0 |
| Consumo hoje | 4 requisições, 1.407 bytes |
| Fila pendente | 0 |

## Lacunas conhecidas

- Entre 13/12 23:27 e 14/12 00:43 o trabalhador não estava rodando. As horas foram processadas depois, pela fila, mas **nenhuma previsão foi criada para alvos que já tinham começado**. Isso é correto: seria previsão retroativa.
- O trabalhador roda neste computador, iniciado por esta sessão. Ao fechar a sessão ou desligar o computador, ele **para**. Para ser contínuo de verdade, precisa da VPS (ver `VPS_INSTALLATION_GUIDE.md`) ou de você iniciá-lo de novo:

```text
cd <backend>
set PALACIO_PESQUISA_DIR=<pasta do estado>
set PALACIO_PESQUISA_CONFIGS=<configs.json>
python research/fase06/ops/worker.py
```

- O estado continua em pasta temporária. Antes de qualquer limpeza, exporte um novo pacote de preservação.

---

## Atualização 06.3b — 14/12/2026 01:43 UTC

### Registro das duas regras em observação

Registro versionado em `research/fase063/observacao/regras_em_observacao.json`. A cópia viva fica no `configs.json` do trabalhador; a versão anterior foi guardada como `configs.json.antes-063b`.

| Nome | Versão | Família / horizonte / ativo | Parâmetros | Início da observação | Código no início |
|---|---|---|---|---|---|
| Tendência 20/50 diária — BTC | 1 | tendencia / 1d / BTCUSDT | médias 20 e 50 | 2026-12-13T22:52:35Z | `94da998` |
| Regime 200 em 4 h — ETH | 1 | regime / 4h / ETHUSDT | média 200 | 2026-12-13T22:52:35Z | `94da998` |

- **Custos** (cenário normal):
  - taxa de 0,10% por lado;
  - deslizamento de 0,05% por lado;
  - impacto de 0,10% × √(10 000 / volume horário médio dos 30 dias anteriores).
- **Referências:** pré-registro e ranking da Fase 06.2, e `custos_frequencia.json` da 06.3.
- **Estado:** em observação. **Não aprovadas e não promovidas.**

O registro não muda a chave de nenhuma previsão. Isso é garantido pelo teste `test_registro_das_regras_nao_muda_a_chave_das_previsoes`. Daqui em diante, cada detalhe gravado leva nome, versão e início da regra.

### As quatro previsões gravadas estão preservadas

Conferência às 01:43 UTC: os mesmos ids e os mesmos hashes de antes, e nenhuma linha alterada.

| # | Regra | Janela-alvo (UTC) | Posição | Hash (início) | Resultado |
|---|---|---|---|---|---|
| 1 | Tendência BTC 1d | 14/12 00:00 → 15/12 00:00 | 0 (em caixa) | `d5b73a131bbd` | ainda não venceu |
| 2 | Regime ETH 4h | 14/12 00:00 → 04:00 | 0 (em caixa) | `6905f5b4362b` | ainda não venceu |
| 3 | Tendência BTC 1d | 15/12 00:00 → 16/12 00:00 | 0 (em caixa) | `7f9af8eca61c` | ainda não venceu |
| 4 | Regime ETH 4h | 14/12 04:00 → 08:00 | 0 (em caixa) | `47822e1e0418` | ainda não venceu |

**Nenhum horizonte venceu.** Nenhum resultado é reportado, e o banco tem 0 linhas em `resultados`.

Cada horizonte só será reportado depois do fim da sua janela, pelo próprio trabalhador. Por exemplo, a #2 só depois de 14/12 04:00 UTC.

Os horizontes de relatório da observação, contados a partir de 13/12 22:52 UTC, vencem em:

| Horizonte | Vence em (UTC) |
|---|---|
| 24 h | 14/12 22:52 |
| 48 h | 15/12 22:52 |
| 72 h | 16/12 22:52 |
| 7 d | 20/12 22:52 |
| 15 d | 28/12 22:52 |
| 30 d | 12/01/2027 22:52 |
| 60 d | 11/02/2027 22:52 |
| 90 d | 13/03/2027 22:52 |
