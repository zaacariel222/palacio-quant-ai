# Controladoria — inventário de métricas financeiras

> Gerado por `research/homologacao/controladoria/fc_inventario.py` (resolve arquivo e linha por busca; falha se algo sumiu). Leitura de código: nada foi recalculado nem alterado nos módulos existentes.

## Matriz

| Métrica | Arquivo:linha | Fórmula | Dados | Caso de borda (comportamento atual) | Testes (menciona a métrica?) | Limitações |
|---|---|---|---|---|---|---|
| Sharpe anualizado | `research/homologacao/baixa_frequencia/bf_estatistica.py:28` | mean/std(ddof=1)·√365 sobre retornos diários | retornos diários | variância zero → 0.0 (mascara 'indefinido') | tests/test_baixa_frequencia.py (sim) | sem rf; 365 fixo; sem amostra mínima |
| Sharpe anualizado | `research/fase06/validate.py:68` | idem, mas devolve None | retornos diários | variância zero → None; n≤1 → None | research/fase06 (testes da fase 06) (n/a) | None sem motivo; sem amostra mínima |
| Sharpe anualizado | `research/fase061/arena.py:20` | idem | retornos diários | variância zero → None | research/fase061 (n/a) | cópia de fase06/validate |
| Sharpe anualizado | `research/fase11/estatistica.py:21` | idem | retornos diários | variância zero → 0.0 | tests/test_fase11_laboratorio.py (sim) | cópia local |
| Sharpe anualizado | `research/fase22/avaliacao.py:42` | idem | retornos diários | variância zero → 0.0; n≤1 → 0.0 | research/fase22/test_fase22.py (sim) | cópia local |
| Sharpe anualizado | `research/fase24/lab_v2/lab_v2.py:45` | idem | retornos diários | variância zero → 0.0 | — (n/a) | cópia local |
| Sharpe anualizado | `research/fase24/lab_v3/motor_v3.py:246` | idem | retornos diários | variância zero → 0.0 | — (n/a) | cópia local |
| Sharpe anualizado | `research/fase24/lab_v4/validar_v4.py:44` | idem | retornos diários | variância zero → 0.0 | — (n/a) | cópia local |
| Sortino | `research/homologacao/baixa_frequencia/bf_estatistica.py:34` | mean/√(mean(min(r,0)²))·√365 | retornos diários | sem retornos negativos → 0.0 (deveria ser indefinido) | tests/test_baixa_frequencia.py (NÃO) | única implementação; alvo 0 |
| Drawdown máximo | `research/homologacao/baixa_frequencia/bf_estatistica.py:40` | min(eq/pico−1) sobre equity | série de equity | equity ≤ 0 não tratada | tests/test_baixa_frequencia.py (sim) | só o máximo; sem duração/recuperação |
| Drawdown máximo | `research/fase24/lab_v3/motor_v3.py:251` | idem com filtro isfinite | patrimônio com NaN | — | — (n/a) | outra cópia |
| Drawdown máximo | `research/fase24/lab_v4/validar_v4.py:49` | cumprod(1+r) → eq/pico−1 | retornos | vazio → 0.0 | — (n/a) | devolve 0.0 para série vazia |
| Drawdown máximo | `src/palacio/prospectivo.py:28` | pico acumulado sobre lista | curva (lista) | curva[0] como pico inicial | tests/test_prospectivo.py (NÃO) | privada; no src (produção do protocolo prospectivo) |
| Drawdown máximo | `src/palacio/universidade/laboratorio.py:16` | idem | curva | — | tests/test_universidade.py (sim) | outra cópia no src |
| Drawdown máximo (curva diária 01:00 UTC) | `research/fase24/comparacao_24j/comparar.py:174` | −7,99% sobre fechamento diário | curva MTM diária | — | tests/test_fase24j_validacao.py (sim) | intradiário NÃO medido |
| Calmar | `research/fase062/ranking.py:21` | CAGR/|dd| (CAGR=(1+net)^(365/dias)−1) | retorno líquido %, dias, dd % | dd falso ou net ≤ −100 → None | research/fase062 (n/a) | None sem motivo |
| CAGR / retorno anualizado | `research/homologacao/baixa_frequencia/bf_analise.py:54` | (eq_fim/cap)^(365/(n−1))−1 | equity diária | eq_fim ≤ 0 → erro numérico | tests/test_baixa_frequencia.py (NÃO) | anualiza qualquer janela (sem mínimo) |
| Profit factor | `research/homologacao/baixa_frequencia/bf_estatistica.py:45` | Σganhos/Σperdas | P&L por operação | sem perdas → inf (convertido para None no relatório); sem operações → 0.0 | tests/test_baixa_frequencia.py (sim) | inf em módulo, None em outro |
| Profit factor / expectativa / acerto | `research/fase24/lab_v4/validar_v4.py:70` | PF; expectativa % do capital inicial (Emenda 2); acerto | P&L e custos por operação | sem perdas → None; sem ops → None | — (n/a) | expectativa em % do capital, não do nocional nem US$ |
| Fator de lucro líquido (429 operações) | `research/fase24/auditoria_24k/auditar_operacoes.py:130` | 0,687 | operações | — | tests/test_fase24j_validacao.py (NÃO) | concorda com fc_metricas.profit_factor (0,6867) |
| Sharpe deflacionado (DSR) | `research/homologacao/baixa_frequencia/bf_estatistica.py:97` | Φ((SR−SR0)√(T−1)/√(1−g3·SR+(g4−1)/4·SR²)); V=1/(T−1) | retornos diários, N testes | sd=0 → 0.0 | tests/test_baixa_frequencia.py (sim) | V do Sharpe entre tentativas ASSUMIDA 1/(T−1) |
| Sharpe deflacionado (DSR) | `research/fase22/avaliacao.py:48` | Φ((SR−SR0)/√v), v=Mertens/(T−1) | retornos diários, N=500 | sd=0 ou T<3 → 0.0 | research/fase22/test_fase22.py (sim) | SR0 escala com √v (outra definição de V) |
| Sharpe deflacionado (DSR) | `research/fase24/lab_v4/validar_v4.py:89` | idem com var_sr informada | retornos, var_sr, N | sd=0 ou T<30 → 0.0 | — (n/a) | mínimo 30 só aqui; devolve 0.0, não indefinido |
| Sharpe deflacionado (anual) | `research/homologacao/amostra_minima.py:35` | DSR em base diária a partir de SR anual e anos | SR anual, anos, N | — | tests/test_amostra_minima.py (sim) | assimetria/curtose por padrão 0/3 (normal) |
| Sharpe máximo esperado (SR0) | `research/homologacao/amostra_minima.py:27` | √V·((1−γ)Φ⁻¹(1−1/N)+γΦ⁻¹(1−1/(Ne))) | N, anos | N<2 → 0.0 | tests/test_amostra_minima.py (sim) | V=1/T |
| Sharpe mínimo detectável / poder | `research/homologacao/prospectivo/pr_avaliador.py:41` | (z_α+z_poder)/√T | dias, α, poder | — | tests/test_prospectivo.py (sim) | iid |
| PSR | — | NÃO EXISTE no repositório antes da Controladoria | — | — | — (n/a) | criado em fc_metricas.py |
| PBO (CSCV) | — | NÃO EXISTE no repositório antes da Controladoria (só citado em DIAGNOSTICO_RENTABILIDADE.md §5) | — | — | — (n/a) | criado em fc_metricas.py |
| Ulcer index | — | NÃO EXISTE antes da Controladoria | — | — | — (n/a) | criado em fc_metricas.py |
| Tempo de recuperação / duração do drawdown | — | NÃO EXISTE antes (só 'duracao' de operações) | — | — | — (n/a) | criado em fc_metricas.py |
| Turnover | `research/homologacao/baixa_frequencia/bf_analise.py:74` | Σ nocional (compras+vendas) por cenário | trades do motor | — | tests/test_baixa_frequencia.py (NÃO) | valor absoluto; não normalizado por capital |
| Exposição média | `research/homologacao/baixa_frequencia/bf_analise.py:45` | mean(exposicao_dia[1:]) | equity e posição diária | — | tests/test_baixa_frequencia.py (sim) | diária no fechamento (deriva com preço) |
| Bootstrap estacionário / IC / p | `research/homologacao/baixa_frequencia/bf_estatistica.py:16` | Politis-Romano, bloco 20, 5.000, semente 20261221 | séries diárias | — | tests/test_baixa_frequencia.py (sim) | pré-registrado; reutilizado em fc_benchmark |
| Holm | `research/homologacao/baixa_frequencia/bf_estatistica.py:59` | ajuste step-down | p-valores | — | tests/test_baixa_frequencia.py (sim) | 4 cópias (bf, fase06, fase11, v4) |
| B&H de exposição equivalente | `research/homologacao/baixa_frequencia/bf_analise.py:153` | E.bh(..., pesos=(exposição média do PERÍODO TODO/2,)*2), sem rebalancear | equity da estratégia | exposição só conhecida ao final | tests/test_baixa_frequencia.py (sim) | RETROSPECTIVO; exposição realizada deriva a ~90% (ver CONTROLADORIA_BENCHMARK) |
| Custos de execução (taxa + slippage por lado) | `research/homologacao/baixa_frequencia/bf_motor.py:8` | oficial 0,10%+0,05%; baixo 0,075%+0,02%; elevado 0,10%+0,10%; estresse 0,15%+0,20% | — | — | tests/test_baixa_frequencia.py (sim) | premissas; slippage real medido ≤ 1,2 bps |
| Custos de execução (por operação, 429) | `research/fase24/auditoria_24k/auditar_operacoes.py:63` | 0,10% sobre preço com slippage; slippage 0,05% sobre preço de referência | operações | — | tests/test_fase24j_validacao.py (NÃO) | bruto a preço de REFERÊNCIA |
| Slippage/spread medido | `research/homologacao/custos/analisar_custos.py:1` | varredura do livro público (bps vs meio) | livro L2 público | — | tests/test_custos_execucao.py (sim) | 40 min, dia calmo |
| Custo de IA por decisão | `research/homologacao/economia/ec_livro.py:1` | US$ por chamada/resposta válida/hora-reunião | livro ai_calls local | — | tests/test_economia.py (sim) | livro de 3 dias |
| Custo mínimo mensal | `research/homologacao/economia/ec_custos.py:111` | VPS + domínio + IA | docs de custos | — | tests/test_economia.py (sim) | inclui domínio Hostinger que CUSTOS.md diz NÃO servir a produção |
| Retorno de referência (comprar e manter) | `research/fase24/comparacao_24j/comparar.py:183` | BTC −47,16%, ETH −37,67% (03/2025–12/2026) | preços | — | tests/test_fase24j_validacao.py (n/a) | janela diferente de referencias.py (BTC −44,3%: sem 12–15/12) |

## Divergências e duplicações

| # | Tema | Detalhe | Efeito | Tratamento na Controladoria |
|---|---|---|---|---|
| D1 | Sharpe com variância zero | 0.0 em bf_estatistica, fase11, fase22, lab_v2/v3/v4; None em fase06/validate e fase061/arena. Um 0.0 parece 'sem vantagem' quando na verdade é INDEFINIDO. | ranking pode tratar série constante (ex.: caixa) como Sharpe 0 em vez de excluir | fc_metricas.sharpe devolve NÃO CALCULÁVEL com motivo |
| D2 | Profit factor sem perdas | math.inf em bf_estatistica (convertido a None em metricas) e None em validar_v4; 0.0 em lista vazia. | infinito pode entrar em médias/ordenações | NÃO CALCULÁVEL |
| D3 | DSR: quatro definições de variância do Sharpe | bf (1/(T−1)); fase22 (Mertens/(T−1), SR0 escala com esse v); v4 (var_sr informada, T<30 → 0.0); amostra_minima (anual→diário, normal). Valores de 'DSR' não são comparáveis entre fases. | mesma estratégia, DSR diferente conforme o módulo | fc_metricas.dsr marca a premissa de variância no resultado; N<2 e T curto → NC |
| D4 | Drawdown em 6 implementações | bf, motor_v3, validar_v4 (de retornos), prospectivo._drawdown, universidade.laboratorio, 24-J (fechamento diário), e nenhum devolve duração/recuperação. | 'queda máxima' de curva diária (−7,99%) ≠ intradiária (NÃO medida) | fc_metricas.drawdown (máx, duração, recuperação) com rótulo da frequência |
| D5 | Três definições de 'bruto' | (a) 429 ops: Σ qtd×(ref_saída−ref_entrada), mesmas quantidades; (b) bf agentes: re-simulação a custo zero (composta, tamanhos mudam); (c) ECONOMIA §3.7: 'líquido + custos' (aditivo, ignora composto). | 'bruto' de sistemas diferentes não são comparáveis nem somáveis | rotulado em cada tabela da Controladoria; só (a) é usado para as 429 |
| D6 | Benchmark 'B&H equivalente' retrospectivo | usa a exposição média do período inteiro (conhecida só ao final), sem rebalancear: a exposição realizada do B&H deriva para ~90% enquanto a da estratégia é 39–64%. | o benchmark NÃO tem exposição equivalente e NÃO é executável causalmente; o critério 2 do pré-registro compara contra um alvo mais exposto | fc_benchmark.py (A original, B rebalanceado, C causal) — ver CONTROLADORIA_BENCHMARK; protocolo congelado NÃO alterado |
| D7 | Custo fixo mensal | ECONOMIA_E_EFICIENCIA/DIAGNOSTICO_FINAL: R$ 136,75 (VPS + domínio Hostinger R$ 27,76); fase-24m/CUSTOS.md: o domínio Hostinger NÃO serve a produção; comprovado R$ 108,99 + IA. | piso de equilíbrio superestimado em ~25% (sem IA) | fc_economia mostra os 4 cenários separados |
| D8 | Buy-and-hold de referência por janela | 24-J: BTC −47,16%/ETH −37,67% até 15/12; referencias.py: −44,3%/−34,87% (candles locais até 11/12). | mesma pergunta, números diferentes por janela | declarar a janela; 12–15/12 NÃO VERIFICADO localmente |
| D9 | Expectativa por operação em três unidades | US$ por operação (diagnóstico), % do nocional (diagnóstico), % do capital inicial (validar_v4, Emenda 2). | não comparável sem converter | fc_metricas.expectativa em unidade da série de entrada; relatório informa a unidade |
| D10 | Anualização | 365 em todos os módulos diários (correto para cripto 24/7); bf.metricas anualiza qualquer janela; fase062.calmar também. Nenhum exige janela mínima. | CAGR de janelas curtas é extrapolação | fc_metricas.cagr exige ≥ 30 dias, periodos_ano explícito |
| D11 | Cálculos duplicados | sharpe: 8 cópias; holm: 4; drawdown: 6; DSR: 4. Só M5 reutiliza (importa) bf_*. | correção em um não propaga | motor unificado novo; módulos antigos mantidos (resultados históricos e protocolos congelados dependem deles); migração incremental recomendada |

## Leitura

* A quase totalidade das métricas existe e é usada de forma consistente nos números principais (Sharpe/ddof=1/√365; custos 0,10%+0,05%). As divergências relevantes estão nos **casos de borda** (D1–D3), na definição de **bruto** (D5), no **benchmark retrospectivo** (D6) e no **custo fixo** (D7).
* Não existiam: PSR, PBO/CSCV, Ulcer, duração e tempo de recuperação de drawdown. Foram criados no motor unificado (`fc_metricas.py`, testes em `tests/test_fc_metricas.py`).
* Os módulos antigos **não foram alterados**: resultados e protocolos congelados (pré-registros, `research/homologacao/prospectivo/*`) dependem deles. Recomendação: migrar para `fc_metricas` apenas em código novo.
