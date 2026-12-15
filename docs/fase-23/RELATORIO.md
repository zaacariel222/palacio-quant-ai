# Fase 23 — Estudo de remoção dos 24 agentes e custo de IA: relatório

Data: 15/12/2026. Branch `claude/fase-21-auditoria`. Somente simulação: nenhum limite foi alterado, nenhum agente foi removido e nada foi implantado.

## Conclusão

- **O conselho de IA (SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS) não mudou nenhuma decisão.** Nas 64 reuniões reais, o resultado foi o mesmo das regras determinísticas, a US$ 0,033 por reunião em que foi chamado.
- No ritmo atual, o teto mensal de US$ 5 acaba por volta do 10º dia do mês.
- **Proposta:** chamar a IA só quando há oportunidade real. O custo estimado cai para cerca de US$ 0,03 por dia (≈ US$ 0,94 por mês) enquanto não houver posição aberta.
- A mudança está implementada e testada, mas **desligada**. Ligar exige a aprovação do proprietário.

## 1. O que foi implementado

- **Medição da influência de cada agente nas 64 reuniões de produção** (14/12 14:05 → 15/12 21:00 UTC, BTC e ETH, 1 h).
  - Para cada reunião, a decisão final foi comparada com a decisão das regras determinísticas (TREND, objeções, posição).
  - Arquivo: `research/fase23/ablacao_64_reunioes.txt`.
- **Medição da frequência de chamadas** com a mesma função de evento da produção (`evento_relevante`), em um ano de candles horários reais (15/12/2025 → 14/12/2026).
- **Nova opção `PALACIO_IA_SO_OPORTUNIDADE`** (padrão `0`, desligada). Com ela ligada:
  - **sem posição aberta:** o conselho é consultado uma vez por nova alta do TREND (a candidata a entrada). Nas demais horas, a decisão é WAIT por regra, sem custo;
  - **com posição aberta:** nada muda. O conselho continua sendo consultado nas horas com evento, e a saída por regra continua ativa.
- **Não mudaram:** motor de risco, travas (SENTINEL, CHALLENGER), tetos diário e mensal, saída por regra, stop e liquidação.

## 2. Evidências

| Situação nas 64 reuniões | Reuniões | Decisão final | Regras teriam dado |
|---|---|---|---|
| sem evento (IA não chamada) | 24 | WAIT | WAIT |
| conselho desconectado ou com erro | 30 | WAIT | WAIT |
| **conselho chamado e respondeu** | **10** | **WAIT** | **WAIT** |

- **Discordâncias entre o conselho e as regras: 0.**
- Sinais emitidos:
  - o TREND emitiu SELL nas 64 reuniões;
  - os outros 23 agentes, inclusive os 4 de IA, emitiram WAIT nas 64.
- **Testes:**
  - 4 novos em `tests/test_fase23.py`: baixa sem posição não paga IA, uma consulta por nova alta, com posição o comportamento é o anterior, e desligado o comportamento é o anterior;
  - suíte completa: **313 aprovados**, 8 pulados (PostgreSQL e Redis só no CI), num contêiner descartável com a imagem da produção.

## 3. Resultados financeiros

Nenhum. Não houve operação no período: todas as decisões foram WAIT. A IA não gerou nem evitou ganho ou perda.

## 4. Resultados estatísticos e influência por agente

**A amostra é pequena e não tem nenhuma situação de compra** (TREND em SELL o tempo todo). Por isso **não dá para medir o valor da IA numa entrada**, só que ela não muda o resultado fora delas.

Pelo código, o que pode mudar a decisão:

| Agente | Papel na decisão | Custo |
|---|---|---|
| TREND | único sinal direcional; a regra de entrada e de saída depende dele | US$ 0 |
| SENTINEL | veto de compra com dados ruins | US$ 0 |
| Objeções dos analistas | bloqueiam compra por regra | US$ 0 |
| CAPITAL, SHIELD, GUARDIAN | travas que só agem com posição aberta; mantidos (removê-los reduziria proteção) | US$ 0 |
| Os outros 12 analistas | informativos; nunca mudaram a decisão | US$ 0 |
| SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | conselho de IA; nunca mudou a decisão | **US$ 0,40 de 0,42 no dia** |
| ORACLE, PULSE | resumo de notícias e sentimento; informativos | US$ 0,015 no dia |

**Recomendação:** não remover nenhum agente determinístico, porque não custam nada e alguns são proteção. O gasto está todo no conselho de IA.

## 5. Custos (medidos e projetados)

| Item | Valor |
|---|---|
| Medido em 15/12 | US$ 0,42 em 72 chamadas (14 inválidas) |
| CHALLENGER | 0,154 |
| MAGNUS | 0,125 |
| STRATEGIST | 0,115 |
| SUPERVISOR | 0,007 |
| ORACLE | 0,012 |
| PULSE | 0,003 |
| Por reunião com o conselho | ≈ US$ 0,033 |

| Regra de chamada | Chamadas/dia (2 ativos) | Custo/dia | Teto mensal de US$ 5 |
|---|---|---|---|
| Atual (hora com evento) | 17,4 | ≈ US$ 0,57, cortado pelo teto diário de 0,50 | acaba por volta do dia 10 |
| Evento + TREND em alta | 8,4 | ≈ US$ 0,28 | acaba por volta do dia 18 |
| **Proposta (uma consulta por nova alta, sem posição)** | **0,93** | **≈ US$ 0,03** | **≈ US$ 0,94 por mês** |

- **Com posição aberta**, a proposta mantém as chamadas nas horas com evento.
- No pior caso (posição aberta em toda alta), isso acrescenta até cerca de US$ 0,28 por dia.
- **Os tetos de US$ 0,50 por dia e US$ 5 por mês continuam valendo e bloqueiam qualquer excesso.**
- Hoje não há estratégia aprovada (Fase 22), então posições devem ser raras.
- O estudo em si custou **US$ 0,00 de IA**.

## 6. Riscos

- **Uma alta perdida:** se a única consulta de uma alta falhar (orçamento esgotado ou erro), aquela alta não é consultada de novo. A decisão fica WAIT, que é o lado seguro.
- **Estimativa aproximada:** o TREND usa SMA 10/30 mais ADX; a estimativa usou só o cruzamento das médias.
- **Sem medida em entradas:** o valor da IA numa entrada continua desconhecido. Só um teste prospectivo com entradas reais mede isso (Fase 24).

## 7. Estratégias e agentes rejeitados

Nenhum agente foi removido. Rejeitado: **aumentar o orçamento de IA**, porque não há ganho medido que justifique.

## 8. Pendências

- Aprovação do proprietário para implantar com `PALACIO_IA_SO_OPORTUNIDADE=1`.
- Na Fase 24, medir as consultas por oportunidade e a concordância com as regras quando houver alta.

## 9. Commits

| Commit | Conteúdo |
|---|---|
| este | opção `PALACIO_IA_SO_OPORTUNIDADE`, testes, medição e relatório |

## 10. Bloqueios

Nenhum técnico. A implantação depende de autorização.

## Implantação (autorizada pelo proprietário em 15/12/2026)

**Como foi feita, às 21:28 UTC:**
- imagem `53dc60e` em API, worker e Telegram, com `PALACIO_IA_SO_OPORTUNIDADE=1` no `.env` da VPS;
- os três ficaram saudáveis e `/health` respondeu 200;
- **API e worker agora rodam a mesma versão.** A diferença de versões anotada na Fase 21 foi resolvida.

**Primeira reunião depois da implantação (22:00 UTC):**

| Ativo | Situação | O que aconteceu | Custo |
|---|---|---|---|
| BTCUSDT | TREND sem nova alta, sem posição | conselho **não chamado**; WAIT pela regra | US$ 0,0005 (só ORACLE e PULSE) |
| ETHUSDT | **TREND virou BUY**, nova alta | conselho **consultado uma vez**; WAIT ("sem confirmação de VOLUME nem EINSTEIN, SMA10≈SMA30") | US$ 0,036 |

**Como voltar atrás, se precisar (rollback):**
- trocar no `.env` para `PALACIO_IA_SO_OPORTUNIDADE=0` e recriar o worker; ou
- voltar à imagem `palacio-quant-ai:reserva-76d4f3f`, junto com `.env.bak-fase23` e o checkout em `76d4f3f`.
