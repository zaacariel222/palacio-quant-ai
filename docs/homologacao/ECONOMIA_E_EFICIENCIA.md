# Economia e eficiência (Missão 4 + itens 4 e 7 do complemento) — 21/12/2026

Somente simulação e leitura. Nenhuma chamada paga, nenhuma credencial, nenhum dinheiro real, VPS **não consultada**, nada de produção alterado, sem holdout, sem dado de 16/12 em diante. Reprodução: `PYTHONPATH=src:tests python research/homologacao/economia/executar.py --livro <ai_calls.csv>` (grava `docs/homologacao/dados/economia.json`; sem o livro a parte de IA sai "NÃO VERIFICADO"). Código em `research/homologacao/economia/ec_*.py`; testes em `tests/test_economia.py` (10).

## RESUMO EXECUTIVO

**Custo mínimo mensal sustentável (fixo, em reais):**

| Configuração | R$/mês | Fonte e premissas |
|---|---|---|
| VPS atual (KVM 2, 2 vCPU, ~8 GB) + domínio, IA só por regras (US$ 0) | **136,75** | VPS R$ 108,99 (`docs/fase-24/AUDITORIA_24A_24B_24E.md`, `fase-24m/CUSTOS.md`; paga até 14/01/2027, sem renovação automática; preço depois: NÃO VERIFICADO) + domínio R$ 333,08/ano ÷ 12 (pago até 14/12/2027) |
| + IA no teto atual de US$ 5/mês | **161,75 a 164,25** | câmbio 5,0 a 5,5: NÃO VERIFICADO |
| + IA US$ 20 / US$ 100 | 236,75–247,25 / 636,75–686,75 | idem |
| Lovable/Supabase/outros, impostos, conversão cambial | NÃO VERIFICADO (fora da conta) | — |
| VPS de 4 GB ou 2 GB (mais barata?) | NÃO VERIFICADO (nenhum preço no repositório) | — |

Para só empatar esses custos fixos, o retorno mensal necessário (piso, antes das taxas de negociação) é **27% sobre R$ 500, 1,4% sobre R$ 10.000, 0,27% sobre R$ 50.000** (modo regras, câmbio 5,0). Nenhuma estratégia testada tem vantagem demonstrada (as três de baixa frequência estão **REPROVADAS** pelo critério pré-registrado), então **nenhum retorno é prometido**.

**Resultados centrais (todos medidos no livro de IA de produção, 15–17/12, 168 chamadas, US$ 0,596):**
- **Sonnet = 90,7% do custo de IA** (US$ 0,5405 de 0,5961) com 3 dos 6 agentes de IA (CHALLENGER 35,1%, MAGNUS 29,0%, STRATEGIST 26,6%). Os 3 Haiku somam 9,3%.
- **Custo por decisão (hora-reunião, 47 horas com chamada):** mediana US$ 0,0010; média US$ 0,0127; hora só-Haiku US$ 0,0011 (34 horas); hora com Sonnet US$ 0,0430 (13 horas, ~40x).
- **Desperdício medido:** 14 de 168 chamadas (8,3%) falharam de formato, custaram US$ 0,0741 = **12,4% do gasto**, todas em **15/12** (nenhuma depois). Não explica sozinho o dia 15/12 (US$ 0,454): o dia teve 90 chamadas contra 37 e 41 nos dois dias seguintes.
- **Cache por igualdade de entrada: taxa de acerto real NÃO VERIFICADA** (o livro não guarda a entrada nem seu hash). Limite inferior por proxy (mesma contagem de tokens de entrada que a chamada anterior do agente, ≤ 6 h): 6 de 99 chamadas avaliáveis (6,1%), US$ 0,0021 (0,35% do custo). Dado que o livro só lista chamadas que **não** acertaram o cache existente, qualquer economia seria adicional ao cache atual.
- **Achado no cache existente (mecanismo, em fixture):** a chave do cache de produção inclui a memória compartilhada, que contém `regime.pontos` (contador de reuniões acumuladas). Em 3 reuniões seguidas do pipeline com os mesmos candles (e numa 4ª com um candle a mais), **as 4 chamadas dos agentes do pipeline foram refeitas todas as vezes** (0 acertos). Se isso se repete em produção é NÃO VERIFICADO (pode saturar após 96 pontos, mas depois a mediana de ATR do mesmo bloco também muda a cada reunião). Proposta (não implementada: mudaria quando a IA é reaproveitada, logo comportamento de decisão): tirar `regime` e contadores da chave ou usar só `regime.situacao`.
- **Benefício financeiro da IA: NÃO DEMONSTRADO.** Nenhum agente de IA tem marginal comprovada (24-J: 0 decisões mudadas pela IA; 24-T sem diferença significativa). Nos orçamentos abaixo, só se mostra o que é demonstrável offline: **cobertura de horas/eventos pela IA** e **redução de chamadas redundantes**.
- **Medido localmente (máquina de desenvolvimento Windows, NÃO a VPS):** serviço com 24 agentes ≈ 97 MB de memória residente (60 MB antes de criar), +3 a 7 MB após o ciclo; reunião do pipeline sem IA mediana 0,21 a 0,37 s (p95 ≤ 0,56 s; variação entre execuções, máquina compartilhada); pico de Python alocado 4,5 MB por reunião; banco SQLite cresce ~154 KB por reunião (≈ 212 MB/mês para 2 ativos a 1 reunião/hora, extrapolação de fixture, NÃO VERIFICADA em produção).
- **VPS:** 8 GB confortável; 4 GB viável com tetos menores, **mediar na VPS antes** (NÃO VERIFICADO); 2 GB **não recomendado** (o uso documentado em 24-M, ~1,9 GB, já consome quase tudo). Detalhe na seção 5.
- **Código:** 1 melhoria segura e sem efeito sobre decisão (seção 6): CHRONOS e MULTIVERSE calculavam o mesmo backtest SMA(10/30) a cada ciclo; agora é calculado uma vez (2 a 8 ms de ~35–85 ms de cálculo puro por ciclo, ~5–10%). Suíte completa: 1667 passaram, 3 ignorados (35 min).

## 1. Auditoria de consumo de IA (A)

Fonte: livro `ai_calls` da produção, cópia local (somente leitura, fora do repositório; só agregados em `economia.json`). Janela 15/12 04:00 a 17/12 19:00 UTC; os dias 15 e 17 são parciais ou atípicos. Só PULSE, ORACLE e SUPERVISOR têm tokens de entrada/saída coerentes; para os outros só o total por chamada.

| Agente | Modelo | Chamadas (ok/inválidas) | Tokens totais | Custo US$ | % do custo | US$ por resposta válida | Entrada/saída média (tokens) |
|---|---|---|---|---|---|---|---|
| CHALLENGER | Sonnet | 16 (14/2) | 76.834 | 0,2095 | 35,1 | 0,01496 | n/d |
| MAGNUS | Sonnet | 16 (14/2) | 61.703 | 0,1726 | 29,0 | 0,01233 | n/d |
| STRATEGIST | Sonnet | 16 (14/2) | 53.932 | 0,1584 | 26,6 | 0,01131 | n/d |
| ORACLE | Haiku | 76 (73/3) | 298.739 | 0,0387 | 6,5 | 0,00053 | 3.669 / 282 |
| SUPERVISOR | Haiku | 16 (14/2) | 71.241 | 0,0096 | 1,6 | 0,00069 | 4.476 / 320 (n=7) |
| PULSE | Haiku | 28 (25/3) | 43.859 | 0,0073 | 1,2 | 0,00029 | 1.423 / 235 |

Por dia (US$): 15/12 0,454 (Sonnet 0,430; 90 chamadas, 18 horas); 16/12 0,051 (37; 14 h); 17/12 0,091 até 19:00 (41; 15 h). Média 0,199/dia ⇒ US$ 5,96/mês só como **extrapolação** de 3 dias (inclui o dia anômalo; não é previsão; o teto de política é US$ 5).

**Chamadas desnecessárias (regras pré-declaradas antes de olhar os números):** R1 entrada idêntica (proxy: mesmos tokens de entrada que a chamada anterior do agente em ≤ 6 h): 6 de 99, US$ 0,0021; R2 falha de formato: 14 de 168, US$ 0,0741 (12,4%), só em 15/12 e nos 6 agentes; R3 repetição pós-falha (ok do mesmo agente em ≤ 10 min): 0 no livro (nenhuma chamada ok do mesmo agente em ≤ 10 min após uma inválida); **R4 hora sem evento: NÃO VERIFICÁVEL** (o livro não registra o evento que motivou a chamada; o portão por evento existe: `PALACIO_IA_POR_EVENTO`, e na fixture a série plana gerou 0 chamadas contra 4 na série com evento).

**Compartilhamento de análises entre agentes (fixture, provedor falso, 0 custo):** dos 4 agentes de IA chamados no pipeline, 13–42% dos bytes de dados enviados são idênticos entre agentes (`symbol`, `has_position`, `shared_memory`, `aprendizado`, `situacoes_semelhantes`, `acertos_e_erros_recentes`): ~570 de 1.500–4.400 bytes. Os 4 agentes recebem o mesmo bloco comum mais um bloco próprio. É a base de uma economia por **cache de prefixo do provedor**, cuja viabilidade para Haiku/Sonnet nos tamanhos reais **segue NÃO VERIFICADA** (já estava assim em `fase-24t/CUSTO_REAL.md`); o ganho em tokens não pode ser calculado sem as entradas reais de produção.

**Cache inteligente (desenho):**
1. Manter a chave por igualdade (já existe: `ai_cache`, TTL 6 h, `_sem_volateis`).
2. Estabilizar a chave: remover da chave os campos que mudam a cada reunião sem mudar o sentido (`regime.pontos`, `atr_recente_pct`, `razao`; manter `regime.situacao`). *Não implementado*: altera quando uma resposta é reaproveitada.
3. Gravar `entrada_hash` no livro (uma coluna) para medir a taxa real de acerto e a repetição por agente. *Não implementado* (tocaria produção).
4. Cache compartilhado entre agentes só para o **bloco de dados comum** (prefixo), se o provedor oferecer cache de prefixo viável (NÃO VERIFICADO).
Simulação offline possível hoje: apenas o proxy acima (limite inferior 6,1% de acerto, 0,35% do custo) e o teste de mecanismo na fixture. A taxa de acerto **real** e a economia em US$ ficam NÃO VERIFICADAS até existir o hash.

**Reroteamento Sonnet para Haiku (estimativa aritmética, não proposta aprovada):** pelo preço médio por token dos Haiku do mesmo livro (US$ 0,00013 por mil tokens), os 192.469 tokens dos três agentes Sonnet custariam US$ 0,026 em vez de 0,5405 (**−95%**). Qualidade **não avaliada** (24-T não mostrou diferença, mas não provou equivalência); decisão do fundador. Ganho financeiro do uso da IA: NÃO DEMONSTRADO.

## 2. Três cenários de orçamento mensal de IA (B)

Política **pré-declarada**: evento primeiro, agente mais barato primeiro; reserva de 10% do orçamento para variância; custo unitário = custo por resposta **válida** medido no livro (inclui o desperdício de formato). Premissas: 720 h/mês, 2 ativos (inferido do livro: ORACLE chama 2 vezes por hora). A **taxa de eventos não está no livro**: três valores **ilustrativos** (5%, 10%, 25% das horas), sem afirmar qual é a real. Custo de cadência plena (todos os 6 agentes, toda hora, 2 ativos) = **US$ 57,76/mês** (Sonnet 55,60; Haiku 2,17).

Chamadas por mês e cobertura (eventos / todas as horas), taxa de eventos 10% como referência; os outros casos estão em `economia.json`:

| Agente | US$ 5 | US$ 20 | US$ 100 |
|---|---|---|---|
| PULSE (Haiku) | 144 (100% / 10%) | 1.440 (100% / 100%) | 1.440 (100% / 100%) |
| ORACLE (Haiku) | 144 (100% / 10%) | 1.440 (100% / 100%) | 1.440 (100% / 100%) |
| SUPERVISOR (Haiku) | 144 (100% / 10%) | 1.440 (100% / 100%) | 1.440 (100% / 100%) |
| STRATEGIST (Sonnet) | 144 (100% / 10%) | 1.052 (100% / 73%) | 1.440 (100% / 100%) |
| MAGNUS (Sonnet) | 144 (100% / 10%) | 144 (100% / 10%) | 1.440 (100% / 100%) |
| CHALLENGER (Sonnet) | 59 (**41%** / 4%) | 144 (100% / 10%) | 1.440 (100% / 100%) |
| Saldo não gasto | 0 | 0 | US$ 32,24 |

Sensibilidade à taxa de eventos: a US$ 5, com 5% de eventos os Haiku cobrem 100% das horas (ORACLE/PULSE) e os três Sonnet só os eventos (72 chamadas cada); com 25% de eventos, MAGNUS e CHALLENGER **ficam em 0** e STRATEGIST cobre 97% dos eventos. Isto mostra a escolha real do orçamento de US$ 5: **ou** cobertura ampla pelos Haiku **ou** Sonnet só em eventos.

| | US$ 5 | US$ 20 | US$ 100 |
|---|---|---|---|
| Cache/seleção que usaria | portão por evento; Haiku primeiro; Sonnet só em evento e só o que couber; chave estável + TTL 6 h | idem, Haiku em todas as horas; 2 Sonnet em evento; cache compartilhado do bloco comum | cadência plena; cache ainda reduz o custo, mas sobram US$ 32 |
| Cobertura de eventos pela IA | depende da taxa real de eventos: 100% a 5-10%; CHALLENGER 41% a 10%; MAGNUS/CHALLENGER 0% a 25% | 100% a 5-10%; STRATEGIST 100%, MAGNUS e CHALLENGER 100% a 10% e 100% a 25% (360 chamadas) | 100% |
| Benefício **mensurável** | só a cobertura acima e menos chamadas redundantes (R2: −12% do custo se o formato falhar como em 15/12) | idem | idem |
| **Ganho financeiro** | **NÃO DEMONSTRADO** | **NÃO DEMONSTRADO** | **NÃO DEMONSTRADO** |

Leitura: pagar mais compra **mais cobertura**, não mais retorno; sem marginal comprovada de nenhum agente de IA, os US$ 20 e US$ 100 não têm justificativa financeira demonstrada. O reroteamento de Sonnet para Haiku (seção 1) cobriria cadência plena por ≈ US$ 2,2 (Haiku) + ≈ US$ 2,3 (Sonnet-como-Haiku, estimativa de preço) no modelo acima, mas a qualidade é desconhecida.

## 3. Laboratório de custos (C)

Tudo em `economia.json -> custos`. Os dados vêm de arquivos já existentes (HF-3, `baixa_frequencia.json`, `baixa_frequencia_viabilidade.json`, diagnóstico de rentabilidade); nada foi resimulado.

**3.1 Taxas oficiais verificadas.** Binance spot, usuário regular VIP 0: **0,100% maker / 0,100% taker** (página oficial de tarifas, lida em 21/12/2026; `CUSTOS_REAIS_EXECUCAO.md`). **Desconto BNB de 0,075%: NÃO VERIFICADO** (a leitura mostrou rótulo ambíguo); por isso o cenário "baixo" de baixa frequência (taxa 0,075%) não entra nos meus 3 cenários.

**3.2 Slippage observado (HF-3).** Livro público ao vivo, 21/12 ~11:23–12:03 UTC, n = 20 por símbolo, dia calmo: mediana 0,001 bps (BTC) e 0,033 bps (ETH) para US$ 500; p95 0,054/0,10; US$ 10 mil p95 ≈ 0,6 bps; máximo observado até US$ 50 mil ≈ 1,2 bps. **Limites:** 40 minutos de um dia; sem estresse; sem latência sinal-execução; p95 de 20 amostras é indicativo.

**3.3 Slippage estimado.** Premissa do simulador 5 bps/lado (cerca de 150 vezes acima do medido para US$ 500 em ETH e 5.000 vezes em BTC: conservadora). Cenários pré-registrados de baixa frequência: 2 / 5 / 10 / 20 bps. Proxy histórico Corwin-Schultz (8,4 bps BTC, 13,8 ETH) mede volatilidade intrabarra e **superestima** o nível; serve só para o padrão relativo.

**3.4 Spread.** Medido: BTC 0,0022 bps, ETH 0,067 bps (1 tick). Já está dentro do "vs meio" do slippage observado (não somar de novo).

**3.5 Infraestrutura.** VPS R$ 108,99/mês; domínio R$ 27,76/mês; Lovable/Supabase/outros NÃO VERIFICADO; câmbio é parâmetro (5,0 e 5,5; NÃO VERIFICADO).

**3.6 IA.** Medido no livro: US$ 0,199/dia (3 dias, extrapolado US$ 5,96/mês; teto US$ 5); zero em modo regras.

**3.7 Resultado bruto e líquido.** Sistema original (429 operações, 02/03/2025 a 14/12/2026): líquido −US$ 743,51; custos US$ 607,93 (taxa 405,29 + slippage 202,64); **bruto −US$ 135,58** (capital assumido de US$ 10.000). Ou seja, sem custo nenhum o sistema original já perdia: custo menor não o torna lucrativo (conclusão HF-3 mantida). Estratégias de baixa frequência, cenário oficial 0,15%/lado (8 anos, 2019–2026, em-amostra, **REPROVADAS** no critério pré-registrado): bruto aproximado = líquido + custos (aditivo; ignora o efeito composto; não há cenário sem custos nos arquivos):

| Estratégia | Operações | Líquido US$ | Custos US$ | Bruto aprox. US$ | Custo/nocional | Custo por lado de equilíbrio histórico |
|---|---|---|---|---|---|---|
| lf1 | 219 | 462.994 | 70.180 | 533.175 | 15 bps | ≈ 114 bps |
| lf2 | 219 | 156.926 | 24.950 | 181.876 | 15 bps | ≈ 109 bps |
| lf3 | 70 | 522.198 | 43.628 | 565.827 | 15 bps | ≈ 195 bps |
| SMA (benchmark) | 58 | 183.985 | 8.933 | 192.918 | 15 bps | ≈ 324 bps |

Isto diz que, **nessa série histórica**, o bruto cobriria custos muito maiores; **não** diz que há vantagem: o critério pré-registrado reprovou as três (IC contra buy-and-hold inclui zero; Holm 0,25), e a janela é uma só.

**3.8 Cenários de custo (definidos antes de calcular) e ponto de equilíbrio por operação.** Conservador = só o verificado/medido; Intermediário = premissa oficial dos experimentos; Adverso = cenário "estresse" pré-registrado (taxa 0,15% hipotética).

| Cenário | Taxa/lado | Slippage/lado | Custo/lado | Ida e volta | Retorno bruto mínimo por operação | Custo de uma ida e volta em US$ 500 |
|---|---|---|---|---|---|---|
| Conservador | 10 bps | 1,2 bps | 11,2 bps | 22,4 bps | **0,224%** | US$ 1,12 |
| Intermediário | 10 bps | 5 bps | 15 bps | 30 bps | **0,30%** | US$ 1,50 |
| Adverso | 15 bps | 20 bps | 35 bps | 70 bps | **0,70%** | US$ 3,50 |

Por estratégia, o equilíbrio histórico da coluna acima (≈ 109 a 324 bps por lado) é a folga **em-amostra**; a decisão de operar exige o retorno mínimo por operação desta tabela **mais** vantagem estatística, que não existe.

**3.9 Retorno mensal mínimo por capital considerando custos fixos** (piso, câmbio 5,0; câmbio 5,5 e demais combinações em `economia.json`):

| IA/mês | Fixo R$ | R$ 500 | R$ 1.000 | R$ 5.000 | R$ 10.000 | R$ 50.000 |
|---|---|---|---|---|---|---|
| US$ 0 (regras) | 136,75 | 27,4% | 13,7% | 2,7% | 1,4% | 0,27% |
| US$ 5 | 161,75 | 32,4% | 16,2% | 3,2% | 1,6% | 0,32% |
| US$ 20 | 236,75 | 47,4% | 23,7% | 4,7% | 2,4% | 0,47% |
| US$ 100 | 636,75 | 127% | 63,7% | 12,7% | 6,4% | 1,3% |

Confere com `baixa_frequencia_viabilidade.json` (US$ 5 a 5,0: R$ 161,75). O retorno médio mensal histórico simulado de lf1 é 5,1% (em-amostra, não projeção).

## 4. Levantamento de eficiência e autonomia (D)

**O que já existe (não duplicado):** reinício do contêiner (`restart: unless-stopped`); concessão de escritor único no banco com expiração; ordem simulada não repetida após queda; prazo por agente no pipeline; pausa de 6 h da IA paga após 3 falhas e tetos de gasto no `gateway`; trabalhador que se encerra após 900 s sem avanço (`HUNG_AFTER`) e o Docker recria; `vigia_trabalhador` (3 reinícios/h, 6/dia); backups com repetição; cenário 24 h/7 d/30 d **simulado** em `resiliencia/soak.py` (6/6 invariantes; tempo simulado, não prova disponibilidade real); monitor de batimento de fora da VPS **preparado, não instalado** (`MONITORAMENTO.md`). Lacunas já documentadas: vigia sem destino de alerta (`PALACIO_ALERTA_WEBHOOK` vazio), nada vigia de fora, `GuardaOrcamento`/`GuardaCiclo` do soak não ligados à produção. Referências: `docs/finalizacao/AUTORRECUPERACAO.md`, `MONITORAMENTO.md`, `docs/homologacao/AUTONOMIA_24H.md`.

**Cálculo redundante identificado:**
1. CHRONOS e MULTIVERSE calculavam **o mesmo** backtest SMA(10/30) sobre os mesmos candles em todo ciclo. **Corrigido** (seção 6).
2. MULTIVERSE (10.000 simulações, semente 0) e NEURAL (regressão logística) são os dois agentes mais caros em CPU (82,6 e 28,5 ms dos ~118 ms por ciclo, `tempo_agentes.json`), ambos funções puras dos candles: agora memoizados, mas o serviço analisa **1 vez por candle fechado**, então o reaproveitamento entre ciclos só ocorre se os candles forem idênticos (não ocorre em produção normal).
3. A mesma série de candles e os mesmos indicadores servem aos 24 agentes por ativo; compartilhar indicadores entre agentes de campo (um cálculo de RSI/SMA por candle) é uma economia possível, **não medida** (o ganho de CPU esperado é pequeno: o tempo é dominado pelos dois agentes acima).
4. Cache de IA: chave instável (seção 1).

**Onde modelos locais determinísticos poderiam substituir chamadas de IA (PROPOSTA, sem implementação, sem prova de equivalência):**
- SUPERVISOR (Haiku, ~US$ 0,0007/chamada): verifica coerência e orçamento; `infra/supervisao/supervisao.py` já faz checagens por regra de integridade, orçamento e duplicidade. Substituição exigiria um teste A/B offline sobre as mesmas reuniões.
- PULSE e ORACLE (Haiku, barato): o ganho de custo é pequeno (US$ 0,046 na janela); o ganho de eliminar a dependência externa é maior que o financeiro.
- CHALLENGER/MAGNUS/STRATEGIST (Sonnet, 90,7%): não substituíveis por regra sem perder a função; a alavanca é rotear para Haiku **ou** acionar só em evento. O modelo local Ollama (qwen2.5:3b, 88–200 s por papel em 2 vCPU) não serve a ciclo curto.

**Plano de baixo consumo contínuo (proposta):** (1) IA só em evento (já existe) e orçamento por agente em vez de só global; (2) Haiku por padrão, Sonnet só em evento, com métrica de reuniões em que ele mudou a decisão (hoje: 0); (3) `entrada_hash` no livro; (4) estabilizar a chave do cache; (5) retenção de dados (≈ 212 MB/mês na fixture) e `VACUUM`/partição no banco; (6) um único processo de pesquisa por vez; (7) Prometheus opcional em VPS pequena; (8) alertas de fora da VPS (já preparado).

## 5. Dimensionamento da VPS: 2, 4 e 8 GB (ESTIMATIVA)

Base: tetos lidos de `infra/docker-compose.vps.yml` (soma **5.376 MB**: api 1024, trabalhador 1024, telegram 384, postgres 1536, redis 128, backup 256, backup-contas 256, proxy 256, prometheus 512); uso real documentado em 24-M (7,9 GB totais, ≈ 6,0 GB livres com a produção rodando, ou seja ≈ 1,9 GB em uso; **não reverificado**, VPS não consultada); medição local (≈ 97 MB por processo do serviço; 4,5 MB de pico alocado por reunião); sistema operacional e Docker ≈ 500 MB (**premissa, não medida**).

| Faixa | Tetos propostos (soma) | + SO | Cabe nos tetos? | Folga se o uso real for o documentado (1,9 GB) | Veredito |
|---|---|---|---|---|---|
| 8 GB | 5.376 MB (atual) | 5,9 GB | sim | ~6 GB | confortável; comporta IA local 3B (lenta) |
| 4 GB | 2.912 MB (api/worker 512, postgres 768, prometheus 256, telegram 256…) | 3,4 GB | sim | ~2,2 GB | **viável**, sem IA local; medir na VPS antes de migrar (NÃO VERIFICADO); disco não dimensionado |
| 2 GB | 1.728 MB (postgres 384, sem Prometheus…) | 2,2 GB | **não** | ~0,1 GB | **não recomendado**: o uso documentado ~1,9 GB já consome quase tudo; só com Prometheus removido, retenção curta e swap; risco de OOM |

IA local (qwen2.5:3b): RAM estimada de 2–3 GB (NÃO MEDIDA): inviável em 2 e 4 GB. CPU: 2 vCPU com carga média 0,06–0,09 (24-M); a medição local não representa a VPS. **Tudo que depende da VPS real (uso real por contêiner, disco, crescimento do PostgreSQL, preços das faixas menores) é NÃO VERIFICADO.**

## 6. Alteração de código (ganho seguro e trivial)

`src/palacio/orchestrator/analysts.py`: `_memo()` (dicionário com teto de 32 entradas) guarda resultados de cálculo **puro e determinístico** (backtest SMA 10/30, Monte Carlo com semente fixa, regressão logística) por (nome, intervalo, **todos os campos de todos os candles**). Candle revisado (último candle com fechamento diferente) muda a chave e recalcula. CHRONOS e MULTIVERSE passam a compartilhar um único backtest. Nenhuma saída muda: o teste vermelho→verde `test_chronos_e_multiverse_dividem_um_unico_backtest_e_resultado_nao_muda` compara os resumos dos três agentes com e sem memo e conta as execuções (`run_backtest`: 2 → 1; segunda chamada: 0 recálculo) e `test_candle_diferente_invalida_o_memo` garante a invalidação. Nenhuma proteção, limite de risco, decisão ou arquivo congelado (`risk`, `exchange`, `service.py`, `contas.py`) foi tocado. Ganho: 2 a 8 ms por ciclo (≈5–10% do cálculo puro desses três agentes; a variação reflete carga da máquina); modesto, honesto.

## 7. NÃO VERIFICADO (lista)
Taxa real de acerto do cache em produção; taxa real de eventos; qualidade do Haiku no lugar do Sonnet; desconto BNB de 0,075%; custos de Lovable/Supabase/impostos; câmbio atual; preço de VPS de 2 e 4 GB e da renovação do KVM 2 após 14/01/2027; uso real de memória/disco por contêiner na VPS; crescimento do PostgreSQL; viabilidade do cache de prefixo do provedor; slippage em estresse e latência sinal-execução; causa da diferença de gasto em 15/12 (só 12,4% explicados por formato inválido); ganho financeiro de qualquer agente de IA (**NÃO DEMONSTRADO**).

## 8. Limites desta medição
Livro de 3 dias, 168 linhas; 15/12 anômalo; extrapolações x30 rotuladas; medições de CPU/memória em Windows de desenvolvimento, fixture sintética, sem IA, sem rede; um único mercado histórico. Nenhum critério estatístico foi flexibilizado e nenhum resultado foi fabricado: tudo o que está acima vem de arquivo existente, do livro local ou de execução registrada em `economia.json`.
