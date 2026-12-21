# Biblioteca de conhecimento financeiro (laboratório; somente simulação)

> Nada aqui comprova rentabilidade. Fontes públicas e gratuitas abertas em 21/12/2026; **só consta como verificado o que foi de fato aberto** (campo *Leitura*). O que não foi aberto está **NÃO VERIFICADO**. Achados parafraseados. Popularidade e resultados divulgados por traders **não contam como prova**. Resultados de ações são tratados como *hipótese* para cripto, nunca como prova.
> Gerado por `research/homologacao/gerar_biblioteca.py`; dados em `dados/biblioteca_conhecimento.json`. Pesquisa = 21/12/2026; dados financeiros ≥ 2026-12-16 não foram lidos.

## 1. Conclusão em poucas linhas

* A evidência acadêmica **a favor de seguir tendência** vem de futuros diversificados em horizontes de meses [S01, S04] e de momentum em cripto em horizontes de semanas [S02]; **nenhuma fonte lida sustenta regra de 1 h em BTC/ETH líquida de 0,30% de custo**.
* A evidência **sobre o rigor estatístico** é a mais sólida e a mais útil agora: tentativas múltiplas inflam resultados [S15, S16, S18, S19]; é preciso deflacionar e declarar N.
* **Custos** são o fator dominante no diagnóstico do projeto; a taxa-base de 0,10% por lado confere com a tabela pública da Binance [S25]; o deslizamento não consta em fonte alguma lida.
* **Lacunas:** on-chain (LEVIATHAN), macro (MACRO), notícias (ORACLE) e dados de qualidade (ATLAS) ficaram sem fonte verificada.

## 2. Fontes

| Id | Título e autores (ano) | Veículo e link | Leitura (o que foi aberto) | Achado (parafraseado) | Limitações |
|---|---|---|---|---|---|
| S01 | **Time series momentum**; Moskowitz, T. J.; Ooi, Y. H.; Pedersen, L. H. (2012) | Journal of Financial Economics 104(2), 228-250; <https://doi.org/10.1016/j.jfineco.2011.11.003> | registro OpenAlex (metadados e resumo) e registro Crossref (volume e páginas); texto integral NÃO lido | Em 58 futuros líquidos (índices, moedas, commodities, títulos), o retorno passado de 1 a 12 meses prevê o retorno seguinte, com reversão parcial em horizontes mais longos; uma carteira diversificada dessas regras rende bem em mercados extremos. | Futuros diversificados, horizonte de meses; não é cripto nem horizonte horário; custos de negociação não são o foco do resumo lido. |
| S02 | **Risks and Returns of Cryptocurrency**; Liu, Y.; Tsyvinski, A. (2020 (online; Review of Financial Studies, volume 34 em 2021 segundo o diagnóstico anterior, NÃO VERIFICADO aqui)) | Review of Financial Studies; <https://doi.org/10.1093/rfs/hhaa113> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Os retornos de cripto são explicados por fatores próprios do mercado cripto (e não pelos de ações); há forte momentum de série temporal e proxies de atenção do investidor preveem retornos futuros. | Horizontes semanais; amostra e custos de execução não conferidos por mim; o resumo não informa tratamento de custo. |
| S03 | **Common Risk Factors in Cryptocurrency**; Liu, Y.; Tsyvinski, A.; Wu, X. (2022) | The Journal of Finance; <https://doi.org/10.1111/jofi.13119> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Três fatores (mercado, tamanho e momentum) bastam para explicar retornos esperados no corte transversal de cripto; dez características formam carteiras comprada-vendida com excessos significativos. | Carteiras comprada-vendida em universo amplo; investibilidade e custos não verificados aqui; não se aplica a long-only BTC/ETH. |
| S04 | **A Century of Evidence on Trend-Following Investing**; Hurst, B.; Ooi, Y. H.; Pedersen, L. H. (2017) | The Journal of Portfolio Management; <https://doi.org/10.3905/jpm.2017.44.1.015> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Seguidores de tendência diversificados entre mercados globais tiveram retorno médio positivo em cada década desde 1880 e bom desempenho em 8 de 10 grandes crises. | Mercados globais tradicionais e dados reconstruídos; nada sobre cripto ou BTC/ETH; resultado de carteira diversificada, não de um ativo. |
| S05 | **Up or down? Short-term reversal, momentum, and liquidity effects in cryptocurrency markets**; Zaremba, A.; Bilgin, M. H.; Long, H.; Mercik, A. R.; Szczygielski, J. J. (2021) | International Review of Financial Analysis; <https://doi.org/10.1016/j.irfa.2021.101908> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Com mais de 3.600 moedas, o retorno do último dia prevê reversão (baixos retornos superam altos), atribuída à iliquidez da maioria das moedas; as maiores e mais negociadas exibem momentum diário em vez de reversão. | Corte transversal com muitas moedas ilíquidas; custos de negociação das caudas ilíquidas não permitem extrapolar para BTC/ETH. |
| S06 | **Technical trading and cryptocurrencies**; Hudson, R. S.; Urquhart, A. (2019) | Annals of Operations Research; <https://doi.org/10.1007/s10479-019-03357-1> | registro OpenAlex (metadados e resumo) (resumo completo lido); texto integral NÃO lido | Com cerca de 15.000 regras técnicas em 5 classes aplicadas a dois mercados de Bitcoin e três moedas, os autores relatam previsibilidade e lucro por classe, com custos de equilíbrio acima dos típicos, e proteção contra quedas; porém dizem que não há previsibilidade para o Bitcoin na amostra fora do período de ajuste. | Resultado contradiz o diagnóstico local, o que NÃO é evidência a favor dele; muitas regras e busca em grade; período exato e tratamento de custos NÃO VERIFICADOS (só o resumo). |
| S07 | **Data-Snooping, Technical Trading Rule Performance, and the Bootstrap**; Sullivan, R.; Timmermann, A.; White, H. (1999) | The Journal of Finance; <https://doi.org/10.1111/0022-1082.00163> | registro OpenAlex (metadados e resumo); o resumo descreve o método (Reality Check de White aplicado a um universo de regras técnicas em 100 anos de dados do Dow Jones) e NÃO o resultado; resultado NÃO VERIFICADO | Propõe avaliar regras técnicas contra o universo inteiro de onde saíram (teste Reality Check), corrigindo o viés de seleção, em vez de reportar só a melhor. | Resultado empírico do estudo não lido; ações americanas, não cripto. |
| S08 | **Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation**; Lo, A. W.; Mamaysky, H.; Wang, J. (2000) | The Journal of Finance; <https://doi.org/10.1111/0022-1082.00265> | registro OpenAlex (metadados e resumo) (resumo completo lido); texto integral NÃO lido | Propõe reconhecer padrões gráficos de forma sistemática com regressão por kernel e comparar a distribuição condicional dos retornos com a incondicional; em ações americanas (1962-1996), alguns indicadores trazem informação incremental, com valor prático possível. | Ações americanas diárias, não cripto; 'informação incremental' não é lucro líquido de custos; não testa custos. |
| S09 | **Stock Market Prices Do Not Follow Random Walks: Evidence from a Simple Specification Test**; Lo, A. W.; MacKinlay, A. C. (1988) | Review of Financial Studies 1(1), 41-66; <https://doi.org/10.1093/rfs/1.1.41> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Compara variâncias estimadas em frequências diferentes (razão de variância) e rejeita o passeio aleatório para retornos semanais de ações, sem que isso implique reversão à média estacionária. | Ações, 1962-1985; é teste de forma, não regra operável; rejeição pode refletir iliquidez e heterocedasticidade. |
| S10 | **The Price Impact of Order Book Events**; Cont, R.; Kukanov, A.; Stoikov, S. (2010 (arXiv); Journal of Financial Econometrics 2014 (segundo a página)) | arXiv 1011.6402; <https://arxiv.org/abs/1011.6402> | página arXiv aberta (resumo) | Em intervalos curtos, a variação de preço está ligada ao desequilíbrio do fluxo de ordens nos melhores preços, com relação aproximadamente linear cuja inclinação diminui com a profundidade. | 50 ações americanas (NYSE TAQ); horizonte muito curto; sem custos; não validado em cripto. |
| S11 | **Flow Toxicity and Liquidity in a High-frequency World**; Easley, D.; López de Prado, M. M.; O'Hara, M. (2012) | Review of Financial Studies; <https://doi.org/10.1093/rfs/hhs053> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Define VPIN, medida de toxicidade do fluxo baseada em desequilíbrio de volume em tempo de volume, e a apresenta como indicador útil de volatilidade de curto prazo induzida por seleção adversa. | Exige classificação de negócios em compras e vendas; o resumo não informa uso em direção de preço; não validado em cripto. |
| S12 | **Illiquidity and stock returns: cross-section and time-series effects**; Amihud, Y. (2002) | Journal of Financial Markets; <https://doi.org/10.1016/s1386-4181(01)00024-6> | registro OpenAlex da mesma obra em versão de capítulo de livro (doi 10.1017/cbo9780511844393.010), cujo resumo foi lido; artigo original NÃO lido | Mede iliquidez pela razão diária entre retorno absoluto e volume em dinheiro (resposta de preço por dólar negociado) e propõe que o retorno esperado cresce com a iliquidez esperada. | Ações americanas; a razão é medida rudimentar de impacto; a versão lida é a do capítulo. |
| S13 | **Volatility-Managed Portfolios**; Moreira, A.; Muir, T. (2017) | The Journal of Finance; <https://doi.org/10.1111/jofi.12513> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Reduzir a exposição quando a volatilidade recente é alta eleva o Sharpe de vários fatores de ações e do carry de moedas, porque variações de volatilidade não são compensadas por mudanças proporcionais no retorno esperado. | Fatores de ações e moedas, não cripto; outros estudos questionam a robustez (ver S14). |
| S14 | **Conditional Volatility Targeting**; Bongaerts, D.; Kang, X.; van Dijk, M. (2020) | Financial Analysts Journal; <https://doi.org/10.1080/0015198x.2020.1790853> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | O dimensionamento convencional por volatilidade não melhora de forma consistente o desempenho em ações globais e pode piorar a queda máxima; sugerem ajustar a exposição só nos estados extremos de volatilidade. | Ações e fatores de momentum, não cripto; a versão condicional é proposta e avaliada pelos próprios autores. |
| S15 | **The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality**; Bailey, D. H.; López de Prado, M. (2014) | Journal of Portfolio Management (SSRN 2460551); <https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf> | PDF aberto e texto extraído (versão de 31/07/2014); apêndice do Sharpe máximo esperado conferido | Quanto mais configurações se testam, maior o Sharpe máximo esperado só por acaso; o Sharpe deflacionado desconta isso (número de tentativas, assimetria, curtose, tamanho da amostra) e dá a probabilidade de o Sharpe verdadeiro ser positivo. | Supõe tentativas aproximadamente independentes e conhecimento de N; N subestimado infla o resultado; não corrige dependência entre tentativas. |
| S16 | **The Probability of Backtest Overfitting**; Bailey, D. H.; Borwein, J. M.; López de Prado, M.; Zhu, Q. J. (versão de trabalho (SSRN 2326253); publicação em periódico NÃO VERIFICADA por mim) | Journal of Computational Finance; <https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf> | PDF aberto e texto extraído (resumo e introdução lidos); demais seções NÃO lidas | Define a probabilidade de sobreajuste do backtest como a chance de a melhor configuração no período de ajuste ficar abaixo da mediana fora dele, e a estima por validação cruzada combinatoriamente simétrica; argumentam que o hold-out simples é pouco confiável em backtests. | Exige várias configurações comparáveis e séries de mesmo comprimento; com uma única estratégia fixa a ferramenta não se aplica. |
| S17 | **Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance**; Bailey, D. H.; Borwein, J. M.; López de Prado, M.; Zhu, Q. J. (2014) | Notices of the American Mathematical Society; <https://doi.org/10.1090/noti1105> | registro OpenAlex (metadados e resumo) (apenas o início do resumo); texto integral NÃO lido | Apresenta o backtest como simulação histórica cujas estatísticas (Sharpe) são enganosas quando muitas configurações são testadas; é a versão expositiva do problema tratado em S15 e S16. | Só o início do resumo foi lido: não uso para números. |
| S18 | **... and the Cross-Section of Expected Returns**; Harvey, C. R.; Liu, Y.; Zhu, H. (2014 (NBER) / 2016 (RFS; o registro mostra publicação em 2015)) | Review of Financial Studies; <https://doi.org/10.1093/rfs/hhv059> | registro OpenAlex (metadados e resumo) (resumo da versão RFS e da versão NBER); texto integral NÃO lido | Com centenas de fatores testados, o critério usual de significância não vale; propõem uma estrutura de múltiplos testes e indicam que um fator novo precisa de estatística t acima de cerca de 3,0. | Fatores de ações; o limiar 3,0 vale para o ritmo de descoberta daquela literatura, não para este projeto. |
| S19 | **Replicating Anomalies**; Hou, K.; Xue, C.; Zhang, L. (2020) | Review of Financial Studies; <https://doi.org/10.1093/rfs/hhy131> | resumo obtido da API do Semantic Scholar (somente metadados e resumo); texto integral NÃO lido | Replicando 452 anomalias de ações, cerca de 65% não passam no teste básico de significância e cerca de 82% não passam um limiar mais exigente; mesmo as que passam têm magnitude bem menor que a divulgada. | Ações; mostra o quanto a literatura publicada superestima efeitos, não que cripto seja igual. |
| S20 | **A Taxonomy of Anomalies and their Trading Costs**; Novy-Marx, R.; Velikov, M. (2014 (NBER Working Paper 20721; publicação em periódico NÃO VERIFICADA)) | NBER Working Paper; <https://doi.org/10.3386/w20721> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Depois dos custos de negociação, a maioria das anomalias de alto giro deixa de render com significância, enquanto as de giro unilateral mensal abaixo de 50% frequentemente seguem rendendo, sobretudo com uma faixa de tolerância entre comprar e manter. | Ações americanas com preços de custo estimados; cripto tem estrutura de custo diferente (taxa percentual fixa). |
| S21 | **Trading Is Hazardous to Your Wealth: The Common Stock Investment Performance of Individual Investors**; Barber, B. M.; Odean, T. (2000) | The Journal of Finance; <https://doi.org/10.1111/0022-1082.00226> | registro OpenAlex (metadados e resumo) (resumo completo lido); texto integral NÃO lido | Entre 66.465 domicílios de uma corretora (1991-1996), os que mais operaram tiveram retorno anual muito menor que o do mercado; o excesso de confiança explica o alto giro e o mau desempenho. | Investidores individuais em ações em 1991-1996; não é prova sobre o sistema do projeto. |
| S22 | **Investor attention and cryptocurrency: Evidence from the Bitcoin market**; Zhu, P.; Zhang, X.; Wu, Y.; Zheng, H.; Zhang, Y. (2021) | PLoS ONE; <https://doi.org/10.1371/journal.pone.0246331> | registro OpenAlex (metadados e resumo) (começo do resumo); texto integral NÃO lido | Mostra relação (causalidade de Granger) entre atenção do investidor e retorno e volatilidade realizada do Bitcoin, com efeitos lineares e não lineares e previsão fora da amostra. | Só o início do resumo lido; causalidade de Granger não é causalidade econômica; força da previsão fora da amostra NÃO VERIFICADA. |
| S23 | **Building Diversified Portfolios that Outperform Out of Sample**; López de Prado, M. M. (2016) | The Journal of Portfolio Management; <https://doi.org/10.3905/jpm.2016.42.4.059> | registro OpenAlex (metadados e resumo); texto integral NÃO lido | Propõe a paridade de risco hierárquica, que usa só a estrutura de correlação para montar carteira sem inverter a matriz de covariância, e relata menor variância fora da amostra em simulações. | Simulações de Monte Carlo do próprio autor; com 2 ativos (BTC e ETH) a ferramenta é desnecessária. |
| S24 | **Crypto carry**; Schmeling, M.; Schrimpf, A.; Todorov, K. (2023) | BIS Working Paper 1087; <https://www.bis.org/publ/work1087.htm> | página do BIS aberta (resumo) | O carry de futuros de cripto é grande e variável, e prevê quedas de preço; é guiado por demanda alavancada de varejo e escassez de capital de arbitragem. | Futuros de BTC e ETH, não spot; não discute perpétuos; fora do escopo do Spot Testnet (sem venda a descoberto). |
| S25 | **Tabela pública de taxas de negociação (spot) da Binance**; Binance (documentação oficial) (lida em 21/12/2026) | página oficial; <https://www.binance.com/en/fee/schedule> | página aberta; taxa-base lida | A taxa-base de spot é 0,100% para ordens passivas e agressivas, e 0,075% quando paga em BNB, ou seja, a premissa de 0,10% por lado do simulador coincide com a base pública. | Depende do nível do usuário; página pode mudar; o deslizamento e o spread NÃO constam nela. |
| S26 | **Spot Test Network: informações gerais**; Binance (documentação oficial para desenvolvedores) (lida em 21/12/2026) | página oficial; <https://developers.binance.com/docs/binance-spot-api-docs/testnet/general-info> | página aberta | O testnet é separado da produção, com saldos virtuais que não saem de lá, limites e filtros em geral iguais aos da produção e reinício aproximadamente mensal sem aviso; a página não diz se os preços são simulados. | A fidelidade do livro de ofertas do testnet à produção NÃO consta; custo de execução medido no testnet não pode ser tratado como real. |
| S27 | **Cryptocurrency market microstructure: a systematic literature review**; de Almeida, J. M.; Gonçalves, T. C. (2023) | Annals of Operations Research; <https://doi.org/10.1007/s10479-023-05627-5> | registro OpenAlex (metadados e resumo); resumo descreve apenas método e escopo (138 artigos); conclusões NÃO lidas | Revisão sistemática de 138 artigos de microestrutura de cripto, usada aqui apenas como mapa de que o tema existe; as conclusões específicas não foram lidas. | Sem conteúdo quantitativo lido: não sustenta nenhuma hipótese sozinho. |

## 3. Hipóteses matematicamente testáveis derivadas

Regras comuns: custo-base 0,15% por lado (taxa 0,10% verificada [S25]; deslizamento 0,05% NÃO verificado) com sensibilidade 0,25%; execução na abertura da vela seguinte; confirmação só com dados posteriores a 2026-12-15; reprovação por padrão; N de testes declarado; Holm.

### K01: Momentum de série temporal em BTC/ETH líquido de custo
* **Fontes:** S01, S02, S04
* **Variável:** sinal = sinal do retorno acumulado de L dias; resposta = retorno do dia seguinte (execução na abertura)
* **Estatística:** diferença de média do retorno seguinte entre sinal positivo e negativo, bootstrap em blocos, erro-padrão robusto à autocorrelação; retorno líquido da estratégia long/caixa contra caixa e comprar-e-manter
* **Aceitação:** líquido > 0 com IC95% inferior > 0, Sharpe deflacionado (N declarado) > 0,95, Holm < 0,05, positivo a custo 0,25% por lado, ≥ 100 operações e ≥ 180 dias
* **Abandono:** IC95% superior < 0 após ≥ 50 operações, ou líquido < caixa em dois blocos de 90 dias seguidos
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** 0,15% por lado (taxa [S25] verificada; deslizamento NÃO verificado); giro baixo é condição para a hipótese fazer sentido [S20]
* **Agentes que devem usar:** TREND, EINSTEIN, CHRONOS, NEURAL, STRATEGIST
* **Nota:** L fixo (um único valor) declarado antes da execução; é a base de H-B do pré-registro.

### K02: Regras técnicas não superam o acaso quando se corrige a seleção entre regras
* **Fontes:** S06, S07, S15
* **Variável:** universo de regras declarado de antemão (famílias e grades fixas, contagem N); resposta = retorno líquido de cada regra
* **Estatística:** teste Reality Check ou SPA sobre o universo inteiro; Sharpe deflacionado do melhor com N = tamanho do universo
* **Aceitação:** p ajustado < 0,05 E DSR > 0,95 do melhor; caso contrário o resultado é o acaso
* **Abandono:** se p ajustado ≥ 0,05 o universo inteiro é abandonado como fonte de sinal (resultado esperado)
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** custo completo incluído na resposta; sem custo o teste não vale
* **Agentes que devem usar:** VISION, LEVELS, EINSTEIN, CHRONOS, AUDITOR
* **Nota:** Não se amplia o universo depois de ver resultado.

### K03: Padrões de price action carregam informação condicional além do incondicional
* **Fontes:** S08
* **Variável:** indicador binário de padrão (definição matemática fixa, ex.: rompimento de máxima de N velas, fundo duplo por critério de kernel); resposta = retorno nas próximas h velas
* **Estatística:** diferença entre a distribuição condicional e incondicional (Kolmogorov-Smirnov ou diferença de médias por bootstrap em blocos); número de padrões declarado
* **Aceitação:** diferença líquida de custo > custo de ida e volta de 0,30% E p ajustado (Holm) < 0,05
* **Abandono:** diferença bruta < 0,30% ou p ajustado ≥ 0,05 para todos os padrões declarados
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** informação condicional bruta de um décimo de ponto percentual não paga 0,30%: o limite de aceitação é líquido
* **Agentes que devem usar:** VISION, LEVELS, EINSTEIN
* **Nota:** Padrão 'visual' sem definição matemática é descartado.

### K04: BTC/ETH não exibem reversão à média explorável em horizonte horário/diário
* **Fontes:** S09, S05
* **Variável:** razão de variância VR(q) de retornos de 1 h e 1 dia para q = 2, 4, 8, 16 (conjunto fixo)
* **Estatística:** estatística de Lo-MacKinlay com erro robusto a heterocedasticidade; se VR < 1 significativo, regra de reversão com entrada em desvio fixo; resposta líquida
* **Aceitação:** VR < 1 com p ajustado < 0,05 E retorno líquido da reversão > 0 com IC95% inferior > 0
* **Abandono:** VR consistente com 1 (ou > 1, momentum) em ambos os ativos: abandonar reversão
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** reversão tem giro alto: o bruto precisa superar 0,30% por ciclo
* **Agentes que devem usar:** TREND, NEURAL, MULTIVERSE, EINSTEIN
* **Nota:** A literatura aponta momentum diário nas maiores moedas [S05]: a hipótese-nula é a mais provável.

### K05: Desequilíbrio do livro (OFI) prevê o retorno de curtíssimo prazo em BTC/ETH
* **Fontes:** S10
* **Variável:** OFI nos melhores preços em janelas de 10 s a 1 min; resposta = variação do preço médio no próximo intervalo
* **Estatística:** regressão linear do retorno sobre OFI normalizado por profundidade, erros robustos; R² fora da amostra
* **Aceitação:** R² fora da amostra > 0 e inclinação estável entre blocos, E ganho esperado por ordem > meio spread + taxa
* **Abandono:** ganho esperado < custo de uma ordem agressiva (0,10% de taxa mais meio spread): abandonar como sinal e usar só como alerta de liquidez
* **Dados:** livro de ofertas de produção prospectivo (não existe histórico local); NÃO VERIFICADA a disponibilidade pública de histórico
* **Custo de transação:** efeito de segundos a minutos é muito menor que 0,10% de taxa por lado: quase certamente não executável por ordens agressivas
* **Agentes que devem usar:** FLOW, VOLUME, SENTINEL
* **Nota:** Uso mais plausível: filtro de execução, não alfa.

### K06: Toxicidade do fluxo (VPIN) antecede volatilidade, o que permite abster-se
* **Fontes:** S11
* **Variável:** VPIN em baldes de volume fixo; resposta = volatilidade realizada (não a direção) nas próximas horas
* **Estatística:** correlação de ordem entre VPIN e volatilidade futura, teste fora da amostra com divisão temporal
* **Aceitação:** correlação de ordem > 0 com IC95% inferior > 0 em 2 de 2 ativos, usada para reduzir exposição (não para prever direção)
* **Abandono:** correlação indistinguível de zero: abandonar
* **Dados:** negócios individuais classificados em compra/venda; só prospectivo
* **Custo de transação:** efeito sobre custo: redução de exposição não gera taxa; mede-se perda evitada
* **Agentes que devem usar:** FLOW, SENTINEL, GUARDIAN
* **Nota:** Resultado seria útil para a inteligência de 'não operar'.

### K07: O custo de execução cresce com a iliquidez medida e com o tamanho da ordem
* **Fontes:** S12, S27, S26
* **Variável:** ILLIQ diário = média de |retorno| / volume em dinheiro; custo medido de uma ordem de US$ 470 contra o livro
* **Estatística:** correlação de ordem entre ILLIQ do dia e custo medido; IC95% do deslizamento
* **Aceitação:** limite superior IC95% do deslizamento ≤ 0,05% (premissa do simulador) para BTC e ETH
* **Abandono:** se > 0,05%, o simulador é otimista e o diagnóstico de prejuízo deve ser refeito com o custo medido
* **Dados:** livro público prospectivo (somente leitura); o testnet não serve para custo real [S26]
* **Custo de transação:** é a própria medição do custo
* **Agentes que devem usar:** VOLUME, EXECUTOR, SHIELD, SENTINEL
* **Nota:** É a HF-3 de TRES_HIPOTESES_FINANCEIRAS.md.

### K08: Dimensionamento por volatilidade melhora risco/retorno frente a exposição fixa de mesma média
* **Fontes:** S13, S14
* **Variável:** peso = meta de volatilidade / volatilidade EWMA, com banda de rebalanceamento
* **Estatística:** diferença de Sharpe líquido e de queda máxima contra exposição fixa com mesma média; bootstrap em blocos
* **Aceitação:** queda máxima menor E diferença de Sharpe com IC95% inferior > 0 (esperado INCONCLUSIVO por tamanho de amostra)
* **Abandono:** queda máxima maior que a do controle ou giro excessivo: abandonar
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** giro limitado por banda de 25%; custo 0,15% por lado
* **Agentes que devem usar:** CAPITAL, GUARDIAN, SHIELD, MULTIVERSE
* **Nota:** É a HF-2.

### K09: Qualquer Sharpe reportado deve ser deflacionado pelo número de tentativas
* **Fontes:** S15
* **Variável:** Sharpe observado, T, assimetria, curtose, N de tentativas
* **Estatística:** DSR = Φ((SR − SR0)√(T−1)/√(1 − γ3·SR + (γ4−1)/4·SR²)), com SR0 do Sharpe máximo esperado em N tentativas
* **Aceitação:** DSR > 0,95 para aprovar
* **Abandono:** DSR ≤ 0,5: tratar como acaso
* **Dados:** só séries de retorno líquido da estratégia
* **Custo de transação:** sempre líquido
* **Agentes que devem usar:** EINSTEIN, CHRONOS, AUDITOR, CHALLENGER, SUPERVISOR
* **Nota:** Implementação de referência local: research/homologacao/amostra_minima.py.

### K10: Probabilidade de sobreajuste (PBO) da seleção de configurações do laboratório
* **Fontes:** S16, S17
* **Variável:** matriz de retornos líquidos de todas as configurações testadas (mesmo período)
* **Estatística:** validação cruzada combinatoriamente simétrica; PBO = fração de partições em que a melhor no treino fica abaixo da mediana fora dele
* **Aceitação:** PBO < 0,2 para considerar seleção confiável (limiar de planejamento NÃO fixado pela fonte)
* **Abandono:** PBO ≥ 0,5: a seleção não tem valor
* **Dados:** retornos líquidos de todas as variantes já testadas (≈ 130 anteriores); só se aplica a conjuntos com várias variantes comparáveis
* **Custo de transação:** sempre líquido
* **Agentes que devem usar:** CHRONOS, EINSTEIN, AUDITOR
* **Nota:** Para uma estratégia única e fixa não se aplica.

### K11: Limiar de significância deve subir com o número de testes (t > 3)
* **Fontes:** S18, S19
* **Variável:** estatística t de cada teste declarado e N total de testes do laboratório
* **Estatística:** ajuste de Holm ou Bonferroni; t mínimo de planejamento 3,0
* **Aceitação:** t ajustado supera o limiar e passa também em dados novos
* **Abandono:** t < 2 ou queda fora da amostra: abandonar
* **Dados:** todos os testes registrados
* **Custo de transação:** líquido
* **Agentes que devem usar:** EINSTEIN, AUDITOR, CHALLENGER, SUPERVISOR, MAGNUS
* **Nota:** Calibra a régua de evidência dos agentes executivos: efeitos publicados são em geral menores [S19].

### K12: Operar só compensa se o ganho esperado supera o custo (inteligência de 'não operar')
* **Fontes:** S20, S21, S25
* **Variável:** razão = ganho bruto esperado da operação / custo de ida e volta (0,30%)
* **Estatística:** comparar com caixa; diferença pareada líquida de operar versus abster-se; controle aleatório
* **Aceitação:** operar > caixa líquido com IC95% inferior > 0
* **Abandono:** operar ≤ caixa: a decisão correta é permanecer em caixa
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** taxa 0,10% por lado verificada [S25]; deslizamento NÃO verificado
* **Agentes que devem usar:** SHIELD, CHRONOS, STRATEGIST, EXECUTOR, MAGNUS
* **Nota:** É a base de HF-1.

### K13: Atenção/sentimento prevê retorno, mas não deve ser tratado como previsão antes de teste
* **Fontes:** S02, S22
* **Variável:** índice de atenção (buscas ou sentimento; fonte declarada), resposta = retorno nas próximas 1 a 7 dias
* **Estatística:** correlação de ordem defasada, teste fora da amostra, Holm
* **Aceitação:** correlação de ordem ≠ 0 com IC95% excluindo 0 em dados novos E ganho líquido > custo
* **Abandono:** indistinguível de 0: sentimento permanece contexto, nunca sinal
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória); série de atenção/sentimento (fonte NÃO VERIFICADA)
* **Custo de transação:** líquido de 0,30% por ciclo
* **Agentes que devem usar:** PULSE, ORACLE, MACRO
* **Nota:** Fonte de dados de atenção precisa ser pública e gratuita; NÃO VERIFICADA aqui.

### K14: Correlação BTC-ETH alta anula o ganho de diversificação com 2 ativos
* **Fontes:** S23
* **Variável:** correlação móvel de retornos diários BTC-ETH; queda máxima da carteira equiponderada vs. cada ativo
* **Estatística:** correlação de Pearson e de ordem em janelas de 30 e 90 dias; diferença de queda máxima
* **Aceitação:** correlação média ≥ 0,8 com queda máxima da carteira dentro de 10% da de cada ativo sozinho: tratar os 2 como uma única aposta de risco
* **Abandono:** correlação média < 0,5 e queda máxima menor que a de cada ativo sozinho: diversificação tem valor
* **Dados:** velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)
* **Custo de transação:** rebalanceamento só com banda; custo 0,15% por lado
* **Agentes que devem usar:** CAPITAL, MULTIVERSE, GUARDIAN
* **Nota:** Teste descritivo; não gera retorno por si.

### K15: Preços do testnet seguem os de produção com defasagem e erro pequenos
* **Fontes:** S26
* **Variável:** diferença relativa entre fechamento de 1 min do testnet e da produção; defasagem
* **Estatística:** mediana e percentil 99 do erro absoluto relativo
* **Aceitação:** mediana < 0,02% e percentil 99 < 0,10%
* **Abandono:** erro maior: resultados de testnet não são transferíveis; conclusões de lucro ficam ressalvadas
* **Dados:** leitura pública de ambos os endpoints, sem chave de escrita (prospectivo)
* **Custo de transação:** n/a (qualidade de dado)
* **Agentes que devem usar:** ATLAS, SENTINEL, EXECUTOR, AUDITOR
* **Nota:** Resolve a ressalva [S26] sobre fidelidade do simulador.

## 4. Quais agentes devem usar cada conhecimento

| Agente | Hipóteses/conhecimentos | Lacuna |
|---|---|---|
| ATLAS | K15 | Qualidade de dados: nenhuma fonte acadêmica; K15 é uma checagem de fidelidade, não conhecimento. |
| ORACLE | K13 | Só o conceito de atenção (K13); a separação entre fato e especulação em notícias não tem fonte verificada: lacuna. |
| PULSE | K13 |  |
| LEVIATHAN | (nenhum verificado) | Nenhuma fonte verificada sobre dados on-chain nesta rodada: lacuna declarada (NÃO VERIFICADO). Antes de usar, procurar fonte pública e reprodutível. |
| MACRO | K13 | Nenhuma fonte verificada sobre indicadores macro e cripto nesta rodada: lacuna declarada (NÃO VERIFICADO). |
| VISION | K02, K03 |  |
| TREND | K01, K04 |  |
| VOLUME | K05, K07 |  |
| FLOW | K05, K06 |  |
| LEVELS | K02, K03 |  |
| EINSTEIN | K01, K02, K03, K04, K09, K10, K11 |  |
| CHRONOS | K01, K02, K09, K10, K12 |  |
| MULTIVERSE | K04, K08, K14 |  |
| NEURAL | K01, K04 |  |
| GUARDIAN | K06, K08, K14 |  |
| CAPITAL | K08, K14 |  |
| SHIELD | K07, K08, K12 |  |
| SENTINEL | K05, K06, K07, K15 |  |
| SUPERVISOR | K09, K11 |  |
| CHALLENGER | K09, K11 |  |
| STRATEGIST | K01, K12 |  |
| MAGNUS | K11, K12 |  |
| EXECUTOR | K07, K12, K15 |  |
| AUDITOR | K02, K09, K10, K11, K15 |  |

## 5. Fontes descartadas ou não usadas, e por quê

| Item | Motivo |
|---|---|
| Conteúdo de traders, vídeos, blogs, fóruns, newsletters de sinais, backtests sem código e material comercial | Popularidade e resultados divulgados não contam como prova; não reproduzíveis. |
| Tzouvanas, Kizys e Tsend-Ayush (2019), Economics Letters, momentum de curto prazo em cripto | Registro localizado (doi 10.1016/j.econlet.2019.108728), mas o resumo não foi recuperado: achado NÃO VERIFICADO; não usado. |
| Makarov e Schoar (2020), Journal of Financial Economics, arbitragem em mercados cripto | Registro localizado (doi 10.1016/j.jfineco.2019.07.001); resumo não recuperado: achado NÃO VERIFICADO; não usado. |
| Gerritsen et al. (2019, Finance Research Letters) e Wen et al. (2022, NAJEF) sobre regras técnicas e momento/reversão intradiária em cripto | Registros localizados; resumos não recuperados; NÃO VERIFICADO; não usados. |
| Han (2026), 'Are Cryptocurrency Factors Investable?' (SSRN) | Registro localizado; resumo não recuperado: relevante para investibilidade, mas NÃO LIDO; só citado como pista. |
| Kelly (1956), Thorp, Brock-Lakonishok-LeBaron (1992), Kyle (1985), Roll (1984), Corsi (2009, HAR), Kahneman-Tversky (1979) | Clássicos que NÃO abri nesta rodada: não citados como verificados. |
| Resultados acadêmicos em ações usados como prova em cripto | Transferem-se como hipóteses, nunca como prova (S09, S12, S13, S14, S20, S21 estão nessa categoria). |

## 6. NÃO VERIFICADO (resumo)

Texto integral de quase todas as fontes (só S15 e S16 foram lidos em PDF, S10, S24, S25 e S26 em página; as demais, só o resumo); resultado empírico de S07; volume e ano de publicação de S02 e S16; deslizamento real da Binance; spread de BTC/ETH; histórico público de livro de ofertas spot; evidência cripto sobre dimensionamento por volatilidade; fontes para on-chain, macro e notícias.
