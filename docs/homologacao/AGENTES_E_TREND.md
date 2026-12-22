# Agentes e contrafactual do TREND

> Somente simulação. Todo achado deste histórico é **EXPLORATÓRIO** (períodos já examinados em fases anteriores; sem hipótese pré-registrada; uma única trajetória). Sem rede, sem chamada paga, dados só até 2026-12-15, conjunto reservado intocado, nenhum código de produção, experimento congelado ou motor de risco alterado. Nenhum agente foi excluído: este documento só **classifica**.
> Arquivos: `research/homologacao/operacao/ag_classificacao.json` (classificação), `ag_ablacao_reduzida.py/.json` (reexecução), `ag_trend_contrafactual.py/.json` (contrafactual), `tests/test_ag_classificacao.py`.

## 1. Classificação dos 24 agentes

Regra: só evidência existente e reexecutável; ausência de evidência **não** é inutilidade. Uma classe principal por agente; as ressalvas e todos os arquivos de evidência de cada um estão no JSON. Definições das 7 classes: ver `categorias` no JSON.

| # | Agente | Classe | Evidência-chave (arquivo na ficha JSON) |
|---|---|---|---|
| 1 | ATLAS | **SEM EVIDÊNCIA SUFICIENTE** | retirar: 0 de 2.928 decisões diferentes (regras e produção simulada); sinal fixo WAIT em 64/64 reuniões; a trava por lacuna é do SENTINEL |
| 2 | ORACLE | **EXPERIMENTAL** | sem fonte de notícias com horário verificável integrada; 0 diferenças em dado sintético; desconectado sem IA; 32 de 92 falhas por cota na produção (24-M) |
| 3 | PULSE | **EXPERIMENTAL** | sem fonte; substituto testado (Fear & Greed) sem poder preditivo (Holm 0,986); objetou em 72/72 reuniões sem mudar decisão (24-I) |
| 4 | LEVIATHAN | **EXPERIMENTAL** | sem fonte: status sem_dados na auditoria de execução; on-chain gratuito não melhorou previsão (Fase 06.2) |
| 5 | MACRO | **EXPERIMENTAL** | sem fonte: status sem_dados; 0 diferenças em dado sintético |
| 6 | VISION | **EXPERIMENTAL** | acerto 50%, retorno seguindo o sinal ~0 (Holm 1,0); ablação do conselho diário real +4,0 pp (Holm 1,0): sem significância; 0 de 2.928 decisões |
| 7 | TREND | **ESSENCIAL PARA OPERAÇÃO** | retirar: 649 decisões diferentes e zero compras; sem valor financeiro: 429 operações, -743,51 USDT (-7,44%), bruto -135,58 antes de custos de 608; contrafactual sem saída do TREND no mesmo motor: ver AGENTES_E_TREND.md §3 |
| 8 | VOLUME | **ESSENCIAL PARA OPERAÇÃO** | regras: retirar muda 110 decisões, +4 compras, -0,25 pp no curto (reexecutado) e -1,28 pp no longo; produção com IA: 0 decisões (sem trava de código); fase062: sem ele +594/+440 USDT (sinal oposto); controle aleatório não concluído |
| 9 | FLOW | **EXPERIMENTAL** | sem livro histórico: impossível medir; sem_dados na auditoria de execução |
| 10 | LEVELS | **EXPERIMENTAL** | emite sinal em 4% das análises; menor p de Holm (0,113); ablação do conselho diário +4,9 pp (Holm 1,0); 0 de 2.928 decisões |
| 11 | EINSTEIN | **EXPERIMENTAL** | não emite sinal direcional; fase063: rótulo de regime não separa retornos (p 0,42 a 0,995); ablação +0,2 pp sem significância; 0 de 2.928 decisões |
| 12 | CHRONOS | **SEM EVIDÊNCIA SUFICIENTE** | mesma regra do TREND, dentro da amostra; efeito não se repetiu no período independente (Holm 0,926); 0 de 2.928 decisões |
| 13 | MULTIVERSE | **REDUNDÂNCIA DEMONSTRADA** | concorda com o sinal do retorno dos últimos 499 candles em 99-100% (fase062); correlação de postos -0,95 a -0,975 com o retorno da janela, informação além do momento pequena (R² 0,006 a 0,015) (fase063); habilidade de Brier -0,066 (24-M); 0 de 2.928 decisões; maior consumo de CPU (82,55 ms, ~70% do ciclo de 117,8 ms) |
| 14 | NEURAL | **EXPERIMENTAL** | habilidade de Brier -0,047 (24-M); modelos de ML da Fase 06.2 não superaram a regra simples; declarado sem autoridade; 0 de 2.928 decisões; 2º maior CPU (28,47 ms) |
| 15 | GUARDIAN | **REDUNDÂNCIA DEMONSTRADA** | retirar: 0 de 2.928 decisões; sem ele e com queda de 15% injetada, o motor de risco vetou 60/60 compras |
| 16 | CAPITAL | **REDUNDÂNCIA DEMONSTRADA** | retirar: 0 de 2.928 decisões; limites de exposição já estão em src/palacio/risk/engine.py:111-114; 60/60 vetos sem ele na queda injetada |
| 17 | SHIELD | **UTILIDADE COGNITIVA DEMONSTRADA** | bateria de código: interpretação de posição Comprovada (AV); NÃO foi exercitado na ablação (carteira sem posição); stop e alvo reais são executados pelo broker, não pelo agente |
| 18 | SENTINEL | **ESSENCIAL PARA SEGURANÇA** | lacuna injetada: 0/60 compras com ele, 60/60 sem ele; dados íntegros: 0 diferenças; é a única trava contra lacuna nas velas |
| 19 | SUPERVISOR | **SEM EVIDÊNCIA SUFICIENTE** | 0 diferenças sem IA; com MAGNUS falso nada depende dele; M9: voto+supervisor vs voto +0,6 pp, IC95 [-0,6; +1,8] pp, p=1,0 |
| 20 | CHALLENGER | **ESSENCIAL PARA OPERAÇÃO** | retirar: nenhuma compra (649 diferenças em regras, 537 na produção simulada); falha fechada; julgamento da IA não medido; núcleo de 6 módulos tomou as mesmas 31.440 decisões sem ele |
| 21 | STRATEGIST | **SEM EVIDÊNCIA SUFICIENTE** | 0 diferenças; efeito real não medido |
| 22 | MAGNUS | **ESSENCIAL PARA OPERAÇÃO** | retirar: nenhuma compra (537 diferenças na produção simulada); 0 de 14 decisões do conselho diferiram das regras (24-M) e 0 de 64 reuniões (fase 23); núcleo dispensa |
| 23 | EXECUTOR | **ESSENCIAL PARA OPERAÇÃO** | 0 diferenças: quem executa é o broker; a função de execução e reconciliação é essencial e no núcleo é o módulo 5 |
| 24 | AUDITOR | **ESSENCIAL PARA OPERAÇÃO** | 0 diferenças: a trilha íntegra é do Store, não dele; fase064: relata quais agentes não contribuíram; a função é essencial e no núcleo é o módulo 6 |

Contagem: EXPERIMENTAL 9, ESSENCIAL PARA OPERAÇÃO 6, SEM EVIDÊNCIA SUFICIENTE 4, REDUNDÂNCIA DEMONSTRADA 3, UTILIDADE COGNITIVA DEMONSTRADA 1, ESSENCIAL PARA SEGURANÇA 1, **CONTRIBUIÇÃO FINANCEIRA DEMONSTRADA 0**.

Observações de leitura:
- "Essencial para operação" descreve posição no caminho de decisão/execução/registro, **não valor**. CHALLENGER e MAGNUS só são essenciais na arquitetura de 24 agentes (retirá-los impede toda compra, falha fechada); o núcleo de 6 módulos tomou as mesmas 31.440 decisões sem eles (`docs/fase-24l/RELATORIO_24L.md`).
- GUARDIAN e CAPITAL são "redundância demonstrada" **só quanto à decisão**: o motor de risco (`src/palacio/risk/engine.py`) vetou 60/60 compras sem eles. Seus relatórios continuam alimentando painel e conselho.
- SHIELD é a única "utilidade cognitiva demonstrada", com a ressalva de bateria cuja verdade foi fixada pelo autor; não foi exercitado na ablação (carteira sem posição). Os 6 agentes de IA (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS) têm medida só em laboratório de itens gravados (M9/M10: acerto individual 87% a 94%, conselho completo 98,2% contra determinístico 93,9%, p de McNemar 0,0156, 165 itens, modelo único, 1 repetição): é utilidade do **conjunto**, não atribuível a um agente nem convertida em efeito sobre decisões (0 decisões mudadas pela IA em 104+64 reuniões).
- Classes "experimental" incluem os que dependem de fonte não integrada (ORACLE, PULSE, LEVIATHAN, MACRO, FLOW: `sem_dados`/`desconectado` em `research/fase064/auditoria_agentes.json`).

## 2. Respostas

**Reexecução (barata, determinística, sem rede)**: `ag_ablacao_reduzida.py` reexecuta, com `ablacao_agentes.py` congelado só importado, o cenário `regras_24j` no período curto (2026-10-12 a 2026-12-12, 2.928 ciclos, BTC+ETH), retirando 13 agentes e deixando MULTIVERSE, NEURAL e CHRONOS fora de todas as rodadas (como no período longo da 24-X; não mudaram decisão). **Resultado idêntico ao `RESULTADO_AGENTES.json`** em todos os 13: base -1,937% (32 compras); TREND, CHALLENGER e MAGNUS 649 decisões diferentes e 0 compras; VOLUME 110 diferentes, 36 compras, -0,25 pp; SENTINEL, GUARDIAN, CAPITAL, SHIELD, ATLAS, SUPERVISOR, STRATEGIST, EXECUTOR e AUDITOR 0 diferentes. As reexecuções que exigem o período longo (21 meses, ~1 h por rodada) e as de falhas injetadas **não** foram refeitas: valem os números de `RESULTADO_AGENTES.json`.

1. **Quantos influenciam decisões?** 4 de 24 mudam alguma decisão quando retirados no modo de regras: TREND, VOLUME, CHALLENGER, MAGNUS. Na produção com IA, por código, são TREND, SENTINEL (veta compra com lacuna: 0/60 compras com ele, 60/60 sem ele), CHALLENGER e MAGNUS; VOLUME só trava no modo de regras (desligado na produção). Os outros 19 não mudaram nenhuma das 2.928 decisões (curto) nem das 31.440 (21 meses, 24 agentes ≡ núcleo de 6 módulos).
2. **Quantos alteram resultados?** Mecanicamente 4 (os mesmos). TREND, CHALLENGER e MAGNUS alteram o resultado apenas por impedir toda compra (0 compras, 0%): não é valor. VOLUME mudou -0,25 pp (curto) e -1,28 pp (longo, 24-X), com controle aleatório não concluído e sinal oposto na fase062 (2018-2021). **Nenhum tem efeito favorável demonstrado.**
3. **Quantos consomem recurso sem contribuição mensurável?** 19 de 24 (os sem decisão diferente). Com custo material medido: MULTIVERSE (82,55 ms, 66% do trabalho por ciclo) e NEURAL (28,47 ms) somam 89% do tempo de trabalho dos agentes (`tempo_agentes.json`, mercado falso, 3 ciclos); ORACLE e PULSE somam mais 7,5 ms e chamadas de IA; SUPERVISOR e STRATEGIST só custam IA. Custo de IA estimado em 21 meses: US$ 164,96 (24 agentes, 4.399 avaliações) contra US$ 0,27 (núcleo), com 227,8 contra 1,7 ms por ciclo (`research/fase24/comparacao_24j/COMPARACAO_24J.json`). Custo por agente isolado de IA é NÃO VERIFICADO.
4. **Configuração mais simples de manter**: o núcleo de 6 módulos (mercado, oportunidade, risco, carteira, execução, auditoria; `src/palacio/nucleo`), que usa só TREND, VOLUME e SENTINEL como agentes de decisão (6 relatórios por ciclo contra 24; 0 diferenças em 31.440 ciclos). Está fora da produção e é experimental.
5. **Melhor resultado líquido comparável**: por agente, **NÃO CALCULÁVEL** (24 agentes e núcleo decidiram igual em 31.440 ciclos: sem variância, sem contribuição marginal). Por configuração, 24 agentes ≡ núcleo: -743,51 USDT, -7,44% em 429 operações (custos 607,93; bruto -135,58). Nenhuma configuração avaliada superou o caixa (0%). A variante exploratória "sem saída do TREND" (§3) deu -3,51%, ainda abaixo do caixa.

### Configuração mínima experimental proposta (sem alterar código)

Indispensáveis para **segurança**: SENTINEL (integridade dos dados), mais as peças que **não são agentes** e nunca foram removíveis: motor de risco (`risk/engine.py`: limites, circuit breaker, stop 3%/alvo 6%), corretora simulada com reconciliação e a trilha encadeada do Store.
Indispensáveis para **operação** no núcleo: TREND (única fonte de entradas) e VOLUME (objeção no modo de regras; valor financeiro não demonstrado e conflitante), mais as funções de execução e auditoria (módulos 5 e 6, que substituem EXECUTOR e AUDITOR).
Manter só como painel/observação (sem poder de decisão): ATLAS (qualidade dos dados no dossiê), GUARDIAN, CAPITAL, SHIELD (relatórios), e os agentes de IA apenas se a Fase de IA for retomada; MAGNUS e CHALLENGER só se a arquitetura de 24 agentes for mantida. Candidatos a **desligar em experimento isolado** (não excluídos): MULTIVERSE e NEURAL (89% do CPU), CHRONOS (mesma regra do TREND). Qualquer desligamento exige experimento próprio e autorização do fundador.

## 3. Contrafactual do TREND

### 3.1 É possível reconstruir o sistema completo? Sim, para o núcleo de 6 módulos
O que existe e foi verificado:
- Candles de 1 h de BTC e ETH, 2025-01-01 a 2026-12-15 (CSV fora do repositório; mesmo formato de `comparar.py baixar`).
- `research/fase24/comparacao_24j/comparar.py` + `src/palacio/nucleo`: simulador que reexecuta o **ciclo completo** a partir de candles (cotação no fechamento, motor de risco, corretora simulada com taxa 0,10% + derrapagem 0,05%, stop 3%, alvo 6%, caixa inicial 10.000, BTC e ETH na mesma carteira, circuit breaker, deduplicação por episódio de alta). A base reexecutada **reproduz exatamente** a 24-J: 429 operações, -743,51 USDT, taxas 405,29, derrapagem 202,64, bruto -135,58, 349 saídas pelo TREND, 34 alvos, 46 stops (`ag_trend_contrafactual.json`; o script falha se não bater).
- `OPERACOES_24K.json` grava as 429 operações (entrada, saída, preços de referência, custos, motivo, duração), mas **só do caminho real**: não grava o que o TREND diria depois de uma saída por stop/alvo nem o sinal contrafactual. Por isso a remoção retrospectiva das 349 operações **não foi feita**: ela manteria entradas que, sem a saída do TREND, não ocorreriam (posição aberta bloqueia nova compra, caixa e circuit breaker mudam).
- `RELATORIO_TREND_V3.md`, `motor_v3.py` e `sombra_v3.py` (Lab V3) são **outra** estratégia (diários, 8 pares, sem stop/alvo, ponderação por alvo): não servem para este contrafactual (sombra só conta a partir de 2027-01-04).

### 3.2 Experimento executado
`ag_trend_contrafactual.py` roda o mesmo ciclo em duas variantes, mesmos dados, custos e capital; a única mudança é que o CLOSE gerado por "TREND virou baixa" vira HOLD (as **entradas** do TREND, stop, alvo, limites de risco, tamanho da posição e circuit breaker ficam intactos; o invólucro vive só no processo do script, sem alterar `src/`).

| Métrica (BTC+ETH, 01/03/2025 a 15/12/2026) | Base (entrada e saída TREND) | Sem saída do TREND |
|---|---|---|
| Operações fechadas / ordens | 429 / 858 | 218 / 436 |
| Líquido realizado (USDT) | -743,51 | -351,50 |
| Retorno sobre 10.000 | -7,44% | -3,51% |
| Bruto antes de custos | -135,58 | -35,55 |
| Custos (taxas + derrapagem) | 607,93 | 315,95 |
| Ganhadoras | 131 (30,5%) | 72 (33,0%) |
| Queda máxima horária | -8,18% | -6,34% |
| Duração mediana | 22 h | 49 h |
| Saídas: TREND / alvo / stop | 349 / 34 / 46 | 0 / 72 / 146 |
| Líquido por tipo de saída | TREND -975,76; alvo +1.052,59; stop -820,33 | alvo +2.282,37; stop -2.633,87 |
| Posições abertas no fim | nenhuma | nenhuma |
| Referência: caixa / comprar e manter | 0% / BTC -47,16%, ETH -37,67% | idem |

Oportunidades que mudam: sem a saída do TREND há 437 sinais de compra (contra 845), porque a posição fica aberta mais tempo e bloqueia novas entradas (218 compras executadas; 219 recusadas ou suprimidas contra 416 na base); as reentradas no mesmo episódio de alta caem na regra de deduplicação (218 "ordem duplicada" contra 392).

**IC por bloco (exploratório)**: diferença (sem saída menos base) no retorno total = **+4,2 pontos percentuais**, IC95 por bootstrap em blocos móveis de 14 dias sobre as diferenças diárias de retorno = **[-1,1; +11,05] pp** (654 dias, 5.000 reamostras, semente 20261222); 48,3% dos dias com diferença positiva. O intervalo inclui zero: **sem diferença demonstrada**. Por trimestre (retorno base / sem saída, %): 2025T1 -0,24/-0,70; T2 -1,60/+0,74; T3 +0,36/+1,75; T4 -2,71/-1,42; 2026T1 +0,01/-1,81; T2 -1,55/-1,42; T3 +0,25/+3,36; T4 -2,15/-3,93. A variante ganha em 5 de 8 trimestres e perde em 3, inclusive no mais recente.

**Leitura**: a saída do TREND é a maior fonte de custo (607,93 de custos em 858 ordens contra 315,95 em 436) e de perda líquida (-975,76 em 349 saídas), mas sem ela o sistema só troca perda por saída por stop; o bruto continua negativo e o retorno continua abaixo do caixa. **Não há evidência de que a saída do TREND destrua ou crie valor**: o resultado de 4,2 pp está dentro do ruído de uma única trajetória. Não foi buscada nenhuma outra variante nem parâmetro.

### 3.3 Limitações exatas
1. A variante é do **núcleo de 6 módulos**, não do pipeline de 24 agentes (227,8 ms por ciclo, ~2 h por rodada). A equivalência de decisões foi comprovada para a base (31.440 ciclos); para a variante é **suposta** (a saída por regra do pipeline de 24 também é a do TREND), **NÃO VERIFICADA**.
2. Stop e alvo avaliados no fechamento da vela de 1 h (sem dados intra-hora); a ordem real de toque não é conhecida.
3. Sem limite de tempo de posição: algumas posições duram muito mais (duração mediana 49 h) e ficam expostas a gaps; fim da amostra sem posição aberta, então não há ajuste de liquidação.
4. Uma só trajetória, 2 ativos, período já examinado, mercado em queda (comprar e manter -47% e -38%); IC por blocos não corrige a dependência entre variantes (trajetórias diferentes). Nenhuma generalização.
5. Derrapagem fixa (0,05%) e sem impacto de ordem; custos reais NÃO VERIFICADOS.

### 3.4 Instrumentação futura mínima (a gravar por posição; não implementada)
Para permitir um contrafactual **pareado** (mesma entrada, saída alternativa) sem reexecutar tudo, gravar em cada posição, a cada ciclo horário enquanto aberta: `posicao_id`, `ciclo` (vela), `preco_fechamento`, `sinal_trend` (BUY/SELL/WAIT, SMA10, SMA30, ADX), `trend_pediria_saida` (bool) e `preco_contrafactual_de_saida` (preço de fechamento no primeiro ciclo em que pediria), `motivo_contrafactual`, `nivel_stop`, `nivel_alvo`, `mfe_pct`, `mae_pct` até o momento, `custos_acumulados` e, ao fechar, `motivo_real`, `preco_real`, `duracao_h`, e por posição o `resultado_liquido_se_saisse_pelo_trend` (calculado com os mesmos custos) mesmo quando a saída real foi por stop ou alvo. Registrar também o candidato bloqueado: `entrada_bloqueada_por_posicao_aberta` com preço e hora, para estimar quais oportunidades existiriam com outra duração. Campos novos, em tabela própria; nenhum código de produção foi alterado nesta tarefa.

## 4. Não verificado
- Contribuição marginal por agente (sem variância): **NÃO CALCULÁVEL**.
- Valor dos 6 agentes de IA sobre decisões e resultado: exige chamada paga; NÃO VERIFICADO.
- Ablação dos 24 no período longo e falhas injetadas: não refeitas; valem os números do `RESULTADO_AGENTES.json`.
- Contrafactual do TREND no pipeline completo de 24 agentes: NÃO VERIFICADO.
- Dado prospectivo de qualquer agente: inexistente.
