> Cópia do relatório mantido no repositório do frontend (`research/STRATEGY_VALIDATION.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Validação estatística das estratégias (ETAPAS 03, 06 e 07)

Auditoria de rentabilidade — branch `research/profitability-audit`. Simulação apenas.

## 1. Protocolo (registrado antes dos dados)

O protocolo foi gravado em `research/PROTOCOLO.md` (commit `9bbcf28`) **antes** do download dos candles:

| Segmento | Período (UTC) | Uso |
|---|---|---|
| Desenvolvimento | 2022-01-01 → 2024-06-30 | Investigação e ablação |
| Validação | 2024-07-01 → 2025-06-30 | Confirmação |
| Teste final | 2025-07-01 → 2026-12-11 | **Reservado; executado uma única vez, no fim** |

- **Nenhum parâmetro foi ajustado** em nenhum segmento. A única mudança avaliada, a correção do arredondamento do CAPITAL, é a correção de um defeito de código encontrado no desenvolvimento. Não foi escolhida para melhorar o resultado e foi aplicada igualmente nos três segmentos.
- 500 candles de aquecimento antes de cada período; decisão no fechamento de cada candle de 1 hora; custos do próprio código (taxa de 0,1% e deslizamento de 5 bps por lado); stop e alvo pela máxima e mínima dos candles seguintes, e, se os dois forem tocados no mesmo candle, conta o stop.
- **Estatística:** bootstrap em blocos móveis de 7 dias sobre os retornos diários (5.000 reamostragens, semente fixa 20261213); bootstrap simples sobre as operações; ablação por comparação pareada (mesmos dias) com **correção de Holm** para as comparações múltiplas de cada ativo e período (α = 5%).
- **Referências:** não operar; comprar e manter (10% e 100% do capital, com custos); cruzamento EMA 12/26 com 100% do capital.

Não foi feito walk-forward com reotimização porque nenhuma estratégia tem parâmetros sendo escolhidos. Os três segmentos em sequência funcionam como um teste fora da amostra de janela fixa.

## 2. Resultado do sistema (frontend, com a correção)

| Segmento | Ativo | Líquido (USDT) | IC 95% do retorno total | IC 95% do resultado médio por operação | Comprar e manter 10% |
|---|---|---|---|---|---|
| Desenvolvimento | BTC | +125,04 | −5,81% a +9,25% | −0,29% a +0,41% | +3,54% |
| Desenvolvimento | ETH | −330,60 | −9,55% a +4,01% | −0,46% a +0,21% | −0,68% |
| Validação | BTC | −361,60 | −8,06% a +1,17% | −0,73% a +0,14% | +7,02% |
| Validação | ETH | −290,60 | −8,70% a +4,40% | −0,69% a +0,22% | −2,79% |
| **Teste final** | BTC | **−181,90** | −4,96% a +1,80% | −0,73% a +0,26% | −5,63% |
| **Teste final** | ETH | **−117,80** | −6,86% a +5,37% | −0,51% a +0,36% | −4,18% |

**Em nenhum dos 6 casos o intervalo de confiança do resultado médio por operação exclui zero.** Não há vantagem estatisticamente demonstrada, nem positiva nem negativa. O sistema expõe em média 17% a 31% do capital, por isso seus resultados não são diretamente comparáveis a comprar e manter 100%.

Backend (modo de regras): o intervalo de 95% do resultado médio **bruto** por operação inclui zero nos 6 casos. O do resultado **líquido** fica inteiramente abaixo de zero em 3 dos 6 (ETH desenvolvimento, ETH validação, BTC teste final): depois dos custos, o backend em modo de regras **perde de forma estatisticamente detectável** nesses três casos.

## 3. Ablação (ETAPA 03)

O mesmo replay foi repetido sem cada agente (o relatório do agente vira "sem dados"), com os mesmos dados, períodos e custos. A diferença diária média contra o sistema completo foi testada por bootstrap pareado, com correção de Holm.

| Variante | Efeito observado | p ajustado (Holm) nos 6 casos | Conclusão |
|---|---|---|---|
| sem VISION | varia de sinal | ≥ 0,687 | Contribuição não demonstrada |
| sem TREND | varia de sinal | 1,000 | Contribuição não demonstrada |
| sem VOLUME | varia de sinal | ≥ 0,239 | Contribuição não demonstrada |
| sem LEVELS | varia de sinal | ≥ 0,558 | Contribuição não demonstrada |
| sem CHRONOS | piora em 4 de 6 | ≥ 0,186 | Contribuição não demonstrada (p sem correção 0,019 em BTC desenvolvimento) |
| sem MULTIVERSE | varia de sinal | 1,000 | Contribuição não demonstrada |
| sem EINSTEIN | varia de sinal | ≥ 0,558 | Contribuição não demonstrada |
| sem objeção dos pendentes | igual a "sem EINSTEIN" nos 6 casos | ≥ 0,558 | Contribuição não demonstrada |
| sem SENTINEL | idêntico em 4 de 6; pequena diferença no desenvolvimento | 1,000 | Sem efeito demonstrado |
| sem ATLAS | **idêntico** nos 6 casos | — | Não influencia nenhuma decisão |
| sem FLOW | **idêntico** nos 6 casos | — | Sem histórico de livro de ofertas: não avaliável |

**Nenhum agente tem contribuição estatisticamente demonstrada.** Isso não prova que sejam inúteis; com 75 a 247 operações por caso, o teste só detectaria efeitos grandes.

Grupos pedidos na ETAPA 03:
- **"Todos os agentes"**: a linha "completo" acima.
- **"Só matemática"**: é o sistema inteiro, porque não há IA conectada em nenhum dos dois motores.
- **"Matemática + IA"** e **"grupos com IA"**: **não executáveis** sem chamadas reais de IA, que exigem orçamento autorizado pelo proprietário. Não foram simuladas para não inventar respostas.

## 4. Custos (ETAPA 07)

| Variante (frontend) | Desenvolvimento BTC / ETH | Validação BTC / ETH | Teste final BTC / ETH |
|---|---|---|---|
| Custo zero | +759,4 / +438,7 | −38,6 / +71,4 | +2,7 / +282,1 |
| Custos pela metade | +430,7 / +52,1 | −205,4 / −88,9 | −101,3 / +99,1 |
| **Custos reais** | **+125,0 / −330,6** | **−361,6 / −290,6** | **−181,9 / −117,8** |
| Custos em dobro | −490,9 / −936,9 | −669,1 / −588,1 | −382,2 / −563,6 |

A diferença entre custo zero e custo real é significativa em todos os casos (p ≤ 0,001). **O resultado é dominado pelos custos.**

Outros custos:
- **IA:** 0 USD; nenhuma chamada.
- **Dados:** 0 USD; API pública da Binance.
- **Infraestrutura:** não medida. O backend ainda não está publicado em servidor.
- **Cálculo da auditoria:** ≈ 14 ms por sessão de decisão no frontend; ≈ 25 minutos para os 3 segmentos e 15 variantes.

## 5. Monte Carlo, estresse e sensibilidade

- **Bootstrap temporal em blocos:** é a base de todos os intervalos acima.
- **Estresse de custos:** com custos em dobro, todos os 6 casos ficam negativos e o drawdown chega a 10,02% (ETH desenvolvimento), quando o próprio motor de risco passa a recusar compras por "Drawdown máximo" (786 recusas): o limite independente funcionou.
- **Sequências:** até 10 perdas seguidas; maior perda acumulada numa sequência: −174,91 USDT.
- **Regimes** (EINSTEIN na entrada): operações em regime lateral tiveram média negativa no BTC desenvolvimento (de −0,14% a −0,59% por grupo), mas cada grupo tem menos de 30 operações. **Não há conclusão.** Detalhes em `research/lab/RELATORIO_LAB.md`.
- **Sensibilidade de parâmetros:** não feita, de propósito. Testar grades de parâmetros sem uma hipótese registrada aumentaria o risco de sobreajuste. Fica como próximo experimento do laboratório, com registro prévio.

## 6. Sobreajuste e viés de sobrevivência

- **Sobreajuste:** baixo risco nesta auditoria, porque nenhum parâmetro foi escolhido olhando os dados. O CHRONOS reutiliza a mesma janela 70/30 a cada sessão, e a parte "fora da amostra" dele vira, com o tempo, dentro da amostra. Isso afeta a interpretação do agente, não esta auditoria.
- **Viés de sobrevivência:** só BTC e ETH, os dois maiores criptoativos sobreviventes. Os resultados não se estendem a outros ativos.
