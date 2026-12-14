# Auditoria individual dos 24 agentes — Fase 07 (14/12/2026)

Complementa `docs/fase-06-4/AGENTS_AUDIT.md` (função, entradas, comportamento sem dados) com os campos pedidos na Fase 07.

**Evidências**
- **VPS:** 4 reuniões reais (BTC e ETH, 14:05 e 15:00 UTC), em `docs/fase-06-4/evidencia-vps/`.
- **Beta local:** 14 reuniões reais.
  - O beta usou fontes e configurações variadas ao longo do dia, por isso só serve como indicação.
  - CHALLENGER e MAGNUS aparecem "ok" em 12 delas porque o beta estava com `RULES_FALLBACK=1`. No VPS está desligado (0), por decisão de segurança.
- **Amostra pequena.** Taxas de falha com 4–18 reuniões são indicação, não estatística. O registro horário (`/var/log/palacio-continuidade.log`) amplia a amostra automaticamente.

## Fatos comuns a todos

- **Frequência:** 1 execução por candle de 1 h fechado, por ativo, ou seja 48 por dia. Fontes externas: no máximo 20 s por ciclo; IA: 30 s por chamada.
- **Memória.**
  - Cada agente com status "ok" grava 1 entrada por reunião, mais 1 entrada coletiva: no VPS, 21 por reunião (84 após 4 reuniões).
  - **Só os 4 agentes de IA leem memória:** as 3 últimas entradas próprias mais as 3 coletivas.
  - Os outros 20 gravam, mas **nenhum código lê o que eles gravam**. A memória deles hoje é só auditoria, não aprendizado. Proposta em `ARQUITETURA_IA.md`, item 5.
- **Contribuição para decisões hoje: nenhuma decisão de mercado foi tomada.** Sem IA, o MAGNUS fica desconectado e a decisão é sempre WAIT, com 0 ordens. Os analistas produzem evidência registrada, mas ainda não influenciaram nenhuma ordem. A avaliação dessas WAIT contra o preço seguinte está em `research/fase07/avaliacao_decisoes.py`; ela classifica proteção, neutra ou oportunidade perdida e **não** é mérito dos agentes.
- **Custo:** os 20 determinísticos ou por regras custam US$ 0. Os 4 de IA estão em `ARQUITETURA_IA.md`.

## Prioritários

| Agente | Responsabilidade | Entrada | Falhas VPS / beta | IA necessária? | Custo estimado (cenário C) | Observação |
|---|---|---|---|---|---|---|
| **SUPERVISOR** | Consolidar os analistas 01–14 numa síntese | Relatórios do campo + memória | 4/4 desconectado; 14/14 | Sim, para síntese em texto. Uma versão por regras (contagem de sinais e objeções) seria possível sem IA | US$ 0,002/dia (Haiku) | Hoje não existe versão por regras dele |
| **CHALLENGER** | Encontrar divergências e objeções | SUPERVISOR + campo | 4/4 desconectado; 2/14 (12 ok por regras) | Não para juntar objeções: o modo por regras já faz isso. Sim para contra-argumentar | US$ 0,17/dia (Sonnet) | Candidato a ficar só em regras e economizar o maior custo |
| **STRATEGIST** | Propor plano (entrada, saída, tamanho) | SUPERVISOR + CHALLENGER | 4/4; 14/14 | Sim, no desenho atual | US$ 0,17/dia | O tamanho final é sempre decidido pelo motor de risco |
| **MAGNUS** | Decidir BUY, SELL ou WAIT | Todo o conselho | 4/4 desconectado; 2/14 (12 ok por regras) | Sim, no desenho atual. Sem ele: WAIT seguro | US$ 0,17/dia | Subordinado ao motor de risco independente, que pode vetar |

## Demais 20

Na coluna "Falhas", o número antes da barra é o resultado no VPS (de 4 reuniões) e o número depois é o do beta local (de 14).

| # | Agente | Fontes | Falhas | Redundância encontrada | IA? |
|---|---|---|---|---|---|
| 01 | ATLAS | Candles Binance | 0 / 0 | Qualidade dos dados se sobrepõe ao SENTINEL | Não |
| 02 | ORACLE | RSS de notícias | 0 / 14 (beta sem rede de notícias) | — | Não (regras); a IA só melhoraria a leitura |
| 03 | PULSE | Medo e Ganância | 0 / 12 | — | Não |
| 04 | LEVIATHAN | blockchain.info, mempool.space | 0 / 12 (fonte indisponível no beta) | — | Não |
| 05 | MACRO | BLS, Tesouro, FOMC | 0 / 12 | — | Não |
| 06 | VISION | Candles | 0 / 0 | RSI, MACD e Bollinger se sobrepõem a TREND e LEVELS | Não |
| 07 | TREND | Candles | 0 / 0 | **Mesma regra SMA 10/30 que o CHRONOS testa** | Não |
| 08 | VOLUME | Candles | 0 / 0 | — | Não |
| 09 | FLOW | Livro de ofertas | 0 / 0 | — | Não |
| 10 | LEVELS | Candles | 0 / 0 | Ver VISION | Não |
| 11 | EINSTEIN | Retornos | 0 / 0 | — | Não |
| 12 | CHRONOS | Candles | 0 / 0 | Ver TREND (backtest da mesma regra) | Não |
| 13 | MULTIVERSE | Retornos | 0 / 0 | — | Não |
| 14 | NEURAL | Candles | 0 / 0 | Sem contribuição mensurável na Fase 06.2 | Não |
| 15 | GUARDIAN | Carteira | 0 / 0 | **GUARDIAN, CAPITAL e SHIELD leem a mesma carteira** | Não |
| 16 | CAPITAL | Carteira | 0 / 0 | Ver GUARDIAN | Não |
| 17 | SHIELD | Carteira + cotação | 0 / 0 | Ver GUARDIAN | Não |
| 18 | SENTINEL | Candles + idade das cotações | 0 / 0 | Ver ATLAS. O SENTINEL é o que **bloqueia** entradas | Não |
| 23 | EXECUTOR | Motor de risco | 0 / 0 | — | Não |
| 24 | AUDITOR | Todos | 0 / 0 | — | Não |

**Redundâncias: decisão do proprietário. Nada foi removido nem fundido**, porque a regra é manter os 24. A fusão de TREND com CHRONOS e de GUARDIAN, CAPITAL e SHIELD reduziria o contexto enviado à IA sem perder informação.
