> Cópia do relatório mantido no repositório do frontend (`research/PROTOCOLO.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Protocolo da auditoria de rentabilidade (registrado antes de qualquer resultado)

Data do registro: 13/12/2026. Este arquivo foi commitado **antes** de baixar os dados históricos e de rodar
qualquer simulação. Ele não deve ser alterado depois que os resultados existirem; mudanças entram como
adendo datado no fim do arquivo, explicando o motivo.

## Objetivo

Medir, com o código que realmente roda, por que as simulações apresentam prejuízo, quanto vem de custos, e se
alguma combinação de agentes mostra vantagem estatística depois dos custos. Somente simulação; nenhum dinheiro real.

## O que é avaliado

1. **Frontend, modo local** (`src/lib/agents/pipeline.ts` → `ANALYSTS`, `challenge`, `decide`;
   `src/lib/quant/risk-engine.ts` → `evaluateRisk`; `src/lib/quant/simulator.ts` → `submitMarketOrder`;
   stop e alvo do SHIELD como em `src/lib/store.ts`). As funções são importadas, não reescritas.
2. **Backend oficial em modo de regras** (`PALACIO_RULES_FALLBACK=1`), reproduzido no repositório do backend
   com as funções de `orchestrator/analysts.py`. Sem IA conectada e com o padrão `PALACIO_RULES_FALLBACK=0`,
   o backend decide sempre WAIT (verificado no código e no banco local de 13/12/2026: 15 reuniões, 15 WAIT,
   0 ordens).
3. **Referências**: ficar sem operar; comprar e manter; cruzamento de médias simples SMA 10/30.

## Dados

- Fonte: Binance, dados públicos (`data-api.binance.vision/api/v3/klines`), sem credenciais.
- Ativos: BTCUSDT e ETHUSDT. Período do candle: 1h. Horários em UTC (milissegundos desde 1970).
- Janela: 01/01/2022 00:00 UTC até 11/12/2026 23:00 UTC (último candle fechado completo do dia 11).
- Os arquivos baixados ficam fora do Git; o Git guarda o script de download e o hash SHA-256 de cada arquivo.

## Divisão temporal (fixada agora)

| Parte | Início (UTC) | Fim (UTC) | Uso |
|---|---|---|---|
| Desenvolvimento | 01/01/2022 | 30/06/2024 | investigar, diagnosticar, formular hipóteses |
| Validação | 01/07/2024 | 30/06/2025 | confirmar ou descartar hipóteses do desenvolvimento |
| Teste final | 01/07/2025 | 11/12/2026 | **reservado**: rodado uma única vez, no fim, sem ajustar nada depois |

Cada parte usa até 500 candles anteriores ao seu início apenas como histórico (aquecimento dos indicadores), como
o frontend faz ao carregar 500 candles. Nenhuma decisão usa candle posterior ao momento da decisão.

## Regras de simulação

- Uma sessão de decisão a cada candle de 1h fechado, com os 500 candles fechados anteriores (como `runSession`).
- Execução ao preço de fechamento do candle da decisão, com o deslizamento e a taxa do próprio código
  (frontend: taxa 0,10% e 5 bps por lado). Teste de sensibilidade com custos maiores e menores.
- Stop e alvo verificados nos candles seguintes pela máxima e mínima; se os dois forem tocados no mesmo candle,
  conta-se o stop (hipótese conservadora). Saída ao preço do gatilho com deslizamento e taxa.
- Livro de ofertas histórico não existe na fonte gratuita: FLOW fica "sem dados" no replay (no uso ao vivo ele
  participa). Esta diferença é declarada como limitação.
- Capital virtual inicial: 10.000 USDT por ativo, limites padrão do motor de risco do frontend.

## Métricas

Resultado bruto e líquido, taxas, deslizamento, número de operações, taxa de acerto, ganho e perda médios,
expectativa por operação, fator de lucro, drawdown máximo, Sharpe e Sortino (retornos diários), exposição.

## Estatística

- Intervalos de confiança de 95% por bootstrap em blocos de dias (bloco de 7 dias, 5.000 reamostragens, semente fixa).
- Ablação: retirar um agente de cada vez dos sinais da decisão; comparar com a versão completa nos mesmos dados.
  Diferenças avaliadas por bootstrap pareado em blocos; correção de Holm para comparações múltiplas (α = 5%).
- Nenhum parâmetro é ajustado com o teste final. Nenhuma estratégia é alterada para "fazer o histórico ficar
  lucrativo". Resultados negativos são publicados.
- Viés de sobrevivência: BTC e ETH foram escolhidos por serem os ativos do backend, não por desempenho; o uso de
  apenas dois ativos sobreviventes é declarado como limitação.
