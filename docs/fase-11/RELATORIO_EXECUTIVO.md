# Fase 11 — Relatório executivo (14/12/2026)

Nada aqui é projeção. Cada número vem de comando executado, teste ou consulta ao banco; o que não foi comprovado
está marcado como pendente.

## 1. O que está funcionando na VPS (verificado)

| Item | Estado | Evidência |
|---|---|---|
| API + trabalhador | no ar, saudáveis | `docker ps` healthy; imagem do commit 7cce7fd (reserva: `reserva-d2ebc0c`, `reserva-e537400`) |
| Conselho de 24 agentes | reunião a cada candle de 1 h, BTC e ETH, sem navegador | 16 reuniões entre 14:05 e 21:00 UTC (+22:00), 24/24 executados em cada |
| Telas autenticadas | carteira, ordens, histórico, reuniões, relatórios, memória, custos, risco, auditoria e curva leem só o backend | frontend dcf098f publicado (reserva `palacio-frontend:reserva-e30c3f5`); conferido no navegador: Relatórios = 16 decisões da API |
| Curva e rentabilidade por conta | `/api/performance` e `/api/portfolio/returns` por conta; sem histórico = nulo | teste de isolamento duas contas; rota publicada (401 sem login) |
| Laboratório 24/7 | contêiner isolado (0,5 CPU, 768 MB, rede interna sem internet, disco só leitura, logs rotativos, reinício automático, pausa por carga/memória, cota de disco) | 320 000 simulações concluídas; pico 40 MB; carga da VPS 0,18; reinício no meio retomou sem duplicar lote |
| Carteiras comparativas | regras sem IA, adaptativa (Grok), SMA 20/50, comprar e manter, caixa, sistema oficial | rotina diária 00:20 UTC; 1ª execução: 16 reuniões processadas, 0 operações |
| Relatórios e alertas | relatório diário 00:20; alertas a cada 5 min (API, contêineres, reunião atrasada, disco, memória); laboratório escreve relatório próprio | cron `/etc/cron.d/palacio-fase09` e `palacio-pesquisa` |

## 2. Quantos agentes estão realmente operacionais

- **20 de 24** executam com dados reais em todas as reuniões; **4** (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS)
  estão desconectados por falta da chave da Anthropic.
- **0 de 24 mudam a decisão oficial hoje**: as 16 decisões foram WAIT porque o MAGNUS está desconectado e o modo de
  regras está desligado. O sistema oficial, hoje, equivale a ficar em caixa. Detalhes em `AUDITORIA_AGENTES.md`.

## 3. Resultados financeiros comprovados

- **Carteiras reais simuladas (prospectivas):** nenhuma operação até agora. Sistema oficial 10 000,00 (0,00%);
  SMA 20/50 sombra fora do mercado desde 14/12; adaptativa fora; regras sem IA 0 operações (TREND SELL o dia todo).
  **Não há resultado financeiro prospectivo a declarar** — o período tem horas, não semanas.
- **Histórico congelado (2017–2026, diário, custos oficiais, 100% do capital):** ver
  `/var/lib/palacio-laboratorio/dados/relatorios/2026-12-14.md`. Com Holm sobre 16 comparações:
  - SMA 50/200: rejeitada nos 4 ativos. Adaptativa do Grok: rejeitada em BTC, SOL e BNB; inconclusiva em ETH.
  - SMA 20/50 (a da sombra): inconclusiva nos 4.
  - SMA 10/30: candidata a teste prospectivo em ETH e SOL, mas no walk-forward perdeu para comprar e manter em BTC,
    SOL e BNB fora da amostra, com drawdowns de −54% a −83%. **Não há evidência suficiente para promover nada.**
  - Isso é teste em dados passados com exposição total; o motor oficial usa 5% do caixa por ordem.

## 4. Testes executados

- Backend: suíte completa 205 aprovados / 8 pulados (PostgreSQL e Redis só no CI), mais 17 do laboratório e 5 das
  carteiras e da memória sem informação futura.
- Frontend: tsc limpo; vitest 95/95 (inclui telas autenticadas lendo só a API e recusa de 2FA exibida como está).
- Na VPS: benchmark do laboratório, reinício no meio da execução, isolamento de rede do laboratório, rota nova
  publicada, telas conferidas no navegador contra a API.

## 5. Revisão do laboratório do Grok (4dbd855) — problemas corrigidos na reimplementação `research/fase11`

1. Dados não congelados (baixava os últimos 1000 dias a cada execução) → retrato imutável com sha256, desde 2017.
2. Checkpoint aceitava retomar com outro conjunto de dados e não era atômico → SQLite transacional, chave inclui
   retrato, parâmetros e versão do código; amostra *i* tem semente própria (retomar = mesmo resultado, testado).
3. Bootstrap e Monte Carlo sem hipótese nem valor-p → Monte Carlo nulo com valor-p e bootstrap estacionário pareado
   contra comprar e manter, com correção de Holm.
4. Sharpe "reinvest" dividia pelo capital inicial → retornos diários sobre o patrimônio.
5. Walk-forward não escolhia nada no treino e tinha um dia extra de atraso → escolha só no treino (inclui caixa),
   alinhamento explícito (decide no fechamento t, opera o dia t+1), testado contra vazamento.
6. Limiares do seletor adaptativo sem validação → mantidos congelados e testados fora da amostra: rejeitado.

## 6. IA paga — preparada, nenhuma chamada feita

- Responsabilidades mensuráveis nos 4 agentes (config/agents/19–22). MAGNUS nunca envia ordens: passa pelo motor
  de risco e pelo EXECUTOR.
- Memória: cada agente de IA recebe a própria memória, os acertos e erros já vencidos do ativo e a taxa de acerto
  histórica da condição atual — só o que era conhecido no instante da reunião (teste dedicado).
- Orçamento: teto mensal `PALACIO_AI_MAX_MONTHLY_USD=20` já gravado no `.env` da VPS; teto diário e bloqueio
  automático já existiam no gateway (recusa a chamada que ultrapassaria o dia, o mês ou a cota do agente).
- Avaliação A×B: a carteira "regras sem IA" é o sistema sem IA generativa; com a IA autorizada, a carteira
  oficial passa a ser o sistema com IA, e o valor líquido da IA = diferença de patrimônio − custo de API registrado.

**Onde configurar a chave (só você):** no servidor, arquivo `/opt/palacio-quant-ai/.env`:
```
ANTHROPIC_API_KEY=<sua chave>
PALACIO_AI_MAX_DAILY_USD=0.66
PALACIO_AI_MAX_MONTHLY_USD=20
```
Depois recriar api e worker (comando de implantação do `docs/`) e autorizar as chamadas pagas no `/painel`.
Sem qualquer uma das quatro travas, nada pago roda.

## 7. Pendências técnicas

- Binance Spot Testnet: integrada (merge 570318b, autorizado pelo proprietário) e em produção desde edbb236 (15/12
  00:31 UTC); suíte 240/8. Chave mestra do cofre gerada no próprio servidor (não exibida; cópia só do root).
  `/api/binance-testnet/status` responde 200 à conta: não conectada, saque bloqueado, dinheiro real falso, limites =
  oficiais. Ainda não houve ordem real na Testnet: falta a chave HMAC da Testnet. O backup por conta passou a incluir
  as carteiras da Testnet.
- Ablação dos agentes (contribuição individual) precisa de semanas de reuniões e de sinais vencidos.
- Avaliação individual dos 24 agentes no histórico: só o TREND emite direção; os demais não têm o que avaliar
  como previsão. O laboratório avalia regras equivalentes em dados diários, não os agentes horários.
- Rótulo de moeda: custo de IA aparece como "USDT" na Central de custos (é USD).
- PRs dos dois repositórios ainda não abertos (você abre); nada foi para a main.

## 8. O que depende exclusivamente de você

1. Criar a chave HMAC na Binance Spot Testnet e conectá-la na VPS com `/root/palacio-testnet-producao.sh conectar`.
2. Decidir se o modo de regras deve decidir na carteira oficial (hoje desligado: o sistema só faz WAIT).
3. Chave da Anthropic, teto diário e autorização no `/painel` para ligar os 4 agentes de IA.
4. Entrar com a conta administradora com 2FA para ver a trilha de auditoria.
5. Criar o bot do Telegram para os alertas; abrir os PRs.

## 9. O que impede a conclusão do projeto

- Sem a chave da Anthropic, o conselho não decide e o sistema oficial não opera (só WAIT).
- Sem a chave da Testnet, não há evidência de ordem automática real na Testnet.
- Sem semanas de operação, não há resultado financeiro prospectivo que permita afirmar valor de qualquer estratégia.

**O sistema não está pronto para ser declarado concluído.** Está estável, observável e honesto sobre o que não faz.

## 10. Correções do Codex (research/fase11-reconciliacao) — integradas em 15/12/2026

- 013a96e, 03ec9a0, a10d54b: walk-forward como uma carteira contínua que começa em caixa e paga as trocas entre
  janelas; comprar e manter de referência com custo de entrada; preço de referência = último fechamento diário UTC
  completo (recusa série atrasada); saldo do sistema ausente aparece como "indisponível", não como perda.
- Revisão: alinhamento temporal igual ao original; correções válidas. Integração por avanço rápido (sem conflito).
- Testes: os 4 novos + o ajustado passaram; suíte completa 245 aprovados / 8 pulados.
- Checkpoints: o primeiro teste na VPS recalculou tudo — causa: o pacote gerado no Windows converteu LF→CRLF e mudou
  o hash da versão do código. Correção 5c357c1 (a versão ignora a quebra de linha; para arquivos LF o hash continua
  46cff7727e1b). Refeito com o código no formato certo, numa cópia: 1 280 lotes intactos, 0 simulações refeitas,
  4 walk-forwards em 1 s, vereditos idênticos. Em produção: 40 experimentos, 1 280 lotes.
- Walk-forward corrigido (fora da amostra vs comprar e manter): BTC +429,2% vs +707,7%; ETH +1807,3% vs +1238,5%;
  SOL +103,0% vs +145,3%; BNB +1838,6% vs +3610,6%. Conclusões inalteradas.
- Implantação: só `research/` mudou; API e trabalhador não foram reiniciados. Reversão do laboratório:
  `docker tag palacio-laboratorio:reserva-dbfeac7 palacio-laboratorio:fase11` e recriar o serviço sem `--build`.
- Carteiras (15/12 01:05 UTC): regras sem IA processaram 50 reuniões, 0 operações; comprar e manter com custos
  −2,41% (100%) e −0,24% (5% por ativo); demais em caixa. A entrada das referências gravada em 14/12 21:51 usou o
  preço do candle ainda aberto e foi mantida (não se reescrevem dados), anotado aqui.
