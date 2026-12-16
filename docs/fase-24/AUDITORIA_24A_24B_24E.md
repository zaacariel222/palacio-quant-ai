# Fases 24-A, 24-B e 24-E — auditoria operacional, diagnóstico do WAIT e economia do sistema

- **Data:** 16/12/2026.
- **Método:** leitura da produção, sem nenhuma alteração. O teste oficial da Fase 24 não foi tocado.
- **Dados:**
  - as 94 reuniões gravadas (de 14/12 14:05 a 16/12 12:00 UTC), a tabela `ai_calls` e os eventos `agent_error`;
  - candles de 1 h de BTC e ETH de 2019-01-01 a 2026-12-15 23:00 UTC, **sem nenhum dado da janela oficial**.
- **Scripts e resultados:** `research/fase24/`.

## 24-A — Auditoria operacional

### A1. A decisão vem de um único sinal

Nas 94 reuniões, **23 dos 24 agentes deram WAIT em 100% das vezes**. Só o TREND (cruzamento da SMA de 10 com a de 30, em 1 h) emite direção: 79 SELL e 15 BUY. Pelo código (`orchestrator/analysts.py` e `pipeline.py`), os papéis dos agentes são estes:

| Papel | Agentes | Contribuição mensurável |
|---|---|---|
| Sinal de direção | TREND | É o único que decide se existe entrada |
| Filtros que podem vetar uma entrada (objeções) | TREND (divergência com a SMA de 100), VOLUME (volume abaixo da média de 20), GUARDIAN (queda no limite), SENTINEL (dados com falha) | Vetam cerca de 70% das viradas para BUY (ver B2) |
| Conselho de IA | SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | 0 discordâncias das regras nas reuniões em que foi chamado (Fase 23) |
| Descritivos: produzem texto e evidência, sem voto nem veto | ATLAS, VISION, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, CAPITAL, SHIELD, FLOW, LEVIATHAN, MACRO, AUDITOR, EXECUTOR, ORACLE, PULSE | **Nenhuma** contribuição mensurável para a decisão |

**Conclusão:** 16 dos 24 agentes não têm efeito mensurável na decisão. Isso não é um defeito de segurança: as travas reais são o motor de risco, o SENTINEL e o GUARDIAN. Mas significa que o sistema, na prática, é **uma estratégia de cruzamento de médias com dois filtros**, e não um comitê de 24 opiniões independentes. **Nada foi alterado**, porque o protocolo está congelado até 15/01/2027. A recomendação para depois do teste é tratar os descritivos como painel informativo e tirá-los do caminho crítico de cada reunião.

### A2. Comunicação e gargalos

- Todos os 20 analistas enviam o relatório ao SUPERVISOR, e o fluxo segue linear até o MAGNUS. Não há ciclos nem espera entre agentes.
- A duração média da reunião registrada é de cerca de 2,5 s, sem gargalo.
- O único gargalo histórico foi o conselho de IA: custo e falhas de formato em 15/12. Isso foi resolvido pela porta de oportunidade da Fase 23.

### A3. Falhas silenciosas e conflitos

| Achado | Números | Situação |
|---|---|---|
| Respostas de IA fora do formato | 14 de 120 chamadas (11,7%), todas em 15/12 entre 04:00 e 05:00 UTC | Recusadas pela validação: viraram WAIT e foram contadas como `falha_tecnica`. Não houve decisão com JSON incompleto, e não se repetiram depois |
| Pausa automática da IA de ORACLE e PULSE | 12 + 12 eventos entre 05:00 e 11:00 de 15/12 | É a proteção de custo funcionando, e está registrada |
| ORACLE sem orçamento diário de tokens | 2 eventos às 23:00 de 15/12 | O teto funcionou; nenhum efeito na decisão, porque ORACLE é descritivo |
| Conflito frequente de indicadores | Nas reuniões com conselho, TREND SELL com ADX alto contra VISION com RSI em sobrevenda | Foi o motivo explícito de WAIT do conselho. É legítimo em mercado de baixa, e não é defeito |
| **Silenciosa:** reuniões sem `tipo_wait` | 14 de 94 (início em 14/12, antes da Fase 21) | Só um registro histórico incompleto; as reuniões novas têm o campo |

### A4. Integridade dos dados

- **Candles da produção comparados com a Binance:** 666 candles horários gravados, **0 divergências** de fechamento e de volume.
- **Lacunas na série 2019–2026:** 60 horas faltantes em 20 lacunas por ativo (0,09%). São paradas da própria exchange, e são iguais em BTC e ETH.
- **Replicação das regras:** o sinal do TREND e a objeção de volume, recalculados por fora, conferem com as **94 de 94** reuniões. A reunião da hora H analisa o candle que começou em H−1 h, ou seja, só candles fechados, sem olhar o futuro.

## 24-B — Por que o sistema fica em WAIT

### B1. Produção (94 reuniões)

| Motivo do WAIT | Reuniões | % |
|---|---|---|
| Sem oportunidade de entrada (TREND não virou para BUY) | 28 | 30% |
| Sem evento relevante (porta anterior à Fase 23) | 24 | 26% |
| IA desconectada (chave ausente, antes da ativação) | 28 | 30% |
| Decisão do conselho: conflito de indicadores | 12 | 13% |
| Erro de formato ou teto de saída da IA | 2 | 2% |

O mercado estava em baixa: o TREND deu SELL em 84% das horas. O sistema só compra no mercado à vista e não vende a descoberto. Por isso, nessas horas, **WAIT é o único resultado possível**, e não uma falha.

### B2. Oito anos de dados de 1 h, com as regras atuais replicadas

| | BTC | ETH |
|---|---|---|
| Horas com TREND em BUY | 52,1% | 51,6% |
| Viradas para BUY | 1.403 | 1.378 |
| Sem nenhuma objeção (vira entrada) | 417 (30%) | 392 (28%) |
| Barradas só pelo volume | 378 (27%) | 367 (27%) |
| Barradas só pela divergência com a SMA de 100 | 177 (13%) | 176 (13%) |
| Barradas pelas duas | 431 (31%) | 443 (32%) |

**Frequência esperada:** 809 entradas em cerca de 2.906 dias dão **cerca de 8,4 entradas a cada 30 dias**, somando os dois ativos. O critério F1 do teste oficial exige pelo menos 20 operações completas. Por isso, **o resultado mais provável em 15/01 é "inconclusivo por amostra"**, como o pré-registro já previa. Para chegar a 20 operações, seriam necessários cerca de 72 dias.

### B3. Os filtros ajudam ou atrapalham?

Diagnóstico com custo de 0,15% por lado, só dentro da amostra de BTC e ETH. **Não é seleção de estratégia.**

| Variante | BTC: operações, acerto, profit factor, acumulado | ETH: operações, acerto, profit factor, acumulado |
|---|---|---|
| Regra atual (virada sem objeção) | 417 · 31% · **1,06** · +3,8% | 392 · 35% · **1,13** · +34% |
| Qualquer hora em BUY sem objeção (porta antiga) | 997 · 31% · 1,02 · −35% | 972 · 34% · 1,07 · −1% |
| Virada ignorando o volume | 796 · 31% · 1,10 · +37% | 760 · 31% · 1,05 · −15% |
| Cruzamento puro, sem filtro | 1.404 · 28% · 0,98 · −64% | 1.378 · 31% · 1,01 · −65% |
| Comprar e manter | +1.058% | +777% |

**Diagnóstico:**
1. **O WAIT constante é legítimo.** Os filtros cortam sobretudo operações ruins: sem eles, o resultado vai de cerca de 0% a −64%. A porta da Fase 23, que só age na virada, também é melhor que a antiga.
2. **Afrouxar os critérios não resolve.** Mais operações pioram o resultado depois dos custos. O efeito do filtro de volume é inconsistente: ajuda no ETH e atrapalha no BTC, ou seja, é ruído.
3. **O problema central não é o WAIT, é a falta de vantagem estatística.** A regra atual tem profit factor de 1,06 a 1,13 e rende uma fração ínfima do comprar-e-manter. Isso é coerente com a Fase 22. Mais operações com esse mesmo sinal não trariam rentabilidade.
4. Não há falha de implementação nem problema de dados: a replicação foi de 94 de 94 e os candles têm 0 divergências.

## 24-E — Economia do sistema

### E1. Custos reais

Fonte: assinaturas na Hostinger (leitura pelo conector) e a tabela `ai_calls`.

| Item | Custo | Observação |
|---|---|---|
| VPS KVM 2 (2 núcleos, 8 GB) | **R$ 108,99/mês** | ⚠ **Sem renovação automática: expira em 14/01/2027 às 13:24 UTC, cerca de 10,5 h antes do fim da janela oficial** |
| IA (Anthropic) | US$ 0,45 em 15/12 e US$ 0,05/dia desde a Fase 23 (≈ US$ 1,5/mês) | Dentro dos tetos de US$ 0,50/dia e US$ 5/mês |
| Dados de mercado, notícias e macro | US$ 0 | Só fontes públicas gratuitas |
| Domínio .TECH | R$ 333,08/ano (≈ R$ 27,76/mês) | Não está claro se pertence a este sistema; não foi contado |
| Hospedagem web e Ecommerce Growth | R$ 72,99 e R$ 24,99/mês | Outros sites (regra: não alterar), não atribuídos ao sistema. O Ecommerce está em teste com **renovação automática em 14/01/2027** |
| Taxas de negociação | 0,10% por lado mais 0,05% de derrapagem, ou seja, **0,30% por operação completa** | Na regra atual, consomem **cerca de 81% (BTC) e 62% (ETH) do ganho bruto** médio por operação |

### E2. Ponto de equilíbrio

- **Custo fixo do sistema:** VPS mais IA ≈ **R$ 108,99 + US$ 1,5 por mês**, ou cerca de R$ 117 a R$ 119/mês a uma cotação de referência de R$ 5,50 a R$ 6,00 por US$.
- **Retorno líquido mensal necessário** só para pagar a infraestrutura = custo fixo ÷ capital:
  - R$ 5.000 de capital: **≈ 2,4%/mês (≈ 32%/ano)**;
  - R$ 10.000: **≈ 1,2%/mês (≈ 15%/ano)**;
  - R$ 50.000: **≈ 0,24%/mês (≈ 2,9%/ano)**.
- **Regra atual:** a replicação histórica rende cerca de 0,5%/ano (BTC) e 4,3%/ano (ETH) antes dos custos fixos. **Abaixo do ponto de equilíbrio** em qualquer capital até cerca de R$ 50.000, e muito abaixo do comprar-e-manter.

### E3. IA substituível por cálculo determinístico

- O conselho de IA nunca discordou das regras (0 de 64 na Fase 23).
- Os 16 agentes descritivos não influenciam a decisão.
- ORACLE e PULSE, os maiores consumidores de chamadas, são descritivos.
- **Recomendação para depois de 15/01, não aplicada agora porque o protocolo está congelado:**
  - tirar a IA de ORACLE e PULSE do ciclo horário e gerar o resumo uma vez por dia;
  - manter o conselho só na virada para BUY, como já é hoje.
- **Economia estimada:** de cerca de US$ 1,5/mês para menos de US$ 0,5/mês, sem efeito na decisão, porque a contribuição medida desses agentes é zero.
