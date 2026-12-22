# Controladoria Financeira — respostas às 10 perguntas

> Simulação (Binance Spot Testnet/replay); nenhuma operação financeira real, nenhuma chamada paga, nenhum dado reservado (≥ 2026-12-16) lido, protocolos congelados e motor de risco intactos. Tudo abaixo é reproduzível pelos scripts de `research/homologacao/controladoria/` (testes: `tests/test_fc_metricas.py`, `tests/test_fc_controladoria.py`). Não é aconselhamento financeiro. Detalhes: `CONTROLADORIA_INVENTARIO.md`, `CONTROLADORIA_BENCHMARK.md`, `CENTRAL_FINANCEIRA.md`.

## O que foi confirmado diretamente nos registros (item 3)

Fonte: `research/fase24/auditoria_24k/OPERACOES_24K.json` + curva diária de `research/fase24/comparacao_24j/COMPARACAO_24J.json`. São registros de **execução simulada** (replay determinístico com candles reais): não existe extrato de exchange; "confirmar" significa recalcular a partir dos registros-fonte (`fc_auditoria_429.py`, `auditoria_429.json`).

| Verificação | Resultado |
|---|---|
| Soma das 429 operações | bruto −135,577; taxas 405,289; slippage 202,645; líquido −743,509 (registrados: −135,58; 405,29; 202,64; −743,51): **confere** (identidade bruto − taxas − slippage = −743,51) |
| Recomputo por operação (quantidade × preços de referência, taxa 0,10%, slippage 0,05%) | resíduo máximo < 0,002 US$ em bruto, taxas, slippage e líquido, nas 429 |
| Duplicidade de custos / entradas duplicadas / sobreposição no mesmo ativo | 0 / 0 / 0 |
| Spread ou slippage contado duas vezes | **não encontrado**: o bruto é a preço de referência; o slippage entra uma vez por lado; o líquido recalculado por preços executados coincide. O simulador não tem spread separado (está nos 5 bps) |
| Parciais | não há (1 entrada, 1 saída por operação; 429 compras = 429 vendas) |
| Posições abertas no fim | 0 (todas têm saída) |
| Caixa/patrimônio | curva diária = capital + líquido realizado em **387/387** dias sem posição aberta (divergência máx. US$ 0,0007); final 9.256,49 |
| Aportes vs resultado operacional | sem aportes no registro; contas reais/testnet do usuário: **NÃO VERIFICADO** (não há exportação local) |
| MTM | queda máxima recalculada da curva −7,986% (declarada −7,99%); drawdown intradiário **NÃO VERIFICADO** |
| Preço de referência de entrada | igual ao fechamento da vela horária anterior em 427/427 conferidas localmente; 2 entradas sem candle local (12–15/12) **NÃO VERIFICADO** |

## 1. Quanto realmente perdemos?
**Em dinheiro real: US$ 0 (não houve operação real).** Na simulação das 429 operações (01/03/2025 a 15/12/2026): **−US$ 743,51** (−7,44% de US$ 10.000; patrimônio final 9.256,49), confirmado nos registros. O patrimônio não recuperou o pico até o fim (drawdown máx. −7,99% em curva diária; Sharpe −1,65; PSR(Sharpe>0) = 0,018). Comprar-e-manter no período: BTC −47,16%, ETH −37,67%; caixa 0%.

## 2. Por quê?
Identidade exata e aditiva: **−135,58 de bruto (18,2%) − 405,29 de taxas (54,5%) − 202,64 de slippage (27,3%)**. Contribuem: (i) **frequência** (20 operações/mês; custo médio US$ 1,417 por operação = 4,5× o valor absoluto do bruto médio de −US$ 0,316; custo de ida e volta 0,30% do nocional contra bruto de −0,067%); (ii) **saída por TREND** (349 operações: bruto −482,27, líquido −975,76); stops (46: −820,33) quase se pagam com alvos (34: +1.052,59); (iii) instabilidade: 2 de 8 trimestres positivos. Dimensionamento (≈ 4,7% do patrimônio) escala o prejuízo em dólares, não o cria. Exposição: 41,8% das horas com alguma posição, ≈ 3% do patrimônio em média; ficar fora do mercado ajudou contra comprar-e-manter, não contra o caixa. Entradas "tardias" e saídas "prematuras": **NÃO VERIFICADAS** (sem contrafactual). Regime lateral foi o único com líquido positivo (+41,76; pós-hoc).

## 3. Quanto foi custo de execução?
**US$ 607,93 (81,8% da perda)**: taxas 405,29 (verificada: 0,10%/lado VIP 0) + slippage 202,64 (**premissa do simulador**, 5 bps/lado; o medido no livro público foi ≤ 1,2 bps até US$ 50 mil, dia calmo, 40 min). Sensibilidade (cenário OTIMISTA: o medido é menor que a premissa de 5 bps, logo reduz o custo): com slippage de 1 bp/lado o líquido seria ≈ −581,39 e com 1,2 bps/lado ≈ −589,50; isolados, não aditivos com outros contrafactuais.

## 4. Existe vantagem antes dos custos?
**Não demonstrada.** Bruto por operação: média −US$ 0,316, IC95% bootstrap [−1,45; +0,85], P(média > 0) ≈ 0,30: indistinguível de zero (ponto central negativo: **sim, perderia dinheiro com custo zero**, −US$ 135,58, mas sem significância). No diário lento (LF1–3, 2019–2026, em amostra) há retorno bruto grande e, contra um benchmark causal de mesma exposição, IC acima de zero (`CONTROLADORIA_BENCHMARK.md`), mas: exploratório, janela única, DSR < 0,95 (0,73 a 0,87 com N=145). **Isso é indício para pré-registro, não vantagem.**

## 5. Qual agente acrescenta valor?
**Nenhum demonstrado.** Nas 429 operações a contribuição individual é **NÃO CALCULÁVEL** (24 agentes e o núcleo de 6 módulos decidiram igual em 31.440 ciclos; IA desligada). Na ablação histórica do conselho diário (sinais reais, exploratório, Holm = 1,0 em todas): LEVELS +4,9 pp, VISION +4,0 pp, EINSTEIN +0,2 pp (sinal ligeiramente positivo, sem significância).

## 6. Qual componente destrói valor?
Associações (não causalidade): a **lógica de saída/entrada do TREND** (349 saídas, líquido −975,76; na ablação, TREND −39,7 pp e NEURAL −31,4 pp, VOLUME −11,6 pp, em grande parte por **giro** e custo: +113, +71 e +35 operações) e a **frequência** em si. O slippage simulado superestima o custo real, mas o bruto negativo não depende dele.

## 7. Qual o custo mínimo sustentável?
Fixo (R$ 5,50/US$, **NÃO VERIFICADO**): **R$ 108,99/mês** só VPS (comprovado, modo regras); R$ 120,54 com IA medida (≈ US$ 2,1); R$ 136,49 com IA no teto US$ 5. Os R$ 136,75 de documentos anteriores incluem um domínio Hostinger que `fase-24m/CUSTOS.md` mostra **não servir a produção**. Não verificados: domínio .com.br, Lovable, impostos/IOF, preço da VPS após 14/01/2027. Execução: 0,10%/lado + slippage. **Custo de execução máximo suportável: NÃO DEMONSTRADO** (o bruto é negativo no ponto central, −135,58, mas o IC95% por operação [−1,45; +0,85] contém zero; a razão bruto/custo ≈ −0,223 é apenas uma estimativa pontual, não uma conclusão; estresse: 0× −135,58; 0,5× −439,54; 1× −743,51; 1,5× −1.047,48; 2× −1.351,44; 3× −1.959,38). Piso de retorno **bruto** mensal para empatar (VPS + IA medida, slippage medido máx. 1,2 bps = OTIMISTA frente aos 5 bps do simulador, giro do sistema original; `economia_fundador.json`):

| Capital (R$) | 500 | 1k | 2,5k | 5k | 10k | 25k | 50k | 100k |
|---|---|---|---|---|---|---|---|---|
| Sobrevivência (meses só da VPS, sem negociar) | 4,6 | 9,2 | 22,9 | 45,9 | 91,8 | 229 | 459 | 918 |
| Piso bruto mensal (%) cenário B | 24,3 | 12,3 | 5,0 | 2,6 | 1,4 | 0,69 | 0,45 | 0,33 |
| Piso incremental se a VPS já existe (%) | 2,5 | 1,4 | 0,67 | 0,44 | 0,33 | 0,26 | 0,23 | 0,22 |

Classificação: VPS = **compartilhado** (hospeda a plataforma toda); IA = exclusivo da decisão (benefício NÃO DEMONSTRADO); dados = R$ 0 (públicos); avaliação 24-T = pesquisa pontual ≤ US$ 0,84; execução = variável com o giro. Com R$ 500–1.000 a posição típica (4,7%) fica abaixo de US$ 10 (pode violar o mínimo de ordem da exchange: valor NÃO VERIFICADO). Retorno futuro **não projetado**; o retorno líquido mensal observado do sistema original foi −0,35%.

## 8. Qual estratégia merece avaliação futura?
Nenhuma está aprovada (0 de 7). O sistema original (TREND horário) **não merece** nova avaliação sem mudança estrutural (bruto ≈ 0, custo 4,5× o bruto). Merecem avaliação **prospectiva em sombra, sem dinheiro**: H-LF1/H-LF3 (parâmetros congelados) como referências lentas, **contra o benchmark causal C** pré-registrado antes dos dados, e H-LF2 apenas como controle de risco. Exige autorização do fundador e novo pré-registro (o congelado não foi tocado).

## 9. O que segue inconclusivo?
Se LF1/LF3 superam uma alternativa causal fora da amostra (poder: ≈ 10,5 anos para Sharpe 1,0); slippage em estresse e latência sinal→execução; execução intrabarra de stops/alvos; contribuição real de cada agente e valor da IA; PBO real (família de 4 de ~145); candles de 12–15/12 e drawdown intradiário; custos fora do modelo (domínio .com.br, Lovable, impostos, câmbio, mínimo de ordem).

## 10. Qual decisão o fundador deveria tomar agora?
(Decisão de engenharia/risco operacional, não recomendação de investimento.) **Não colocar capital real** enquanto não houver vantagem demonstrada: o resultado esperado de operar hoje é pagar custos (R$ 109–136/mês fixos + execução) sobre um bruto ≈ 0. Decidir antes de 14/01/2027 se a VPS é mantida **como custo de pesquisa/sombra** (R$ 109/mês independe do capital); manter a IA em modo regras ou teto baixo (sem benefício demonstrado); autorizar (ou não) o pré-registro de uma sombra prospectiva de LF1/LF2/LF3 com benchmark causal (custo zero); desligar renovações que não servem ao Palácio (já listadas em `fase-24m/CUSTOS.md`).

## Não verificado (resumo)
Extrato real de exchange (não existe); intradiário; slippage em estresse; custos fora do modelo e câmbio; mínimo de ordem; candles 12–15/12; PBO real; valor da IA; causalidade de qualquer componente; aprovação de qualquer estratégia.

## Divergências encontradas entre módulos (ver inventário, D1–D11)
Sharpe/profit factor/DSR com casos de borda inconsistentes (0.0, None, inf); drawdown em 6 implementações sem duração/recuperação; três definições de "bruto"; B&H equivalente retrospectivo (D6); custo fixo R$ 136,75 vs 108,99+IA (D7). Os módulos antigos **não foram alterados**; o motor novo (`fc_metricas.py`) devolve NÃO CALCULÁVEL padronizado.
