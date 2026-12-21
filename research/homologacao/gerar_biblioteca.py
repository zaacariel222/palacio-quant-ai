"""Gera docs/homologacao/BIBLIOTECA_CONHECIMENTO.md e docs/homologacao/dados/biblioteca_conhecimento.json a partir dos dados abaixo.

Sem rede, sem IA, sem dados de mercado. As fontes foram abertas em 21/12/2026 (ver campo `leitura` de cada uma). Só consta como
verificado o que foi realmente aberto; o resto está marcado NÃO VERIFICADO. Parafraseado, sem trechos longos.
Uso: python research/homologacao/gerar_biblioteca.py
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MD = RAIZ / "docs" / "homologacao" / "BIBLIOTECA_CONHECIMENTO.md"
JS = RAIZ / "docs" / "homologacao" / "dados" / "biblioteca_conhecimento.json"

AGENTES = ["ATLAS", "ORACLE", "PULSE", "LEVIATHAN", "MACRO", "VISION", "TREND", "VOLUME", "FLOW", "LEVELS", "EINSTEIN", "CHRONOS",
           "MULTIVERSE", "NEURAL", "GUARDIAN", "CAPITAL", "SHIELD", "SENTINEL", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS", "EXECUTOR", "AUDITOR"]

RA = "registro OpenAlex (metadados e resumo)"
FONTES = [
    dict(id="S01", titulo="Time series momentum", autores="Moskowitz, T. J.; Ooi, Y. H.; Pedersen, L. H.", ano=2012, veiculo="Journal of Financial Economics 104(2), 228-250",
         link="https://doi.org/10.1016/j.jfineco.2011.11.003", leitura=RA + " e registro Crossref (volume e páginas); texto integral NÃO lido", tema=["tendência", "momentum"],
         achado="Em 58 futuros líquidos (índices, moedas, commodities, títulos), o retorno passado de 1 a 12 meses prevê o retorno seguinte, com reversão parcial em horizontes mais longos; uma carteira diversificada dessas regras rende bem em mercados extremos.",
         limitacoes="Futuros diversificados, horizonte de meses; não é cripto nem horizonte horário; custos de negociação não são o foco do resumo lido."),
    dict(id="S02", titulo="Risks and Returns of Cryptocurrency", autores="Liu, Y.; Tsyvinski, A.", ano="2020 (online; Review of Financial Studies, volume 34 em 2021 segundo o diagnóstico anterior, NÃO VERIFICADO aqui)",
         veiculo="Review of Financial Studies", link="https://doi.org/10.1093/rfs/hhaa113", leitura=RA + "; texto integral NÃO lido", tema=["momentum", "comportamento", "cripto"],
         achado="Os retornos de cripto são explicados por fatores próprios do mercado cripto (e não pelos de ações); há forte momentum de série temporal e proxies de atenção do investidor preveem retornos futuros.",
         limitacoes="Horizontes semanais; amostra e custos de execução não conferidos por mim; o resumo não informa tratamento de custo."),
    dict(id="S03", titulo="Common Risk Factors in Cryptocurrency", autores="Liu, Y.; Tsyvinski, A.; Wu, X.", ano=2022, veiculo="The Journal of Finance", link="https://doi.org/10.1111/jofi.13119",
         leitura=RA + "; texto integral NÃO lido", tema=["momentum", "fatores", "cripto"],
         achado="Três fatores (mercado, tamanho e momentum) bastam para explicar retornos esperados no corte transversal de cripto; dez características formam carteiras comprada-vendida com excessos significativos.",
         limitacoes="Carteiras comprada-vendida em universo amplo; investibilidade e custos não verificados aqui; não se aplica a long-only BTC/ETH."),
    dict(id="S04", titulo="A Century of Evidence on Trend-Following Investing", autores="Hurst, B.; Ooi, Y. H.; Pedersen, L. H.", ano=2017, veiculo="The Journal of Portfolio Management",
         link="https://doi.org/10.3905/jpm.2017.44.1.015", leitura=RA + "; texto integral NÃO lido", tema=["tendência"],
         achado="Seguidores de tendência diversificados entre mercados globais tiveram retorno médio positivo em cada década desde 1880 e bom desempenho em 8 de 10 grandes crises.",
         limitacoes="Mercados globais tradicionais e dados reconstruídos; nada sobre cripto ou BTC/ETH; resultado de carteira diversificada, não de um ativo."),
    dict(id="S05", titulo="Up or down? Short-term reversal, momentum, and liquidity effects in cryptocurrency markets", autores="Zaremba, A.; Bilgin, M. H.; Long, H.; Mercik, A. R.; Szczygielski, J. J.",
         ano=2021, veiculo="International Review of Financial Analysis", link="https://doi.org/10.1016/j.irfa.2021.101908", leitura=RA + "; texto integral NÃO lido", tema=["reversão à média", "liquidez", "momentum"],
         achado="Com mais de 3.600 moedas, o retorno do último dia prevê reversão (baixos retornos superam altos), atribuída à iliquidez da maioria das moedas; as maiores e mais negociadas exibem momentum diário em vez de reversão.",
         limitacoes="Corte transversal com muitas moedas ilíquidas; custos de negociação das caudas ilíquidas não permitem extrapolar para BTC/ETH."),
    dict(id="S06", titulo="Technical trading and cryptocurrencies", autores="Hudson, R. S.; Urquhart, A.", ano=2019, veiculo="Annals of Operations Research", link="https://doi.org/10.1007/s10479-019-03357-1",
         leitura=RA + " (resumo completo lido); texto integral NÃO lido", tema=["price action", "regras técnicas"],
         achado="Com cerca de 15.000 regras técnicas em 5 classes aplicadas a dois mercados de Bitcoin e três moedas, os autores relatam previsibilidade e lucro por classe, com custos de equilíbrio acima dos típicos, e proteção contra quedas; porém dizem que não há previsibilidade para o Bitcoin na amostra fora do período de ajuste.",
         limitacoes="Resultado contradiz o diagnóstico local, o que NÃO é evidência a favor dele; muitas regras e busca em grade; período exato e tratamento de custos NÃO VERIFICADOS (só o resumo)."),
    dict(id="S07", titulo="Data-Snooping, Technical Trading Rule Performance, and the Bootstrap", autores="Sullivan, R.; Timmermann, A.; White, H.", ano=1999, veiculo="The Journal of Finance",
         link="https://doi.org/10.1111/0022-1082.00163", leitura=RA + "; o resumo descreve o método (Reality Check de White aplicado a um universo de regras técnicas em 100 anos de dados do Dow Jones) e NÃO o resultado; resultado NÃO VERIFICADO",
         tema=["estatística", "regras técnicas", "sobreajuste"],
         achado="Propõe avaliar regras técnicas contra o universo inteiro de onde saíram (teste Reality Check), corrigindo o viés de seleção, em vez de reportar só a melhor.",
         limitacoes="Resultado empírico do estudo não lido; ações americanas, não cripto."),
    dict(id="S08", titulo="Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation", autores="Lo, A. W.; Mamaysky, H.; Wang, J.", ano=2000, veiculo="The Journal of Finance",
         link="https://doi.org/10.1111/0022-1082.00265", leitura=RA + " (resumo completo lido); texto integral NÃO lido", tema=["price action", "padrões"],
         achado="Propõe reconhecer padrões gráficos de forma sistemática com regressão por kernel e comparar a distribuição condicional dos retornos com a incondicional; em ações americanas (1962-1996), alguns indicadores trazem informação incremental, com valor prático possível.",
         limitacoes="Ações americanas diárias, não cripto; 'informação incremental' não é lucro líquido de custos; não testa custos."),
    dict(id="S09", titulo="Stock Market Prices Do Not Follow Random Walks: Evidence from a Simple Specification Test", autores="Lo, A. W.; MacKinlay, A. C.", ano=1988, veiculo="Review of Financial Studies 1(1), 41-66",
         link="https://doi.org/10.1093/rfs/1.1.41", leitura=RA + "; texto integral NÃO lido", tema=["reversão à média", "estatística"],
         achado="Compara variâncias estimadas em frequências diferentes (razão de variância) e rejeita o passeio aleatório para retornos semanais de ações, sem que isso implique reversão à média estacionária.",
         limitacoes="Ações, 1962-1985; é teste de forma, não regra operável; rejeição pode refletir iliquidez e heterocedasticidade."),
    dict(id="S10", titulo="The Price Impact of Order Book Events", autores="Cont, R.; Kukanov, A.; Stoikov, S.", ano="2010 (arXiv); Journal of Financial Econometrics 2014 (segundo a página)", veiculo="arXiv 1011.6402",
         link="https://arxiv.org/abs/1011.6402", leitura="página arXiv aberta (resumo)", tema=["microestrutura", "fluxo de ordens"],
         achado="Em intervalos curtos, a variação de preço está ligada ao desequilíbrio do fluxo de ordens nos melhores preços, com relação aproximadamente linear cuja inclinação diminui com a profundidade.",
         limitacoes="50 ações americanas (NYSE TAQ); horizonte muito curto; sem custos; não validado em cripto."),
    dict(id="S11", titulo="Flow Toxicity and Liquidity in a High-frequency World", autores="Easley, D.; López de Prado, M. M.; O'Hara, M.", ano=2012, veiculo="Review of Financial Studies",
         link="https://doi.org/10.1093/rfs/hhs053", leitura=RA + "; texto integral NÃO lido", tema=["microestrutura", "fluxo de ordens", "liquidez", "volatilidade"],
         achado="Define VPIN, medida de toxicidade do fluxo baseada em desequilíbrio de volume em tempo de volume, e a apresenta como indicador útil de volatilidade de curto prazo induzida por seleção adversa.",
         limitacoes="Exige classificação de negócios em compras e vendas; o resumo não informa uso em direção de preço; não validado em cripto."),
    dict(id="S12", titulo="Illiquidity and stock returns: cross-section and time-series effects", autores="Amihud, Y.", ano=2002, veiculo="Journal of Financial Markets",
         link="https://doi.org/10.1016/s1386-4181(01)00024-6", leitura="registro OpenAlex da mesma obra em versão de capítulo de livro (doi 10.1017/cbo9780511844393.010), cujo resumo foi lido; artigo original NÃO lido", tema=["liquidez"],
         achado="Mede iliquidez pela razão diária entre retorno absoluto e volume em dinheiro (resposta de preço por dólar negociado) e propõe que o retorno esperado cresce com a iliquidez esperada.",
         limitacoes="Ações americanas; a razão é medida rudimentar de impacto; a versão lida é a do capítulo."),
    dict(id="S13", titulo="Volatility-Managed Portfolios", autores="Moreira, A.; Muir, T.", ano=2017, veiculo="The Journal of Finance", link="https://doi.org/10.1111/jofi.12513",
         leitura=RA + "; texto integral NÃO lido", tema=["volatilidade", "gestão de risco"],
         achado="Reduzir a exposição quando a volatilidade recente é alta eleva o Sharpe de vários fatores de ações e do carry de moedas, porque variações de volatilidade não são compensadas por mudanças proporcionais no retorno esperado.",
         limitacoes="Fatores de ações e moedas, não cripto; outros estudos questionam a robustez (ver S14)."),
    dict(id="S14", titulo="Conditional Volatility Targeting", autores="Bongaerts, D.; Kang, X.; van Dijk, M.", ano=2020, veiculo="Financial Analysts Journal", link="https://doi.org/10.1080/0015198x.2020.1790853",
         leitura=RA + "; texto integral NÃO lido", tema=["volatilidade", "gestão de risco"],
         achado="O dimensionamento convencional por volatilidade não melhora de forma consistente o desempenho em ações globais e pode piorar a queda máxima; sugerem ajustar a exposição só nos estados extremos de volatilidade.",
         limitacoes="Ações e fatores de momentum, não cripto; a versão condicional é proposta e avaliada pelos próprios autores."),
    dict(id="S15", titulo="The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality", autores="Bailey, D. H.; López de Prado, M.", ano=2014, veiculo="Journal of Portfolio Management (SSRN 2460551)",
         link="https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf", leitura="PDF aberto e texto extraído (versão de 31/07/2014); apêndice do Sharpe máximo esperado conferido", tema=["estatística", "sobreajuste"],
         achado="Quanto mais configurações se testam, maior o Sharpe máximo esperado só por acaso; o Sharpe deflacionado desconta isso (número de tentativas, assimetria, curtose, tamanho da amostra) e dá a probabilidade de o Sharpe verdadeiro ser positivo.",
         limitacoes="Supõe tentativas aproximadamente independentes e conhecimento de N; N subestimado infla o resultado; não corrige dependência entre tentativas."),
    dict(id="S16", titulo="The Probability of Backtest Overfitting", autores="Bailey, D. H.; Borwein, J. M.; López de Prado, M.; Zhu, Q. J.", ano="versão de trabalho (SSRN 2326253); publicação em periódico NÃO VERIFICADA por mim",
         veiculo="Journal of Computational Finance", link="https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf", leitura="PDF aberto e texto extraído (resumo e introdução lidos); demais seções NÃO lidas", tema=["estatística", "sobreajuste"],
         achado="Define a probabilidade de sobreajuste do backtest como a chance de a melhor configuração no período de ajuste ficar abaixo da mediana fora dele, e a estima por validação cruzada combinatoriamente simétrica; argumentam que o hold-out simples é pouco confiável em backtests.",
         limitacoes="Exige várias configurações comparáveis e séries de mesmo comprimento; com uma única estratégia fixa a ferramenta não se aplica."),
    dict(id="S17", titulo="Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance", autores="Bailey, D. H.; Borwein, J. M.; López de Prado, M.; Zhu, Q. J.",
         ano=2014, veiculo="Notices of the American Mathematical Society", link="https://doi.org/10.1090/noti1105", leitura=RA + " (apenas o início do resumo); texto integral NÃO lido", tema=["estatística", "sobreajuste"],
         achado="Apresenta o backtest como simulação histórica cujas estatísticas (Sharpe) são enganosas quando muitas configurações são testadas; é a versão expositiva do problema tratado em S15 e S16.",
         limitacoes="Só o início do resumo foi lido: não uso para números."),
    dict(id="S18", titulo="... and the Cross-Section of Expected Returns", autores="Harvey, C. R.; Liu, Y.; Zhu, H.", ano="2014 (NBER) / 2016 (RFS; o registro mostra publicação em 2015)", veiculo="Review of Financial Studies",
         link="https://doi.org/10.1093/rfs/hhv059", leitura=RA + " (resumo da versão RFS e da versão NBER); texto integral NÃO lido", tema=["estatística", "múltiplos testes"],
         achado="Com centenas de fatores testados, o critério usual de significância não vale; propõem uma estrutura de múltiplos testes e indicam que um fator novo precisa de estatística t acima de cerca de 3,0.",
         limitacoes="Fatores de ações; o limiar 3,0 vale para o ritmo de descoberta daquela literatura, não para este projeto."),
    dict(id="S19", titulo="Replicating Anomalies", autores="Hou, K.; Xue, C.; Zhang, L.", ano=2020, veiculo="Review of Financial Studies", link="https://doi.org/10.1093/rfs/hhy131",
         leitura="resumo obtido da API do Semantic Scholar (somente metadados e resumo); texto integral NÃO lido", tema=["estatística", "replicação"],
         achado="Replicando 452 anomalias de ações, cerca de 65% não passam no teste básico de significância e cerca de 82% não passam um limiar mais exigente; mesmo as que passam têm magnitude bem menor que a divulgada.",
         limitacoes="Ações; mostra o quanto a literatura publicada superestima efeitos, não que cripto seja igual."),
    dict(id="S20", titulo="A Taxonomy of Anomalies and their Trading Costs", autores="Novy-Marx, R.; Velikov, M.", ano="2014 (NBER Working Paper 20721; publicação em periódico NÃO VERIFICADA)", veiculo="NBER Working Paper",
         link="https://doi.org/10.3386/w20721", leitura=RA + "; texto integral NÃO lido", tema=["custos", "gestão de risco"],
         achado="Depois dos custos de negociação, a maioria das anomalias de alto giro deixa de render com significância, enquanto as de giro unilateral mensal abaixo de 50% frequentemente seguem rendendo, sobretudo com uma faixa de tolerância entre comprar e manter.",
         limitacoes="Ações americanas com preços de custo estimados; cripto tem estrutura de custo diferente (taxa percentual fixa)."),
    dict(id="S21", titulo="Trading Is Hazardous to Your Wealth: The Common Stock Investment Performance of Individual Investors", autores="Barber, B. M.; Odean, T.", ano=2000, veiculo="The Journal of Finance",
         link="https://doi.org/10.1111/0022-1082.00226", leitura=RA + " (resumo completo lido); texto integral NÃO lido", tema=["comportamento", "custos"],
         achado="Entre 66.465 domicílios de uma corretora (1991-1996), os que mais operaram tiveram retorno anual muito menor que o do mercado; o excesso de confiança explica o alto giro e o mau desempenho.",
         limitacoes="Investidores individuais em ações em 1991-1996; não é prova sobre o sistema do projeto."),
    dict(id="S22", titulo="Investor attention and cryptocurrency: Evidence from the Bitcoin market", autores="Zhu, P.; Zhang, X.; Wu, Y.; Zheng, H.; Zhang, Y.", ano=2021, veiculo="PLoS ONE",
         link="https://doi.org/10.1371/journal.pone.0246331", leitura=RA + " (começo do resumo); texto integral NÃO lido", tema=["comportamento", "sentimento"],
         achado="Mostra relação (causalidade de Granger) entre atenção do investidor e retorno e volatilidade realizada do Bitcoin, com efeitos lineares e não lineares e previsão fora da amostra.",
         limitacoes="Só o início do resumo lido; causalidade de Granger não é causalidade econômica; força da previsão fora da amostra NÃO VERIFICADA."),
    dict(id="S23", titulo="Building Diversified Portfolios that Outperform Out of Sample", autores="López de Prado, M. M.", ano=2016, veiculo="The Journal of Portfolio Management",
         link="https://doi.org/10.3905/jpm.2016.42.4.059", leitura=RA + "; texto integral NÃO lido", tema=["correlação", "gestão de risco"],
         achado="Propõe a paridade de risco hierárquica, que usa só a estrutura de correlação para montar carteira sem inverter a matriz de covariância, e relata menor variância fora da amostra em simulações.",
         limitacoes="Simulações de Monte Carlo do próprio autor; com 2 ativos (BTC e ETH) a ferramenta é desnecessária."),
    dict(id="S24", titulo="Crypto carry", autores="Schmeling, M.; Schrimpf, A.; Todorov, K.", ano=2023, veiculo="BIS Working Paper 1087", link="https://www.bis.org/publ/work1087.htm",
         leitura="página do BIS aberta (resumo)", tema=["derivativos", "fora de escopo"],
         achado="O carry de futuros de cripto é grande e variável, e prevê quedas de preço; é guiado por demanda alavancada de varejo e escassez de capital de arbitragem.",
         limitacoes="Futuros de BTC e ETH, não spot; não discute perpétuos; fora do escopo do Spot Testnet (sem venda a descoberto)."),
    dict(id="S25", titulo="Tabela pública de taxas de negociação (spot) da Binance", autores="Binance (documentação oficial)", ano="lida em 21/12/2026", veiculo="página oficial", link="https://www.binance.com/en/fee/schedule",
         leitura="página aberta; taxa-base lida", tema=["custos", "documentação oficial"],
         achado="A taxa-base de spot é 0,100% para ordens passivas e agressivas, e 0,075% quando paga em BNB, ou seja, a premissa de 0,10% por lado do simulador coincide com a base pública.",
         limitacoes="Depende do nível do usuário; página pode mudar; o deslizamento e o spread NÃO constam nela."),
    dict(id="S26", titulo="Spot Test Network: informações gerais", autores="Binance (documentação oficial para desenvolvedores)", ano="lida em 21/12/2026", veiculo="página oficial",
         link="https://developers.binance.com/docs/binance-spot-api-docs/testnet/general-info", leitura="página aberta", tema=["documentação oficial", "execução"],
         achado="O testnet é separado da produção, com saldos virtuais que não saem de lá, limites e filtros em geral iguais aos da produção e reinício aproximadamente mensal sem aviso; a página não diz se os preços são simulados.",
         limitacoes="A fidelidade do livro de ofertas do testnet à produção NÃO consta; custo de execução medido no testnet não pode ser tratado como real."),
    dict(id="S27", titulo="Cryptocurrency market microstructure: a systematic literature review", autores="de Almeida, J. M.; Gonçalves, T. C.", ano=2023, veiculo="Annals of Operations Research",
         link="https://doi.org/10.1007/s10479-023-05627-5", leitura=RA + "; resumo descreve apenas método e escopo (138 artigos); conclusões NÃO lidas", tema=["microestrutura"],
         achado="Revisão sistemática de 138 artigos de microestrutura de cripto, usada aqui apenas como mapa de que o tema existe; as conclusões específicas não foram lidas.",
         limitacoes="Sem conteúdo quantitativo lido: não sustenta nenhuma hipótese sozinho."),
]

DESCARTADAS = [
    ("Conteúdo de traders, vídeos, blogs, fóruns, newsletters de sinais, backtests sem código e material comercial", "Popularidade e resultados divulgados não contam como prova; não reproduzíveis."),
    ("Tzouvanas, Kizys e Tsend-Ayush (2019), Economics Letters, momentum de curto prazo em cripto", "Registro localizado (doi 10.1016/j.econlet.2019.108728), mas o resumo não foi recuperado: achado NÃO VERIFICADO; não usado."),
    ("Makarov e Schoar (2020), Journal of Financial Economics, arbitragem em mercados cripto", "Registro localizado (doi 10.1016/j.jfineco.2019.07.001); resumo não recuperado: achado NÃO VERIFICADO; não usado."),
    ("Gerritsen et al. (2019, Finance Research Letters) e Wen et al. (2022, NAJEF) sobre regras técnicas e momento/reversão intradiária em cripto", "Registros localizados; resumos não recuperados; NÃO VERIFICADO; não usados."),
    ("Han (2026), 'Are Cryptocurrency Factors Investable?' (SSRN)", "Registro localizado; resumo não recuperado: relevante para investibilidade, mas NÃO LIDO; só citado como pista."),
    ("Kelly (1956), Thorp, Brock-Lakonishok-LeBaron (1992), Kyle (1985), Roll (1984), Corsi (2009, HAR), Kahneman-Tversky (1979)", "Clássicos que NÃO abri nesta rodada: não citados como verificados."),
    ("Resultados acadêmicos em ações usados como prova em cripto", "Transferem-se como hipóteses, nunca como prova (S09, S12, S13, S14, S20, S21 estão nessa categoria)."),
]

H = []
def hip(id, titulo, fontes, variavel, estatistica, aceitacao, abandono, dados, custo, agentes, nota=""):
    H.append(dict(id=id, titulo=titulo, fontes=fontes, variavel=variavel, estatistica=estatistica, aceitacao=aceitacao, abandono=abandono, dados=dados, custo_de_transacao=custo, agentes=agentes, nota=nota))

COMUM_DADOS = "velas de 1 h e diárias de BTCUSDT/ETHUSDT; só posteriores a 2026-12-15 para confirmação (exploração em dados antigos é rotulada exploratória)"
hip("K01", "Momentum de série temporal em BTC/ETH líquido de custo", ["S01", "S02", "S04"], "sinal = sinal do retorno acumulado de L dias; resposta = retorno do dia seguinte (execução na abertura)",
    "diferença de média do retorno seguinte entre sinal positivo e negativo, bootstrap em blocos, erro-padrão robusto à autocorrelação; retorno líquido da estratégia long/caixa contra caixa e comprar-e-manter",
    "líquido > 0 com IC95% inferior > 0, Sharpe deflacionado (N declarado) > 0,95, Holm < 0,05, positivo a custo 0,25% por lado, ≥ 100 operações e ≥ 180 dias",
    "IC95% superior < 0 após ≥ 50 operações, ou líquido < caixa em dois blocos de 90 dias seguidos", COMUM_DADOS, "0,15% por lado (taxa [S25] verificada; deslizamento NÃO verificado); giro baixo é condição para a hipótese fazer sentido [S20]",
    ["TREND", "EINSTEIN", "CHRONOS", "NEURAL", "STRATEGIST"], "L fixo (um único valor) declarado antes da execução; é a base de H-B do pré-registro.")
hip("K02", "Regras técnicas não superam o acaso quando se corrige a seleção entre regras", ["S06", "S07", "S15"], "universo de regras declarado de antemão (famílias e grades fixas, contagem N); resposta = retorno líquido de cada regra",
    "teste Reality Check ou SPA sobre o universo inteiro; Sharpe deflacionado do melhor com N = tamanho do universo", "p ajustado < 0,05 E DSR > 0,95 do melhor; caso contrário o resultado é o acaso",
    "se p ajustado ≥ 0,05 o universo inteiro é abandonado como fonte de sinal (resultado esperado)", COMUM_DADOS, "custo completo incluído na resposta; sem custo o teste não vale",
    ["VISION", "LEVELS", "EINSTEIN", "CHRONOS", "AUDITOR"], "Não se amplia o universo depois de ver resultado.")
hip("K03", "Padrões de price action carregam informação condicional além do incondicional", ["S08"], "indicador binário de padrão (definição matemática fixa, ex.: rompimento de máxima de N velas, fundo duplo por critério de kernel); resposta = retorno nas próximas h velas",
    "diferença entre a distribuição condicional e incondicional (Kolmogorov-Smirnov ou diferença de médias por bootstrap em blocos); número de padrões declarado", "diferença líquida de custo > custo de ida e volta de 0,30% E p ajustado (Holm) < 0,05",
    "diferença bruta < 0,30% ou p ajustado ≥ 0,05 para todos os padrões declarados", COMUM_DADOS, "informação condicional bruta de um décimo de ponto percentual não paga 0,30%: o limite de aceitação é líquido",
    ["VISION", "LEVELS", "EINSTEIN"], "Padrão 'visual' sem definição matemática é descartado.")
hip("K04", "BTC/ETH não exibem reversão à média explorável em horizonte horário/diário", ["S09", "S05"], "razão de variância VR(q) de retornos de 1 h e 1 dia para q = 2, 4, 8, 16 (conjunto fixo)",
    "estatística de Lo-MacKinlay com erro robusto a heterocedasticidade; se VR < 1 significativo, regra de reversão com entrada em desvio fixo; resposta líquida", "VR < 1 com p ajustado < 0,05 E retorno líquido da reversão > 0 com IC95% inferior > 0",
    "VR consistente com 1 (ou > 1, momentum) em ambos os ativos: abandonar reversão", COMUM_DADOS, "reversão tem giro alto: o bruto precisa superar 0,30% por ciclo",
    ["TREND", "NEURAL", "MULTIVERSE", "EINSTEIN"], "A literatura aponta momentum diário nas maiores moedas [S05]: a hipótese-nula é a mais provável.")
hip("K05", "Desequilíbrio do livro (OFI) prevê o retorno de curtíssimo prazo em BTC/ETH", ["S10"], "OFI nos melhores preços em janelas de 10 s a 1 min; resposta = variação do preço médio no próximo intervalo",
    "regressão linear do retorno sobre OFI normalizado por profundidade, erros robustos; R² fora da amostra", "R² fora da amostra > 0 e inclinação estável entre blocos, E ganho esperado por ordem > meio spread + taxa",
    "ganho esperado < custo de uma ordem agressiva (0,10% de taxa mais meio spread): abandonar como sinal e usar só como alerta de liquidez", "livro de ofertas de produção prospectivo (não existe histórico local); NÃO VERIFICADA a disponibilidade pública de histórico",
    "efeito de segundos a minutos é muito menor que 0,10% de taxa por lado: quase certamente não executável por ordens agressivas", ["FLOW", "VOLUME", "SENTINEL"], "Uso mais plausível: filtro de execução, não alfa.")
hip("K06", "Toxicidade do fluxo (VPIN) antecede volatilidade, o que permite abster-se", ["S11"], "VPIN em baldes de volume fixo; resposta = volatilidade realizada (não a direção) nas próximas horas",
    "correlação de ordem entre VPIN e volatilidade futura, teste fora da amostra com divisão temporal", "correlação de ordem > 0 com IC95% inferior > 0 em 2 de 2 ativos, usada para reduzir exposição (não para prever direção)",
    "correlação indistinguível de zero: abandonar", "negócios individuais classificados em compra/venda; só prospectivo", "efeito sobre custo: redução de exposição não gera taxa; mede-se perda evitada", ["FLOW", "SENTINEL", "GUARDIAN"], "Resultado seria útil para a inteligência de 'não operar'.")
hip("K07", "O custo de execução cresce com a iliquidez medida e com o tamanho da ordem", ["S12", "S27", "S26"], "ILLIQ diário = média de |retorno| / volume em dinheiro; custo medido de uma ordem de US$ 470 contra o livro",
    "correlação de ordem entre ILLIQ do dia e custo medido; IC95% do deslizamento", "limite superior IC95% do deslizamento ≤ 0,05% (premissa do simulador) para BTC e ETH", "se > 0,05%, o simulador é otimista e o diagnóstico de prejuízo deve ser refeito com o custo medido",
    "livro público prospectivo (somente leitura); o testnet não serve para custo real [S26]", "é a própria medição do custo", ["VOLUME", "EXECUTOR", "SHIELD", "SENTINEL"], "É a HF-3 de TRES_HIPOTESES_FINANCEIRAS.md.")
hip("K08", "Dimensionamento por volatilidade melhora risco/retorno frente a exposição fixa de mesma média", ["S13", "S14"], "peso = meta de volatilidade / volatilidade EWMA, com banda de rebalanceamento",
    "diferença de Sharpe líquido e de queda máxima contra exposição fixa com mesma média; bootstrap em blocos", "queda máxima menor E diferença de Sharpe com IC95% inferior > 0 (esperado INCONCLUSIVO por tamanho de amostra)",
    "queda máxima maior que a do controle ou giro excessivo: abandonar", COMUM_DADOS, "giro limitado por banda de 25%; custo 0,15% por lado", ["CAPITAL", "GUARDIAN", "SHIELD", "MULTIVERSE"], "É a HF-2.")
hip("K09", "Qualquer Sharpe reportado deve ser deflacionado pelo número de tentativas", ["S15"], "Sharpe observado, T, assimetria, curtose, N de tentativas",
    "DSR = Φ((SR − SR0)√(T−1)/√(1 − γ3·SR + (γ4−1)/4·SR²)), com SR0 do Sharpe máximo esperado em N tentativas", "DSR > 0,95 para aprovar", "DSR ≤ 0,5: tratar como acaso",
    "só séries de retorno líquido da estratégia", "sempre líquido", ["EINSTEIN", "CHRONOS", "AUDITOR", "CHALLENGER", "SUPERVISOR"], "Implementação de referência local: research/homologacao/amostra_minima.py.")
hip("K10", "Probabilidade de sobreajuste (PBO) da seleção de configurações do laboratório", ["S16", "S17"], "matriz de retornos líquidos de todas as configurações testadas (mesmo período)",
    "validação cruzada combinatoriamente simétrica; PBO = fração de partições em que a melhor no treino fica abaixo da mediana fora dele", "PBO < 0,2 para considerar seleção confiável (limiar de planejamento NÃO fixado pela fonte)",
    "PBO ≥ 0,5: a seleção não tem valor", "retornos líquidos de todas as variantes já testadas (≈ 130 anteriores); só se aplica a conjuntos com várias variantes comparáveis", "sempre líquido",
    ["CHRONOS", "EINSTEIN", "AUDITOR"], "Para uma estratégia única e fixa não se aplica.")
hip("K11", "Limiar de significância deve subir com o número de testes (t > 3)", ["S18", "S19"], "estatística t de cada teste declarado e N total de testes do laboratório",
    "ajuste de Holm ou Bonferroni; t mínimo de planejamento 3,0", "t ajustado supera o limiar e passa também em dados novos", "t < 2 ou queda fora da amostra: abandonar", "todos os testes registrados", "líquido",
    ["EINSTEIN", "AUDITOR", "CHALLENGER", "SUPERVISOR", "MAGNUS"], "Calibra a régua de evidência dos agentes executivos: efeitos publicados são em geral menores [S19].")
hip("K12", "Operar só compensa se o ganho esperado supera o custo (inteligência de 'não operar')", ["S20", "S21", "S25"], "razão = ganho bruto esperado da operação / custo de ida e volta (0,30%)",
    "comparar com caixa; diferença pareada líquida de operar versus abster-se; controle aleatório", "operar > caixa líquido com IC95% inferior > 0", "operar ≤ caixa: a decisão correta é permanecer em caixa", COMUM_DADOS,
    "taxa 0,10% por lado verificada [S25]; deslizamento NÃO verificado", ["SHIELD", "CHRONOS", "STRATEGIST", "EXECUTOR", "MAGNUS"], "É a base de HF-1.")
hip("K13", "Atenção/sentimento prevê retorno, mas não deve ser tratado como previsão antes de teste", ["S02", "S22"], "índice de atenção (buscas ou sentimento; fonte declarada), resposta = retorno nas próximas 1 a 7 dias",
    "correlação de ordem defasada, teste fora da amostra, Holm", "correlação de ordem ≠ 0 com IC95% excluindo 0 em dados novos E ganho líquido > custo", "indistinguível de 0: sentimento permanece contexto, nunca sinal", COMUM_DADOS + "; série de atenção/sentimento (fonte NÃO VERIFICADA)",
    "líquido de 0,30% por ciclo", ["PULSE", "ORACLE", "MACRO"], "Fonte de dados de atenção precisa ser pública e gratuita; NÃO VERIFICADA aqui.")
hip("K14", "Correlação BTC-ETH alta anula o ganho de diversificação com 2 ativos", ["S23"], "correlação móvel de retornos diários BTC-ETH; queda máxima da carteira equiponderada vs. cada ativo",
    "correlação de Pearson e de ordem em janelas de 30 e 90 dias; diferença de queda máxima", "correlação média ≥ 0,8 com queda máxima da carteira dentro de 10% da de cada ativo sozinho: tratar os 2 como uma única aposta de risco",
    "correlação média < 0,5 e queda máxima menor que a de cada ativo sozinho: diversificação tem valor", COMUM_DADOS, "rebalanceamento só com banda; custo 0,15% por lado", ["CAPITAL", "MULTIVERSE", "GUARDIAN"], "Teste descritivo; não gera retorno por si.")
hip("K15", "Preços do testnet seguem os de produção com defasagem e erro pequenos", ["S26"], "diferença relativa entre fechamento de 1 min do testnet e da produção; defasagem",
    "mediana e percentil 99 do erro absoluto relativo", "mediana < 0,02% e percentil 99 < 0,10%", "erro maior: resultados de testnet não são transferíveis; conclusões de lucro ficam ressalvadas", "leitura pública de ambos os endpoints, sem chave de escrita (prospectivo)",
    "n/a (qualidade de dado)", ["ATLAS", "SENTINEL", "EXECUTOR", "AUDITOR"], "Resolve a ressalva [S26] sobre fidelidade do simulador.")

COBERTURA_LACUNA = {
    "LEVIATHAN": "Nenhuma fonte verificada sobre dados on-chain nesta rodada: lacuna declarada (NÃO VERIFICADO). Antes de usar, procurar fonte pública e reprodutível.",
    "MACRO": "Nenhuma fonte verificada sobre indicadores macro e cripto nesta rodada: lacuna declarada (NÃO VERIFICADO).",
    "ORACLE": "Só o conceito de atenção (K13); a separação entre fato e especulação em notícias não tem fonte verificada: lacuna.",
    "ATLAS": "Qualidade de dados: nenhuma fonte acadêmica; K15 é uma checagem de fidelidade, não conhecimento.",
}


def montar() -> dict:
    por_agente = {a: [] for a in AGENTES}
    for h in H:
        for a in h["agentes"]:
            por_agente[a].append(h["id"])
    ids = {f["id"] for f in FONTES}
    for h in H:
        assert set(h["fontes"]) <= ids, h["id"]
        assert set(h["agentes"]) <= set(AGENTES), h["id"]
    return {"gerado_em": "2026-12-21", "aviso": "Biblioteca de conhecimento. Nada aqui é prova de rentabilidade. Fontes abertas em 21/12/2026; o que não foi aberto está marcado NÃO VERIFICADO.",
            "fontes": FONTES, "hipoteses": H, "fontes_descartadas": [{"item": a, "motivo": b} for a, b in DESCARTADAS],
            "agentes": {a: {"hipoteses": ids_, "lacuna": COBERTURA_LACUNA.get(a)} for a, ids_ in por_agente.items()}}


def md(d: dict) -> str:
    L = ["# Biblioteca de conhecimento financeiro (laboratório; somente simulação)", "",
         "> Nada aqui comprova rentabilidade. Fontes públicas e gratuitas abertas em 21/12/2026; **só consta como verificado o que foi de fato aberto** (campo *Leitura*). O que não foi aberto está **NÃO VERIFICADO**. Achados parafraseados. Popularidade e resultados divulgados por traders **não contam como prova**. Resultados de ações são tratados como *hipótese* para cripto, nunca como prova.",
         "> Gerado por `research/homologacao/gerar_biblioteca.py`; dados em `dados/biblioteca_conhecimento.json`. Pesquisa = 21/12/2026; dados financeiros ≥ 2026-12-16 não foram lidos.", "",
         "## 1. Conclusão em poucas linhas", "",
         "* A evidência acadêmica **a favor de seguir tendência** vem de futuros diversificados em horizontes de meses [S01, S04] e de momentum em cripto em horizontes de semanas [S02]; **nenhuma fonte lida sustenta regra de 1 h em BTC/ETH líquida de 0,30% de custo**.",
         "* A evidência **sobre o rigor estatístico** é a mais sólida e a mais útil agora: tentativas múltiplas inflam resultados [S15, S16, S18, S19]; é preciso deflacionar e declarar N.",
         "* **Custos** são o fator dominante no diagnóstico do projeto; a taxa-base de 0,10% por lado confere com a tabela pública da Binance [S25]; o deslizamento não consta em fonte alguma lida.",
         "* **Lacunas:** on-chain (LEVIATHAN), macro (MACRO), notícias (ORACLE) e dados de qualidade (ATLAS) ficaram sem fonte verificada.", "",
         "## 2. Fontes", "", "| Id | Título e autores (ano) | Veículo e link | Leitura (o que foi aberto) | Achado (parafraseado) | Limitações |", "|---|---|---|---|---|---|"]
    for f in d["fontes"]:
        L.append(f"| {f['id']} | **{f['titulo']}**; {f['autores']} ({f['ano']}) | {f['veiculo']}; <{f['link']}> | {f['leitura']} | {f['achado']} | {f['limitacoes']} |")
    L += ["", "## 3. Hipóteses matematicamente testáveis derivadas", "",
          "Regras comuns: custo-base 0,15% por lado (taxa 0,10% verificada [S25]; deslizamento 0,05% NÃO verificado) com sensibilidade 0,25%; execução na abertura da vela seguinte; confirmação só com dados posteriores a 2026-12-15; reprovação por padrão; N de testes declarado; Holm.", ""]
    for h in d["hipoteses"]:
        L += [f"### {h['id']}: {h['titulo']}", f"* **Fontes:** {', '.join(h['fontes'])}", f"* **Variável:** {h['variavel']}", f"* **Estatística:** {h['estatistica']}",
              f"* **Aceitação:** {h['aceitacao']}", f"* **Abandono:** {h['abandono']}", f"* **Dados:** {h['dados']}", f"* **Custo de transação:** {h['custo_de_transacao']}",
              f"* **Agentes que devem usar:** {', '.join(h['agentes'])}"] + ([f"* **Nota:** {h['nota']}"] if h["nota"] else []) + [""]
    L += ["## 4. Quais agentes devem usar cada conhecimento", "", "| Agente | Hipóteses/conhecimentos | Lacuna |", "|---|---|---|"]
    for a, v in d["agentes"].items():
        L.append(f"| {a} | {', '.join(v['hipoteses']) or '(nenhum verificado)'} | {v['lacuna'] or ''} |")
    L += ["", "## 5. Fontes descartadas ou não usadas, e por quê", "", "| Item | Motivo |", "|---|---|"]
    L += [f"| {x['item']} | {x['motivo']} |" for x in d["fontes_descartadas"]]
    L += ["", "## 6. NÃO VERIFICADO (resumo)", "",
          "Texto integral de quase todas as fontes (só S15 e S16 foram lidos em PDF, S10, S24, S25 e S26 em página; as demais, só o resumo); resultado empírico de S07; volume e ano de publicação de S02 e S16; deslizamento real da Binance; spread de BTC/ETH; histórico público de livro de ofertas spot; evidência cripto sobre dimensionamento por volatilidade; fontes para on-chain, macro e notícias.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    d = montar()
    JS.parent.mkdir(parents=True, exist_ok=True)
    JS.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    MD.write_text(md(d), encoding="utf-8")
    print("fontes", len(d["fontes"]), "hipoteses", len(d["hipoteses"]))
