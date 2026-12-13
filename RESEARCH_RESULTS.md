# RESEARCH_RESULTS — Síntese da Pesquisa Internacional

**Projeto:** Palácio Quant AI — Palácio Digital / Isaac Ariel (GitHub: zaacariel222)
**Programa:** QUANT RESEARCH LAB — FASE 05
**Data da consulta:** 13/12/2026
**Documento-base:** `MARKET_RESEARCH.md` (neste mesmo diretório, 10 projetos detalhados)
**Âmbito:** somente leitura web (`browser.search` / `browser.open`). Nenhum código externo foi executado, nenhum serviço foi contratado, nenhum dinheiro real foi usado.
**Destino:** staging em `~/workspace/quant-research-lab/` — NÃO fazer push a partir daqui sem decisão do orquestrador. Branch `muse/quant-research-lab` criada em 13/12/2026 a partir de `main b1ca974` (FASE 05).

> **Leitura obrigatória antes de usar este documento:** nenhum resultado aqui é uma promessa de rentabilidade. "Comprovado" significa apenas que o procedimento é repetível e/ou foi reproduzido por terceiros nas condições declaradas. "Divulgado" significa que o número foi publicado pelos autores ou por terceiros, sem que a reprodução independente tenha sido encontrada até 13/12/2026. Um número divulgado, mesmo que verdadeiro na sua janela, não prova que a estratégia funcione noutra janela, noutro regime ou com custos reais.

## 1. Pergunta da pesquisa

O que 10 projetos internacionais de referência fazem de facto — arquitetura, aprendizagem, multiagentes, matemática, memória, validação, risco — e o que disso é **comprovado vs. apenas divulgado**, para decidir o que o Palácio Quant AI (24 agentes, Python/FastAPI, simulação Binance, Quant Arena com 10.000 USDT virtual) deve aproveitar, adaptar ou rejeitar?

Os 10 projetos: TradingAgents, FinRL, Freqtrade, Hummingbot, TensorTrade, Microsoft Qlib, QuantConnect LEAN, NautilusTrader, Jesse, AI Hedge Fund.

## 2. Método e limites desta síntese

- **Fontes:** GitHub, documentação oficial, arXiv e revisões independentes datadas, consultadas em 13/12/2026 (lista completa em `MARKET_RESEARCH.md` § Fontes). URLs abaixo são as mesmas, copiadas verbatim dos resultados de pesquisa.
- **O que foi feito:** leitura e comparação. **O que não foi feito:** executar código, correr backtests, replicar Tabelas, verificar licenças no ficheiro `LICENSE` de cada commit pinado, nem testar plugins comerciais. Por isso, várias afirmações de licença/versão são marcadas "segundo revisão / confirmar no commit pinado".
- **Viés das fontes:** revisões independentes de 2026 (ex.: `python.financial`, `backtestscore.com`, `fincodelabs.com`, `stockmarketstack.com`) são úteis para limitações e licenças, mas são fontes secundárias. Quando a fonte primária e a secundária divergem, a primária prevalece e a divergência é assinalada.
- **Datas são fotografias:** versões citadas (ex.: TradingAgents v0.7.0, Freqtrade 2026.8, Qlib v0.9.7/v0.9.8, NautilusTrader 1.231.0 / 2.0.0rc, Jesse 3.7.0, AI Hedge Fund v2.7.2) são de 13/12/2026. Verificar antes de adotar.

## 3. Resultado geral em uma frase

**Nenhum dos 10 projetos prova rentabilidade futura; os que têm valor comprovado provam outra coisa — desenho de arquitetura, higiene de backtest, pipeline de investigação ou correção de software — e é isso que o Palácio deve copiar, não os números de retorno divulgados.**

## 4. Comprovado vs. apenas divulgado — quadro de evidência

Escala usada nesta síntese:
- **A — Procedimento reproduzível + reprodução independente encontrada:** código + dados + procedimento públicos e já repetidos por terceiros.
- **B — Procedimento reproduzível, sem reprodução independente encontrada:** é possível repetir, mas ninguém (encontrado até 13/12/2026) publicou a repetição.
- **C — Apenas divulgado:** número ou afirmação publicada, sem procedimento completo para repetir, ou com procedimento incompleto.
- **D — Não verificado:** procurado e não confirmado nas fontes consultadas.

| Projeto | Afirmação / resultado | Grau | Porquê |
|---|---|---|---|
| TradingAgents | Tabela 1: AAPL CR 26,62%, SR 8,21; GOOGL 24,36%, SR 6,39; AMZN 23,21%, SR 5,60 (01/01–29/03/2024) | **C** | Janela de 3 meses, 3 tickers, 1 regime; próprios autores sinalizam Sharpe inflacionado por poucos pullbacks; sem custos/slippage na Tabela; código que produziu a Tabela 1 nunca foi publicado (pré-registração de replicação, dez/2026). Não é evidência de alfa estável. |
| TradingAgents | Arquitetura debate + memória BM25 + relatórios estruturados | **B** | Repositório público, pipeline LangGraph documentado, memória em `trading_memory.md` descrita. Reproduzir a *decisão* exige mesmo modelo/temperatura/dados e é não-determinístico. |
| FinRL | Tutorial 2026: 5 agentes DRL treinados 2014–2025, backtest 01/01–20/03/2026 vs. média-variância/DJIA | **B** | Procedimento em 3 scripts, público. Números exatos dependem de sementes/dados; não citados aqui como resultado. |
| FinRL | Resultados antigos sem universo point-in-time | **C** | Viés de sobrevivência (Dow atual aplicado ao passado) só corrigido em out/2026. Relidos com cautela. |
| Freqtrade | Backtest/dry-run com fills no open da próxima vela, slippage zero, lookahead-analysis | **B** | Procedimento repetível, pressupostos publicados. O modelo de execução é otimista por desenho — é comprovado como *procedimento*, não como *rentabilidade*. |
| Freqtrade | "Freqtrade lucra X%" | **C/D** | Não existe número oficial. Qualquer retorno é da estratégia do autor. |
| Hummingbot | Avellaneda–Stoikov, Controller/Executor, backtest V2 | **B** | Desenho e componentes documentados e repetíveis. Sem retorno validado publicado. |
| Hummingbot | Estratégias oficiais lucrativas | **D** | Não verificado qualquer retorno/Sharpe oficial validado. |
| TensorTrade | PPO BTC/USD: 0% comissão +$239; 0,1% comissão −$650 | **C** | Tabela do README sem período, sementes, nº de corridas, Sharpe/drawdown. O ponto comprovado é o inverso: **com custos realistas, o resultado desaparece**. É uma demonstração, não uma prova. |
| Qlib | LightGBM + Alpha158 / CSI300: IC 0,0464, Rank IC 0,0486, excesso 10,6% após custos, IR 1,19, MDD −10,0% | **A** | Workflow oficial `qrun` + YAML, reproduzido por terceiros em 05/09/2026 com artefactos em disco. Números modestos e credíveis (IC ~0,05). Não é promessa — é benchmark. |
| Qlib | IC ~0,04–0,06 é "melhor que aleatório, longe de instantaneamente lucrativo" | **A/B** | Consistente entre tutoriais e reprodução independente. |
| Qlib em crypto | LGBModel em 15 criptos: IC −0,052, ICIR −0,197 | **B** | Estudo com Qlib 0.9.7, metodologia descrita. Mostra que transferência ações→crypto não é automática. |
| LEAN | Mesmo código em backtest e live; framework 5 modelos; modelos de fill/slippage | **B** | Motor público, documentado, usado há uma década. Não publica estratégia lucrativa — publica o motor. |
| NautilusTrader | Backtest nanossegundo, RiskEngine pré-trade, tipos de precisão fixa | **B** | Procedimento repetível, limites documentados (fills otimistas, liquidação off por predefinição). |
| NautilusTrader | v2 RC pronto para live com capital real | **D / Não** | Mantenedores dizem explicitamente para não usar RC em live com capital real. |
| Jesse | Monte Carlo 1.000 cenários + Rule Significance Testing com p-values | **B** | Ferramentas públicas no núcleo MIT; procedimento repetível. Depende da qualidade das velas importadas. |
| Jesse | Backtest Research API não rejeita NaN / colunas trocadas | **B** | Verificado por teste independente (nov/2026). É um limite comprovado do *procedimento*, não um número de retorno. |
| AI Hedge Fund | "LLM nunca toca na trade; hard gates" | **B (princípio) / D (implementação)** | Princípio documentado em README/VISION. Não verificado, nas fontes consultadas, que todos os gates estejam implementados na versão pinada — verificar no código. |
| AI Hedge Fund | Retorno/Sharpe oficial validado | **D** | Não verificado. PoC educacional; README V1 diz que simula, não negoceia. Popularidade (64.530 estrelas em 07/11/2026) não é evidência. |

**Conclusão do quadro:** só o Qlib tem um resultado de investigação com grau A nesta síntese — e é um IC de 0,05, não um retorno espetacular. Os Sharpe 5–8 do TradingAgents são grau C. O resultado mais instrutivo é o do TensorTrade: um agente que "funciona" com comissão zero e perde com comissão realista. Isso é o padrão a evitar no Palácio.

## 5. O que foi comprovado (o Palácio pode confiar e usar)

### 5.1 Desenhos de arquitetura — comprovados como engenharia, não como alfa

1. **Debate adversarial com rondas fixas + funil hierárquico (TradingAgents).** Comprovado que o pipeline corre, que os relatórios estruturados reduzem diálogo livre e que a memória BM25 pode ser injetada no decisor. Não comprovado que o debate melhore o retorno fora da amostra — isso tem de ser testado no Palácio, com baseline sem debate, no mesmo universo/datas/custos.
2. **Signal comum [−1,+1] + tese escrita (AI Hedge Fund).** Comprovado como interface: permite misturar LLMs e modelos quant, auditar cada decisão e comparar agentes. Não comprovado que personas de investidores melhorem a previsão.
3. **Decomposição em 5 modelos (LEAN).** Universe → Alpha (Insights) → Portfolio Construction → Execution → Risk Management. Comprovado como esqueleto reutilizável há uma década, em C# e Python. É o esqueleto recomendado para organizar os 24 agentes do Palácio.
4. **Controller / Executor (Hummingbot V2).** Comprovado que separar "decidir" de "gerir ciclo de vida da ordem" permite backtest, tuning e reutilização. Aplicável a qualquer estratégia do Palácio.
5. **Ambiente Gym componível (FinRL / TensorTrade).** ActionScheme / RewardScheme / FeaturePipeline separados. Comprovado que permite comparar algoritmos no mesmo ambiente. Aplicável ao treino de agentes RL do Palácio, se houver.
6. **Kernel + MessageBus + tipos de precisão fixa (NautilusTrader).** Comprovado que thread única, timestamps duplos e tipos `Price/Quantity/Money` reduzem classes inteiras de bugs. Aplicável como padrão de correção, mesmo sem adotar Rust.

### 5.2 Higiene de validação — comprovada como método

- **Qlib:** `qrun`/YAML + MLflow, IC/Rank IC/ICIR, excesso vs. benchmark, Information Ratio, drawdown. Reprodução independente com IC 0,0464 / Rank IC 0,0486 / excesso 10,6% / IR 1,19 / MDD −10,0% (CSI300, LightGBM/Alpha158, 05/09/2026). É o padrão de relatório a adotar.
- **Freqtrade:** lista explícita de pressupostos, fills no open da próxima vela, `lookahead-analysis` / `recursive-analysis`. É o padrão de honestidade sobre pressupostos a adotar.
- **Jesse:** Monte Carlo + significância com p-values — a pergunta "skill ou sorte?" como procedimento, não como slogan. É o padrão de teste estatístico a adotar.
- **LEAN / NautilusTrader:** paridade backtest/live (mesmo código) e simulador de execução com modelos de fill/slippage/taxas documentados. É o padrão de execução a adotar.
- **FinRL (lição negativa comprovada):** viés de sobrevivência por universo fixo, corrigido só em out/2026. Prova que mesmo projetos maduros cometem o erro — e que o Palácio precisa de universo point-in-time desde o dia 1.

### 5.3 Princípios de risco — comprovados como regra

- **"LLM nunca toca na trade" (AI Hedge Fund).** LLM forma visão e narra; código determinístico dimensiona, valida e executa; hard gates que nenhum agente pode anular. É a regra arquitetural nº 1 recomendada para o Palácio.
- **RiskEngine pré-trade (NautilusTrader) + RiskManagementModel (LEAN).** Validação de cada ordem (quantidade, notional, saldo, rate limit) e circuit breakers de drawdown/concentração. É risco codificado, não discursivo.
- **Custos destroem alfa aparente (TensorTrade).** Comprovado na tabela do README: o mesmo agente passa de +$239 (0% comissão) para −$650 (0,1% comissão). Qualquer validação do Palácio sem custos Binance reais é inválida.

## 6. O que foi apenas divulgado (não usar como evidência)

1. **Sharpe 5,60–8,21 e CR 23–27% do TradingAgents.** Divulgado numa janela de 3 meses, num rally de tech, sem custos, sem significância, com código da Tabela 1 nunca publicado. Os próprios autores sinalizam inflação. **Não citar como meta, benchmark ou prova.**
2. **Retornos/Sharpe antigos do FinRL.** Divulgados sem universo point-in-time e sem custos realistas. Relidos após a correção de out/2026.
3. **Qualquer "lucro com Freqtrade / Hummingbot / Jesse / NautilusTrader / LEAN".** Não existe número oficial. São retornos de estratégias de terceiros, não dos projetos.
4. **Números do README do TensorTrade como "resultado".** Sem período, sementes ou métricas completas. O único uso legítimo é como demonstração do efeito de custos.
5. **Personas de investidores do AI Hedge Fund como alfa.** Divulgado como ideia, não validado como previsão. Popularidade (estrelas/forks) não é evidência.
6. **Preços do plugin Jesse (Basic $899 / Pro $999 / Enterprise $1.599, fontes secundárias set/2026) e custos de dados do AI Hedge Fund ($20 a $2.000/mês).** Divulgados por revisões secundárias; **verificar no site oficial antes de qualquer decisão comercial**. Não contratar sem aprovação.
7. **Versões "mais recentes" citadas por revisões de out–nov/2026** (ex.: TradingAgents v0.7.0 com modelos GPT-6, Hummingbot v2.17.0, Qlib v0.9.8). Divulgadas por revisões; confirmar no repositório pinado.

## 7. Aplicabilidade ao Palácio Quant AI

### 7.1 Aplicável diretamente (adotar o desenho)

| Ideia | Fonte | Aplicação no Palácio (24 agentes, FastAPI, Binance, simulação) |
|---|---|---|
| Debate bull/bear + risco triplo, rondas fixas, relatórios estruturados | TradingAgents | Mapear os 24 agentes para papéis; testar debate vs. sem debate no mesmo universo/datas/custos |
| Memória BM25 por agente + reflexão sobre retorno realizado vs. benchmark | TradingAgents | Ledger de decisões + reflexão textual; BM25 (não embeddings) como primeira versão — simples e auditável |
| LLM nunca toca na trade; hard gates determinísticos | AI Hedge Fund | Regra arquitetural obrigatória; RiskEngine separado dos agentes |
| Signal [−1,+1] + tese escrita como interface comum | AI Hedge Fund | Unificar agentes LLM e quant; cada decisão guarda tese + Signal + estado |
| Pipeline ML: fatores → modelo → IC → backtest → relatório (`qrun`/YAML, MLflow) | Qlib | Pipeline de investigação; Alpha158 como inspiração (validar IC por ativo/regime em crypto, não copiar cegamente) |
| Framework 5 modelos (Universo → Alpha → Carteira → Execução → Risco) | LEAN | Esqueleto do sistema; cada agente encaixa num dos 5 modelos |
| Controller / Executor separados | Hummingbot | Separar decisão de gestão de ordem; permitir backtest e tuning |
| Ambiente Gym componível; comparar vários DRL no mesmo ambiente, várias sementes | FinRL / TensorTrade | Se houver RL: mesmo ambiente/dados, PPO/SAC/TD3/A2C/DDPG, várias sementes, baselines simples |
| Higiene de backtest: pressupostos explícitos, look-ahead analysis, fills no open seguinte | Freqtrade | Publicar pressupostos no repo; comando próprio de deteção de look-ahead |
| Monte Carlo + significância (p-values) | Jesse | Pergunta "skill ou sorte?" em cada backtest; 1.000 cenários |
| Correção de software: precisão fixa, timestamps duplos, thread única, Cache, Parquet | NautilusTrader | Tipos de dinheiro sem float; `ts_event`/`ts_init`; catálogo Parquet para replay |
| RiskEngine pré-trade + circuit breakers | NautilusTrader / LEAN | Validar cada ordem simulada; kill-switch testado |

### 7.2 Aplicável com adaptação profunda (não copiar tal qual)

- **Qlib Alpha158 / modelos de ações:** calibrados para ações (CSI300). Em crypto/Binance, validar IC por ativo/regime; um estudo obteve IC negativo em 15 criptos. Não transferir sem teste.
- **Avellaneda–Stoikov / market-making (Hummingbot):** só se o Palácio criar um módulo de market-making com livro de ordens, latência e taxas. Não é estratégia predefinida para decisão direcional.
- **RL puro (FinRL/TensorTrade):** só com custos realistas, várias sementes, walk-forward e comparação com baselines simples. RL que só lucra com comissão zero é um alerta.
- **RD-Agent (LLM sobre Qlib):** camada de investigação separada da Microsoft; não é o núcleo do Qlib. Avaliar separadamente, se for caso disso, sem confundir com o Qlib.

### 7.3 Não se aplica (rejeitar como base)

- **Freqtrade (GPL-3.0) ou Jesse (plugin live fechado) como base de código do Palácio.** Freqtrade é copyleft forte — distribuir produto com ele obriga a publicar fonte. Jesse live/paper é plugin fechado pago. Usar como referência de higiene, não como fundação.
- **Reescrever em C# (LEAN) ou Rust (NautilusTrader).** O desenho aplica-se em Python/FastAPI; a reescrita não se justifica nesta fase.
- **Personas de investidores como prova de alfa.** Não se aplica a crypto; aplica-se a interface Signal + tese.
- **Backtest de 3 meses / Sharpe > 5 como meta.** Não é um objetivo; é um sinal de janela curta/regime.
- **NautilusTrader v2 RC para capital real.** Mantenedores desaconselham. E capital real não está autorizado nesta fase, em qualquer caso.

## 8. Limitações desta pesquisa (o que não foi verificado)

1. **Licenças não foram verificadas no ficheiro `LICENSE` de cada commit pinado.** As licenças acima (Apache-2.0, MIT, GPL-3.0, LGPL-3.0) são as indicadas por GitHub/revisões consultadas em 13/12/2026. Antes de incorporar qualquer código, ler o `LICENSE` do commit exato e, para GPL/LGPL/plugin comercial, obter revisão jurídica.
2. **Versões mudam rápido.** TradingAgents, Hummingbot, NautilusTrader, Jesse e AI Hedge Fund tiveram releases em set–nov/2026. Os números de versão/estrelas são fotografias de 13/12/2026.
3. **Nenhuma replicação foi executada.** Não foi corrido nenhum backtest, nenhum código, nenhuma Tabela foi reproduzida. As classificações A/B/C/D são sobre a *evidência publicada*, não sobre execução própria.
4. **Custos de LLM/dados não foram medidos.** TradingAgents (11 chamadas/dia/ativo) e AI Hedge Fund (dados + LLM) têm custos que não foram orçamentados aqui. Orçamentar antes de qualquer corrida em larga escala.
5. **Dados Binance do Palácio não foram validados aqui.** A qualidade point-in-time, gaps, delistados e funding de perpétuos são riscos próprios do Palácio, não cobertos por esta pesquisa.
6. **Aspetos regulatórios não foram avaliados.** Licença de código não é autorização regulatória para gerir dinheiro de terceiros, dar aconselhamento de investimento ou operar como fundo. Isso exige análise jurídica/regulatória separada.
7. **Fontes secundárias podem conter erros.** Revisões independentes foram usadas para licenças, limitações e preços; quando possível, a fonte primária deve ser confirmada.

## 9. Próximos passos de pesquisa (ordenados)

### Imediato (antes de qualquer decisão de arquitetura)
1. **Pinar versões e ler `LICENSE`:** para cada projeto que o Palácio venha a referenciar, registar commit/versão e ler o `LICENSE` (e, no caso do Jesse, os termos do plugin live; no caso do NautilusTrader, a diferença LGPL-or-later vs. only).
2. **Definir o checklist de validação do Palácio** (ver `MARKET_RESEARCH.md` §12.4): versão pinada, dados pinados, fronteira temporal, custos reais Binance, várias sementes, baselines, métricas completas, ledger auditável, RiskEngine testado, sem promessa de rentabilidade.
3. **Orçamentar LLM/dados:** custo por decisão TradingAgents-style (11 chamadas/dia/ativo) vs. orçamento da Quant Arena (simulação, 10.000 USDT virtual — o custo é de API, não de capital).

### Curto prazo (investigação)
4. **Teste A/B do debate:** no mesmo universo Binance / mesmas datas / mesmos custos, comparar (a) agentes sem debate vs. (b) debate bull/bear com rondas fixas. Métrica primária: IC / excesso vs. benchmark fora da amostra, não retorno bruto. Registar se o debate melhora ou só aumenta custo/latência.
5. **Teste da memória BM25:** implementar memória por agente (BM25 + reflexão) e testar se decisões com memória superam decisões sem memória fora da amostra. Se não superarem, a memória é custo, não valor.
6. **Validação Qlib-style em crypto:** calcular IC/Rank IC de fatores Alpha158-like em universo Binance, por ativo/regime. Se IC ~0 ou negativo, não usar esses fatores como base.
7. **Simulador de execução:** implementar fills no open da próxima vela, slippage, spread, comissão Binance, funding e liquidação — e validar o simulador contra dry-run (sem dinheiro real). Publicar a lista de pressupostos, como o Freqtrade.
8. **Monte Carlo + significância:** para cada backtest do Palácio, correr 1.000 cenários Monte Carlo e reportar p-value (Jesse-style). Um backtest sem p-value é uma anedota.

### Médio prazo (decisão)
9. **Decisão jurídica sobre licenças:** MIT/Apache (adotar livremente, com aviso) vs. GPL/LGPL/plugin comercial (não incorporar sem revisão). Registar a decisão por escrito.
10. **Decisão sobre RL:** só avançar com DRL (FinRL/TensorTrade-style) se baselines simples forem batidos com custos realistas, várias sementes e walk-forward. Caso contrário, manter regras + ML supervisionado + LLM como visões.
11. **Revisão da V2 do AI Hedge Fund e do FinRL-X:** quando houver versão estável documentada, reavaliar se o `run_cycle` único (backtest/paper/live) e o FinRL-X (Apache-2.0, `bt`, pesos) mudam alguma recomendação. Não reavaliar por rumor — só por release/documentação.

### O que não fazer a seguir
- Não copiar Sharpe/retornos divulgados como metas.
- Não comprar plugin live (Jesse), dados pagos ou serviços Pro (NautilusTrader) sem aprovação e sem decisão comercial.
- Não correr backtests longos com LLM sem orçamento.
- Não usar dinheiro real. A Quant Arena é virtual (10.000 USDT) e é aí que a validação acontece.

## 10. Três lições mais relevantes para o Palácio Quant AI

1. **Copie o desenho, não os números.** O valor comprovado dos 10 projetos está na arquitetura (debate, Signal comum, framework em 5 modelos, Controller/Executor, pipeline Qlib, RiskEngine), na higiene de backtest (pressupostos explícitos, look-ahead, Monte Carlo) e na correção de software (precisão fixa, timestamps, paridade backtest/live). Os números de retorno divulgados — sobretudo Sharpe 5–8 em 3 meses — são artefactos de janela/regime, não metas.
2. **"LLM nunca toca na trade" é a regra que separa um laboratório de um acidente.** TradingAgents debate, AI Hedge Fund agrega visões, mas em ambos o risco tem de ser código determinístico com hard gates. No Palácio, nenhum dos 24 agentes pode anular o RiskEngine; cada decisão tem de ter tese, Signal e ledger auditável — e o simulador tem de modelar custos reais, porque é aí que o alfa aparente morre (TensorTrade: +$239 com comissão zero, −$650 com 0,1%).
3. **Validação é o produto.** Qlib (IC 0,05 reproduzido), Freqtrade (look-ahead analysis), Jesse (Monte Carlo com p-value) e LEAN/Nautilus (mesmo código em backtest/live) provam que a validação pode ser repetível e honesta — e que um IC modesto mas reproduzível vale mais que um Sharpe espetacular mas irreproduzível. O Palácio deve publicar os seus pressupostos, exigir walk-forward, várias sementes, baselines e p-values, e reportar a distribuição — não só a melhor corrida — antes de tirar qualquer conclusão.

## Fontes

Consultadas em 13/12/2026. Lista completa e detalhada em `MARKET_RESEARCH.md` § Fontes. Principais fontes primárias:

- TradingAgents — https://github.com/TauricResearch/TradingAgents ; https://arxiv.org/abs/2412.20138
- FinRL — https://github.com/AI4Finance-Foundation/FinRL
- Freqtrade — https://github.com/freqtrade/freqtrade ; https://www.freqtrade.io
- Hummingbot — https://github.com/hummingbot/hummingbot/blob/HEAD/README.md
- TensorTrade — https://github.com/tensortrade-org/tensortrade
- Microsoft Qlib — https://github.com/microsoft/qlib ; https://arxiv.org/abs/2009.11189
- QuantConnect LEAN — https://github.com/QuantConnect/Lean ; https://www.lean.io/
- NautilusTrader — https://github.com/nautechsystems/nautilus_trader ; https://pypi.org/project/nautilus-trader/1.221.0/
- Jesse — https://github.com/jesse-ai/jesse
- AI Hedge Fund — https://github.com/virattt/ai-hedge-fund ; https://github.com/virattt/ai-hedge-fund/blob/main/VISION.md

Fontes secundárias / revisões independentes consultadas (ver `MARKET_RESEARCH.md` para URLs completas): diego-rodriguez.work, fossengineer.com, ai-infrastructure.net, svrn-alpha.com, bichengwang.github.io (pré-registração de replicação TradingAgents), baba9811.github.io, quantbrainai.net, stockmarketstack.com, python.financial, reviewramble.com, backtestscore.com, cryptomarkets.tools, x-cmd.com, ai-crypto.exchange, exploreai.directory, fincodelabs.com, deepwiki.com, rya-sge.github.io, hivebook.wiki, ice-ice-bear.github.io, tianpan.co, northstarcapital.ch, synopolis.com, pythonparatrading.com, opensourcedrop.com, fintechrankings.com, weltiq.ai, docs.ccxt.com, ethyaI.app, consultance.ai.

---

*Síntese de pesquisa — não é aconselhamento financeiro, de investimento ou de trading. Não promete rentabilidade. Nenhum código externo foi executado.*
