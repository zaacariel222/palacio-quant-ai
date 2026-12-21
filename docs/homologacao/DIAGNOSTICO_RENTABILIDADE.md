# Diagnóstico de rentabilidade (somente simulação)

> Resultado negativo registrado integralmente. Nada aqui prova rentabilidade nem sugere estratégia vencedora. Todos os dados abaixo já foram examinados em fases anteriores: esta é leitura e aritmética, **não** teste inédito.
> Reprodução: `research/fase24/diagnostico_rentabilidade/` (`decomposicao.py`, `referencias.py`, JSON de saída ao lado). Sem rede, sem IA, sem dinheiro real.

## 1. Evidência prévia: o que está documentado e onde
| Afirmação | Situação | Onde |
|---|---|---|
| 429 operações históricas (2025-03 a 2026-12) | **Documentada** | `docs/fase-24/CONCLUSAO_24J.md` §4; `research/fase24/auditoria_24k/OPERACOES_24K.json` |
| Prejuízo líquido US$ 743,51 (−7,44% sobre US$ 10.000) | **Documentada** | `CONCLUSAO_24J.md` §4; `docs/fase-24l/RELATORIO_24L.md` §10 |
| 349 saídas ligadas ao TREND (líquido −US$ 975,76) | **Documentada** | `OPERACOES_24K.json` (`por_motivo_saida`); `RELATORIO_24L.md` §10 |
| V2 reprovado | **Documentada** ("nenhuma das 7 famílias aprovada") | `research/fase24/lab_v2/RESULTADO.md` |
| V4 reprovado | **Documentada** (719 pares, nenhuma hipótese aprovada) | `research/fase24/lab_v4/RESULTADO_V4.md`; `RELATORIO_24L.md` §10 |
| **V3 reprovado** | **Correção: NÃO está documentado como reprovado.** Está "em confirmação" (sombra com dados a partir de 04/01/2027, código congelado). | `RELATORIO_24L.md` §8; `docs/fase-24/PLANO_FASE_25.md` |

Conferência local (`decomposicao.py`): soma das 429 operações = bruto −135,58; taxas 405,29; deslizamento 202,64; líquido −743,51; identidade bruto − custos = −743,51 (bate com o JSON).

## 2. Decomposição do prejuízo de US$ 743,51
| Componente | Valor (US$) | % da perda líquida | Fonte / cálculo |
|---|---|---|---|
| Sinal bruto (antes de custos) | −135,58 | 18,2% | OPERACOES_24K totais |
| Taxas (entrada + saída) | −405,29 | 54,5% | idem |
| Deslizamento | −202,64 | 27,3% | idem |
| **Total** | **−743,51** | 100% | custos = 607,93 = 81,8% da perda |

Por operação: bruto −US$ 0,316 (−0,068% do nocional); custo US$ 1,417 (0,300% do nocional); líquido −0,368%. Mensal: apenas **5 de 22 meses** positivos.

## 3. Cada causa, com classificação
| Causa | Evidência (arquivo e número) | Classe |
|---|---|---|
| **Sinal bruto sem vantagem** | Expectativa bruta −US$ 0,32/op, IC95% bootstrap −1,46 a +0,85 (RELATORIO_24L §10): indistinguível de zero. Local: no controle aleatório com as durações reais das 429 operações, a fração de sorteios com bruto médio ≥ ao da produção foi 0,345 (BTC) e 0,639 (ETH) (`RESULTADO_REFERENCIAS.json`): a produção não se separa do acaso. | **Comprovada** (como "sem vantagem demonstrável"; não como "vantagem negativa") |
| **Taxas** | −405,29 (54,5% da perda); 0,10% por lado | **Comprovada** |
| **Slippage** | −202,64; premissa fixa de 0,05% por lado do simulador, **não medida em mercado real** | **Parcial** (valor simulado exato; realismo NÃO VERIFICADO) |
| **Excesso de operações** | 429 operações, ≈ 20/mês; custo 0,30% por operação contra bruto −0,068%: o custo é 4,4× o bruto médio em módulo. Operações com 48 h ou mais: 35 ops, bruto +397,75, líquido +347,22; com menos de 48 h: 394 ops, líquido −1.090,72 (`por_duracao_h`). Corte pós-hoc, descritivo. | **Parcial** (custo × frequência é aritmética comprovada; que "menos operações" dê lucro NÃO é verificado: o corte por duração foi visto depois do fato) |
| **Entradas tardias** | "Início da alta" bruto −193,48 (149 ops) e "depois do início" +57,90 (280 ops). A entrada precoce não é melhor, e não há contrafactual de latência. | **NÃO VERIFICADA** |
| **Entradas ruins (vs. acaso)** | RELATORIO_24L: entradas aleatórias com mesmo ativo e duração: −0,061% médio, contra −0,068% do TREND. Local, 500 sorteios, semente fixa: bruto médio do controle −0,090% (BTC, p5/p95 −0,31/+0,13) e −0,034% (ETH, −0,34/+0,28). | **Comprovada** (as entradas não são melhores que o acaso) |
| **Saídas prematuras** | 24 h após saída por TREND o preço subiu em 169 de 349 (48%), média +0,05% (RELATORIO_24L). Saída por TREND: bruto −482,27; stop: 46 ops, 0 ganhadoras, bruto −755,78; alvo: 34 ops, +1.102,48. | **NÃO VERIFICADA** (dados indicam cara ou coroa; não há prova de que sair mais tarde ajude) |
| **Exposição** | Local (`decomposicao.py`): em posição 35,0% do tempo (BTC) e 29,9% (ETH). A perda não vem de exposição contínua. | **Parcial** (medida; efeito causal não isolado) |
| **Capacidade de ficar fora do mercado** | Comprar e manter no mesmo período: BTC −47,16% e ETH −37,67% (COMPARACAO_24J); sistema −7,44%; caixa 0%. Ficar fora venceu comprar e manter, mas **caixa vence o sistema**. 20.526 de 31.440 decisões foram WAIT. | **Comprovada** (o sistema evitou parte da queda, mas não produz retorno positivo; "perder menos que comprar e manter" não é vantagem, como já diz a 24-J) |
| **Instabilidade** | 2 de 8 trimestres positivos (RELATORIO_24L); 5 de 22 meses (local) | **Comprovada** |

Ressalvas de viés: período inteiro já examinado; cerca de 130 configurações testadas nas fases V2/24-G/V3/V4 (RELATORIO_24L §10); viés de sobrevivência residual no universo da Fase 22.

## 4. Referências com dados locais (reprodutível)
Dados: `BTCUSDT_1h.csv` e `ETHUSDT_1h.csv` já existentes localmente (cópia em `scratchpad/audit/research/fase06/data`, fora do git; manifesto `research/fase06/data/MANIFEST.json`), última vela 2026-12-11 23:00 UTC; corte duro no código (`< 2026-12-16`). Janela de 2025-03-01 até o fim do arquivo (a 24-J vai até 15/12: sem dados locais para 12 a 15/12, **NÃO VERIFICADO** nesses 4 dias; por isso BTC −44,3% aqui e −47,16% lá). Não baixei nada. Não toquei em sombras, teste oficial nem em dados posteriores. Observação: não encontrei nos documentos uma definição explícita de "holdout"; a janela inteira é tratada como já examinada.
Regras fixas importadas de `palacio.coletivo.replay` (execução na abertura da vela seguinte), custo 0,15% por lado (0,10% taxa + 0,05% deslizamento), 4 regras, nenhuma escolhida depois. Comando: `PYTHONPATH=src python referencias.py <pasta>`; semente 20260101; 500 sorteios.

| Ativo | Regra | Retorno líquido | Queda máx. | Operações | Bruto/op | Líquido/op | Bruto composto |
|---|---|---|---|---|---|---|---|
| BTC | caixa | 0,00% | 0,00% | 0 | — | — | — |
| BTC | comprar e manter | −44,30% | −67,20% | — | — | — | — |
| BTC | sma_20_50 (1 h) | **−54,10%** | −58,71% | 176 | −0,105% | −0,405% | −22,14% |
| BTC | donchian_20_10 | **−56,88%** | −61,51% | 227 | −0,047% | −0,347% | −14,77% |
| ETH | caixa | 0,00% | 0,00% | 0 | — | — | — |
| ETH | comprar e manter | −34,87% | −74,03% | — | — | — | — |
| ETH | sma_20_50 (1 h) | **−55,22%** | −62,47% | 180 | −0,040% | −0,340% | −23,13% |
| ETH | donchian_20_10 | −19,35% | −46,97% | 212 | +0,279% | −0,021% | +52,40% |

Controle aleatório (mesmo número de operações do sma_20_50, mesma exposição total, mesmas taxas; duração única de 45 h, não as durações reais):
| Ativo | Retorno líquido do controle (média; mediana; p5 a p95) | Regra | Fração de sorteios ≥ regra | Sorteios com líquido > 0 |
|---|---|---|---|---|
| BTC | −57,32%; −59,52%; −76,11% a −31,03% | −54,10% | 0,343 | 0,0% |
| ETH | −54,25%; −57,70%; −79,51% a −15,61% | −55,22% | 0,431 | 1,8% |

Controle com número e durações exatas das 429 operações de produção: retorno composto líquido mediano −58,23% (BTC; p5/p95 −73,92/−33,61) e −57,23% (ETH; −77,81/−16,98). Nota: esses compostos são de posição integral; a produção usava ≈ 4,7% do patrimônio por operação (RELATORIO_24L, seção patrimonial), por isso não são comparáveis em dólares.

**Leitura (incluindo o negativo):**
- A tendência simples (sma_20_50) **não** se distingue de entradas aleatórias com a mesma frequência e as mesmas taxas (p unilateral 0,34 e 0,43). Ela perde para o caixa e, no BTC e ETH, perde também para comprar e manter no retorno líquido. A comparação com comprar e manter exige cautela: a regra opera a posição integral aqui.
- **Donchian no ETH** tem bruto positivo (+0,279% por operação, +52,4% composto bruto) mas **líquido −19,35%**: o custo consome o sinal. Isso é 1 resultado em 4 combinações regra-ativo, sem correção de múltiplos testes, em janela já examinada. **Não é achado**; é, no máximo, motivo para uma hipótese futura, que **ainda não está pré-registrada** (as hipóteses H-A, H-B e H-C não incluem Donchian).
- Nenhuma referência tem retorno líquido positivo. A única que não perde é o caixa.
- O controle aleatório perde ≈ 55–60% porque 0,30% por ida e volta × ≈ 180 operações compõe para cerca de −42%, mais a queda do mercado; custo é a principal força, como na decomposição.

## 5. Literatura (WebSearch disponível; só o que foi de fato encontrado)
- Bailey, D. H. e López de Prado, M. (2014). "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality". *Journal of Portfolio Management* (DOI 10.3905/jpm.2014.40.5.094; SSRN 2460551). Resumo achado: sem controlar o número de tentativas, o desempenho esperado é inflado; o máximo de vários Sharpe é maior que o de uma tentativa aleatória.
- Bailey, Borwein, López de Prado e Zhu. "The Probability of Backtest Overfitting". *Journal of Computational Finance* (DOI 10.21314/JCF.2016.322; SSRN 2326253). Propõe PBO e validação cruzada simetricamente combinatória; argumenta que hold-out simples é pouco confiável.
- Moskowitz, T., Ooi, Y. H. e Pedersen, L. H. (2012). "Time Series Momentum". *Journal of Financial Economics* 104(2), 228–250. Persistência de 1 a 12 meses em 58 futuros líquidos; **não é cripto, nem horizonte de 1 h**; não sustenta a regra horária usada aqui.
- Liu, Y. e Tsyvinski, A. (2021). "Risks and Returns of Cryptocurrency". *Review of Financial Studies* 34(6), 2689–2727. Reporta forte momentum de séries temporais em cripto (resumo; texto completo atrás de acesso restrito, não lido; horizontes semanais, não horários).
- **Custos de transação em cripto: NÃO VERIFICADO** (busca não retornou fonte primária lida). Para esse tema vale apenas a premissa interna de 0,10% + 0,05%.
Ignorados: prints, promessas de retorno, material comercial.

## 6. Conclusão e o que fica NÃO VERIFICADO
- Não existe rentabilidade líquida comprovada. 82% da perda vem dos custos; os 18% restantes são sinal bruto estatisticamente indistinguível de zero.
- NÃO VERIFICADO: realismo do deslizamento; entradas tardias; saídas prematuras; efeito de reduzir a frequência (só visto pós-hoc); dados de 12 a 15/12/2026 para as referências; custos reais de corretora.
- Próximo passo honesto: só hipóteses pré-registradas e dados prospectivos (ver `HIPOTESES_PRE_REGISTRADAS.md`).
