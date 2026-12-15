# Fase 12 — auditoria dos 24 agentes e investigação de redundância

Dados: 24 reuniões de produção (14/12 14:05 → 15/12 01:00 UTC), BTC e ETH, 1 h. Script de medição:
resumo, sinal e objeções de cada relatório gravado na trilha `audit/meeting`. Nada foi removido.

## O que cada agente efetivamente produziu

| Agente | Contribuiu | Sinais emitidos | Resumos distintos | Objeções | Observação |
|---|---|---|---|---|---|
| ATLAS | 24/24 | WAIT 24 | 24 | 0 | preço, variação, ATR, correlação e qualidade dos candles |
| TREND | 24/24 | **SELL 24** | 24 | 0 | **único agente que emite sinal direcional** (SMA 10/30 + ADX) |
| CHRONOS | 24/24 | WAIT 24 | 24 | 0 | backtest da SMA 10/30 na janela (mesma regra do TREND) |
| MULTIVERSE | 24/24 | WAIT 24 | 24 | 0 | Monte Carlo das operações da SMA 10/30 (mesma regra) ou cenários de preço |
| CAPITAL | 24/24 | WAIT 24 | **1** | 0 | “exposição 0,00% em 0 ativo(s)” — sem posição, nunca variou |
| SHIELD | 24/24 | WAIT 24 | 2 | 0 | “sem posição em …” — sem posição, nunca variou |
| SENTINEL | 24/24 | WAIT 24 | **1** | 0 | “dados íntegros” — veto de entrada nunca acionado |
| GUARDIAN | 24/24 | WAIT 24 | 1 | 0 | drawdown 0% — sem operação |
| EINSTEIN | 24/24 | WAIT 24 | 23 | 0 | teste t do retorno médio |
| NEURAL | 24/24 | WAIT 24 | 24 | 0 | logística; acerto no teste ~46% (base 42%) |
| VISION | 24/24 | WAIT 24 | 24 | 0 | RSI, MACD, Bollinger, padrões |
| VOLUME | 24/24 | WAIT 24 | 24 | 8 | único analista que levantou objeções |
| FLOW | 24/24 | WAIT 24 | 24 | 0 | spread e desequilíbrio do livro |
| LEVELS | 24/24 | WAIT 24 | 19 | 0 | suporte, resistência, Fibonacci |
| LEVIATHAN | 24/24 | WAIT 24 | 3 | 0 | on-chain (muda poucas vezes ao dia) |
| MACRO | 24/24 | WAIT 24 | 2 | 0 | inflação, juros, FOMC (muda pouco) |
| ORACLE | 24/24 | WAIT 24 | 7 | 0 | manchetes (regras; IA paga não autorizada) |
| PULSE | 24/24 | WAIT 24 | 2 | 0 | Fear & Greed (regras) |
| SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | 0/24 | — | — | — | desconectados: chave Anthropic ausente (US$ 0 gasto) |
| EXECUTOR, AUDITOR | 24/24 | — | — | — | registram ordem (nenhuma) e contagem de relatórios |

## Conclusões sobre os 7 suspeitos

- **TREND × CHRONOS × MULTIVERSE — redundância parcial comprovada no código.** Os três derivam da mesma
  regra (cruzamento SMA 10/30). Só o TREND decide; CHRONOS e MULTIVERSE descrevem a mesma regra dentro da
  janela (retorno e distribuição). Não são cópias (o conteúdo difere e os 24 resumos são distintos), mas
  não trazem informação independente sobre o mercado. **Não removidos**: sem operações, não há como medir
  se mudam o resultado (ablação exige decisões reais). Proposta para decisão do proprietário: reorientar
  CHRONOS para outra família (ex.: rompimento) e MULTIVERSE para risco da carteira, quando houver dados.
- **CAPITAL × SHIELD × GUARDIAN — não redundantes, mas ociosos.** Medem coisas diferentes (exposição,
  resultado da posição, drawdown). Constantes porque a carteira oficial nunca operou. São travas que só
  trabalham com posição aberta; removê-los seria reduzir proteção.
- **ATLAS × SENTINEL — sobreposição pequena.** Os dois olham lacunas de candles; só o SENTINEL confere
  atraso de cotação e tem **poder de veto** sobre compras. Mantidos: o veto não pode depender do ATLAS.

## Pontos fracos reais (sem maquiagem)

1. **Indicadores individuais de qualidade existem só para o TREND**: é o único com previsões BUY/SELL
   registradas. Os demais não emitem sinal; a “qualidade” deles hoje é cobertura (contribuiu/falhou) e a
   contribuição registrada no dossiê de cada decisão. Medir valor preditivo deles exige definir uma
   previsão verificável por agente — pendente, decisão de desenho.
2. **Nenhuma operação oficial** desde o início: com `PALACIO_RULES_FALLBACK=0` e o conselho de IA sem
   chave, toda decisão é WAIT. A carteira “regras sem IA” (sombra) também ainda não operou (TREND SELL o
   tempo todo e nenhuma compra autorizada pelas regras).
3. As primeiras previsões do TREND vencem em 15/12 14:00 UTC; só então há acerto/erro real a medir.

## O que a Fase 12 acrescentou a todos os agentes

- **Dossiê de cada decisão** (`meeting.dossie` e `GET /api/decisions/{id}/dossie`): contexto, evidências a favor
  e contra, qualidade dos dados, risco, custos, exposição, motivo, contribuição de cada agente e contagem
  **esperados / recebidos / analisados / descartados / pendentes** (24 esperados por reunião).
- **Memória científica** (`/api/aprendizado`): acerto e deterioração por agente (últimas 20 × 20 anteriores),
  erros recorrentes (≥10 casos, acerto <40%), oportunidades perdidas, fontes desatualizadas (≥50% sem
  contribuição nas últimas 48 reuniões) e mudança de regime (ATR recente × base). Tudo filtrado pelo instante
  da decisão; nenhum peso, limite ou estratégia muda sozinho. O resumo vai para o conselho em toda reunião.
