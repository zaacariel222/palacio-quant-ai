# Protocolo Longitudinal de Spread Real — 14 dias (22/12/2026)

- **Autora:** Manu (Analista de Inteligência Externa) — Missão 5 da Diretriz [t13u]
- **Status:** PROTOCOLO PREPARADO — **NÃO INICIADO**. Nenhuma coleta longitudinal executada, nada instalado na VPS, nenhum agendamento criado, nenhuma ordem executada.

## 1. Amostra piloto preservada

Os **183 registros** de 22/12/2026 (aproximadamente **8 minutos**, manhã de dia útil, 16 combinações corretora/par) em `investigacao_spread_real_2026-12-22.{json,md}` ficam preservados como **AMOSTRA PILOTO**. **Eles não substituem os custos oficiais do Palácio Quant AI.**

## 2. Escopo

- **Pares prioritários:** BTC/USDT, ETH/USDT, BTC/BRL, ETH/BRL.
- **Corretoras:** Binance (4 pares), OKX Brasil (4), Bybit (BTC/USDT e ETH/USDT; pares BRL não suportados), Foxbit (4), Mercado Bitcoin (BTC/BRL e ETH/BRL).
- **Duração:** 14 dias corridos, incluindo ao menos 2 fins de semana completos.
- **Fontes:** apenas APIs públicas gratuitas de livro de ofertas e klines públicos.

## 3. Estratificação obrigatória

| Dimensão | Estratos |
|---|---|
| Faixa horária (BRT) | Madrugada 00–06 · Manhã 06–12 · Tarde 12–18 · Noite 18–24 |
| Tipo de dia | Dias úteis · Finais de semana (feriados registrados à parte) |
| Regime de volatilidade | Baixa (< P25) · Normal (P25–P90) · Alta (> P90), pela amplitude da vela horária |

Limiares congelados antes da coleta (bps, klines 1h de 08/12 a 22/12): BTC/USDT P25 62,45 / P90 183,04; ETH/USDT 61,71 / 200,73; BTC/BRL 60,72 / 175,58; ETH/BRL 53,81 / 186,67.

Cobertura mínima: 30 observações válidas por estrato e combinação; abaixo disso, estrato marcado INSUFICIENTE.

## 4. Schema obrigatório por observação (10 campos)

| Campo | Descrição |
|---|---|
| `timestamp_utc` | Instante da consulta, ISO-8601 UTC |
| `melhor_compra` | Melhor bid |
| `melhor_venda` | Melhor ask |
| `preco_medio` | (melhor_compra + melhor_venda) / 2 |
| `spread_bps` | (melhor_venda − melhor_compra) / preco_medio × 10000 |
| `profundidade` | Níveis e notional nos 20 primeiros níveis e até R$ 500 por lado |
| `impacto_estimado_r500` | Impacto **estimado no livro** para R$ 500 (bps); null se profundidade insuficiente |
| `taxa_aplicavel` | Taxa maker/taker pública base, com fonte e data |
| `latencia_consulta_ms` | Latência da consulta |
| `qualidade_dado` | VALIDA, LIVRO_CRUZADO, PROFUNDIDADE_INSUFICIENTE, RESPOSTA_ATRASADA, ERRO_HTTP, LIMITE_TAXA, DADO_DESATUALIZADO |

## 5. Impacto estimado no livro ≠ execução realizada

`impacto_estimado_r500` é o custo teórico de atravessar o livro visível no instante do snapshot. **Execução efetivamente realizada** inclui latência, fila, mudanças do livro e taxas cobradas, e só existiria com ordens reais. Este protocolo **não executa ordens** e, portanto, **não mede execução realizada**.

Estatísticas previstas por estrato: mediana, média, P90, P95, P99, cobertura temporal e contagem de observações válidas/inválidas.

## 6. O que pode ser feito com as duas rotinas existentes

Rotinas existentes: (1) relatório diário da Manu às 07:00 BRT; (2) Monitor GitHub por evento.

**Pode:**
- Relatório diário 07:00 BRT: 1 snapshot por combinação durante a execução já existente, sem novo agendamento → no máximo **14 observações por combinação em 14 dias**, todas na **manhã** e majoritariamente em dias úteis (10 úteis + 4 de fim de semana). Útil como **verificação de sanidade diária**.
- Monitor GitHub: snapshots oportunistas quando houver disparo por commit; horários irregulares e enviesados para momentos de publicação. Registrar separadamente como oportunistas.
- Classificar a posteriori o regime de volatilidade de cada observação com klines 1h públicos gratuitos.

**Não pode / insuficiente:**
- As duas rotinas **não** cobrem de forma representativa madrugada, tarde e noite, nem garantem amostra em alta ou baixa volatilidade.
- Não alterar frequência/gatilho do monitor nem criar rotina nova sem autorização; não instalar nada na VPS.

**Exige autorização futura do fundador:** coleta passiva externa dedicada (ex.: 1 snapshot a cada 5 min por 14 dias = 4.032 observações por combinação; a cada 15 min = 1.344), com APIs públicas gratuitas. Nada disso será instalado ou agendado sem autorização explícita.

**Conclusão:** com as rotinas existentes, a amostra de 14 dias seria apenas um piloto ampliado de sanidade matinal, não uma amostra longitudinal representativa.
