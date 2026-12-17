# Fase 24-L — Complemento "Mega Brain": auditoria do cérebro central (17/12/2026)

> **Só diagnóstico.** Nada foi alterado na produção, nos testes, nas carteiras, nas credenciais ou no orçamento, e nenhuma chamada paga foi feita.
> **Fontes:** código do commit c502a0d, que tem o mesmo motor da produção 82f58e3 (`src/palacio/orchestrator`, `ai/gateway.py`, `config/`), e tabelas da produção lidas sem alteração: `audit`, `ai_calls`, `ai_calls_detalhe`, `ai_cache*`, `memory`, `predictions`, `agent_state`.
> Complementa `RELATORIO_24L.md` (infraestrutura, agentes, prejuízos e o capital de R$ 500). O que não pôde ser comprovado está marcado como **NÃO VERIFICADO**.

## M1. Arquitetura cognitiva real
| Elemento | O que existe (evidência) |
|---|---|
| Orquestrador | `orchestrator/graph.py` (grafo LangGraph) e `pipeline.py`: validar → analisar (paralelo, 6 threads, prazo único) → SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS → executar (motor de risco) → registrar. Uma reunião por hora por ativo (BTC, ETH). |
| Modelos de linguagem | Anthropic: Haiku 5.5 (ORACLE, PULSE, SUPERVISOR) e Sonnet 5.5 (CHALLENGER, STRATEGIST, MAGNUS). Sombra local Ollama qwen2.5:3b, só registro. **Os outros 18 agentes não usam IA.** |
| Prompts | `config/agents/NN_*.yaml` (`system_prompt`). Os de IA têm missão mensurável, exigem fonte e número em cada afirmação e pedem JSON estruturado validado (`schemas.py`). |
| Memória de curto prazo | o estado da reunião (`CycleState`), compartilhado entre as etapas |
| Memória de longo prazo | tabela `memory`: 160 entradas por agente determinístico, mais a `_COLETIVA` com a ata de cada reunião. Os conselheiros recebem as 3 últimas atas coletivas, os 10 últimos acertos e erros, situações semelhantes do TREND e alertas de aprendizado (`aprendizado.py`, `predictions`). |
| Compartilhamento | hierarquia fixa (`HIERARCHY`): o SUPERVISOR lê os analistas; o CHALLENGER lê SUPERVISOR e analistas; o STRATEGIST e o MAGNUS leem os superiores e os agentes de risco |
| Votação | **não existe.** Decide um único agente: o MAGNUS, ou as regras quando a IA está desligada. |
| Contestação | CHALLENGER (IA) ou objeções **calculadas** (regras da 24-J). Sem contestação válida, a entrada é bloqueada. |
| Supervisão | SUPERVISOR (IA) consolida; AUDITOR (cálculo) lista quem não contribuiu; supervisão externa da 24-K a cada 5 min |
| Determinístico | 18 agentes (indicadores, estatística, Monte Carlo, regressão logística, risco) |
| Ferramentas dos agentes | só leitura: velas e livro da Binance, notícias e RSS, Fear & Greed, taxa da rede Bitcoin, macroeconomia dos EUA, relatórios dos outros agentes. **Nenhum agente executa código, navega ou altera nada.** |
| Recuperação de falhas | agente que falha ou estoura o prazo vira relatório de "erro" e o ciclo continua; IA inválida → WAIT; orçamento verificado **antes** de cada chamada; travas de código depois da resposta da IA (sem venda a descoberto, sem compra duplicada, bloqueio do SENTINEL) |
| Rastreabilidade | ata completa na `audit` (encadeada por hash), dossiê por decisão (`/decisions/{id}/dossie`), `ai_calls` com custo e tokens, `predictions` com o resultado posterior |

**Colaboração verdadeira ou chamadas independentes?**
- É um **pipeline hierárquico sequencial**: os analistas trabalham em paralelo e de forma independente, e os 4 conselheiros leem, em cadeia, o que os anteriores produziram. **Não há debate, réplica nem votação.**
- A informação flui de fato: as justificativas do MAGNUS citam VISION, EINSTEIN, MULTIVERSE, VOLUME e o histórico.
- **Efeito na decisão: nenhum até agora.**
  - Nas 14 reuniões com o conselho (15 a 17/12), o MAGNUS respondeu WAIT em todas.
  - Nas 10 com TREND SELL, não havia posição, e as regras também dariam WAIT.
  - Nas 4 com TREND BUY, havia objeções calculadas, e as regras também bloqueariam.
  - **A IA mudou 0 de 14 decisões**, o mesmo que a 24-I observou.

## M2. Critérios objetivos de avaliação (sem notas arbitrárias)
| Critério | Medida | Fonte |
|---|---|---|
| Precisão | acerto do sinal no horizonte combinado contra a taxa base do período | `predictions.correct` |
| Calibração | erro de Brier, para quem emite probabilidade (NEURAL, MULTIVERSE) | `predictions` (falta gravar a probabilidade: **lacuna**) |
| Consistência | % de reuniões com o mesmo sinal para entradas iguais (determinístico = 100%) | atas |
| Confiabilidade | % de execuções com status ok | `audit` / `agent_state` |
| Utilidade | decisões mudadas e efeito no resultado e no risco (ablação) | comparação de sombra; 24-J |
| Independência | correlação do sinal com os outros agentes; um agente que só repete outro é redundante | atas |
| Eficiência | custo e latência por relatório útil | `ai_calls` |
| Qualidade das evidências | % de afirmações com fonte e número; "números inventados" (a sombra local já mede) | relatórios; evento `sombra` |

## M3. Inventário dos 24 agentes (16/12 00:00 a 17/12 21:00; 92 reuniões)
"Freq." = execuções na janela. Custo = desde 14/12.

| # | Agente | Especialidade / objetivo | Modelo | Dados recebidos | Memória | Freq. | Depende de | Última ok | Custo | Erros | Contribuição medida | Limitação | Melhoria recomendada |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ATLAS | panorama do mercado | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | informativa | — | manter (alimenta o painel) |
| 2 | ORACLE | notícias | Haiku | RSS e notícias | sim | 60 ok | fontes | 17/12 15:00 | US$ 0,039 | **32 por cota diária** | 0 decisões | chamado 2 vezes por hora (BTC e ETH) com as mesmas notícias | 1 chamada por hora compartilhada pelos ativos, ou diária |
| 3 | PULSE | sentimento | Haiku | Fear & Greed | sim | 92 (98 do cache) | fonte | 17/12 21:00 | US$ 0,007 | 15 (15/12) | 0; objeções consultivas | só 1 indicador | trocar por regra (o índice já é numérico) |
| 4 | LEVIATHAN | grandes investidores | regras | taxa da rede Bitcoin | sim | 92 | fonte | 17/12 21:00 | 0 | fonte instável | nenhuma | **não mede investidores grandes** | rebaixar para informativo ou buscar fonte confiável |
| 5 | MACRO | macroeconomia | regras | CPI, T-Bills, FOMC | sim | 92 | fonte | 17/12 21:00 | 0 | 0 | nenhuma | dado mensal numa reunião de hora em hora | rodar 1 vez por dia |
| 6 | VISION | padrões gráficos | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | citada pela IA | "sem padrão" quase sempre | — |
| 7 | **TREND** | tendência | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | **todo o resultado**; acerto de 57% em 112 previsões resolvidas (taxa base NÃO VERIFICADA) | **sem vantagem bruta** (429 operações) | objeto principal do laboratório |
| 8 | VOLUME | volume | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | bloqueio (60 objeções) | — | medir por ablação |
| 9 | FLOW | fluxo de ordens | cálculo | livro | sim | 92 | dados | 17/12 21:00 | 0 | 0 | informativa | — | — |
| 10 | LEVELS | suporte e resistência | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | informativa | — | — |
| 11 | EINSTEIN | estatística | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | citada pela IA ("não significativo") | — | — |
| 12 | CHRONOS | backtest curto | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | informativa | janela curta, sem custos | incluir custos |
| 13 | MULTIVERSE | Monte Carlo | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | citada pela IA | probabilidade não calibrada | gravar a probabilidade e medir Brier |
| 14 | NEURAL | regressão logística | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | **negativa**: 44% contra base de 58% | pior que o ingênuo | rebaixar para pesquisa |
| 15 | GUARDIAN | risco | cálculo | carteira | sim | 92 | carteira | 17/12 21:00 | 0 | 0 | espelha o motor de risco | redundante com o motor | fundir no núcleo de proteção |
| 16 | CAPITAL | exposição | cálculo | carteira | sim | 92 | carteira | 17/12 21:00 | 0 | 0 | espelha o motor | redundante | idem |
| 17 | SHIELD | proteção da posição | cálculo | carteira | sim | 92 | carteira | 17/12 21:00 | 0 | 0 | espelha o motor | redundante | idem |
| 18 | SENTINEL | integridade dos dados | cálculo | velas | sim | 92 | dados | 17/12 21:00 | 0 | 0 | **bloqueio de segurança** | — | manter |
| 19 | SUPERVISOR | consolidação | Haiku | relatórios dos analistas + memória | sim | 3 com IA | analistas | 17/12 05:00 | US$ 0,010 | 2 formatos inválidos | 0 | resume, não decide | regra ou ata automática |
| 20 | CHALLENGER | contestação | Sonnet | SUPERVISOR + analistas | sim | 3 | SUPERVISOR | 17/12 05:00 | US$ 0,210 | 2 | 0 (as regras já bloqueavam) | o mais caro | contestação por regras + IA só como veto |
| 21 | STRATEGIST | estratégia | Sonnet | conselho + risco | sim | 3 | CHALLENGER | 17/12 05:00 | US$ 0,158 | 2 | 0 | redundante com o MAGNUS | fundir |
| 22 | MAGNUS | decisão final | Sonnet | todos | sim | 3 | conselho | 17/12 05:00 | US$ 0,173 | 2 | 0 decisões mudadas em 14 | conservador (sempre WAIT) | manter como veto consultivo |
| 23 | EXECUTOR | execução simulada | cálculo | decisão aprovada | sim | 92 | motor de risco | 17/12 21:00 | 0 | 0 | executa (0 ordens no teste) | — | manter |
| 24 | AUDITOR | auditoria | cálculo | relatórios | sim | 92 | todos | 17/12 21:00 | 0 | 0 | informativa | — | ampliar para a avaliação M2 |

**Classificação:**
- Inexistentes: 0. Simulados: 0. Desconectados: 0.
- **Redundantes:** GUARDIAN, CAPITAL e SHIELD (espelham o motor de risco); STRATEGIST (sobreposto ao MAGNUS).
- **Sem medição útil:** LEVIATHAN (não mede o que o nome diz).
- **Contribuição negativa:** NEURAL.
- **Usam IA real:** 6 (dos quais 4 só sob oportunidade).

## M4. Custos Anthropic
- **O que são os US$ 5:** um **teto mensal configurado**: `PALACIO_AI_MAX_MONTHLY_USD=5` no trabalhador, `ai_config.budget.monthly_cost_usd = 5.0`, teto diário de US$ 0,50 e 700 mil tokens por dia. **Não é saldo nem consumo.** O saldo da conta Anthropic é **NÃO VERIFICADO** (sem acesso ao console).
- **Consumo efetivo de dezembro (14 a 17/12):** 168 chamadas, **US$ 0,596**; US$ 0,05 a 0,09 por dia desde o início do teste.

| Agente | Chamadas | Tokens entrada / saída | Média por chamada (entrada / saída) | Custo | Cache (reaproveitamentos) |
|---|---|---|---|---|---|
| ORACLE (Haiku) | 76 | 256.823 / 19.729 | 3.669 / 282 | US$ 0,039 | 78 (US$ 0,040 evitados) |
| PULSE (Haiku) | 28 | 31.300 / 5.175 | 1.423 / 235 | US$ 0,007 | 98 (US$ 0,026 evitados) |
| SUPERVISOR (Haiku) | 16 | 31.333 / 2.241 | 4.476 / 320 | US$ 0,010 | 5 |
| CHALLENGER (Sonnet) | 16 | 33.459 / 2.813 | 4.780 / 402 | US$ 0,210 | 5 (US$ 0,069) |
| STRATEGIST (Sonnet) | 16 | 23.997 / 2.489 | 3.428 / 356 | US$ 0,158 | 5 (US$ 0,053) |
| MAGNUS (Sonnet) | 16 | 28.341 / 2.331 | 4.049 / 333 | US$ 0,173 | 5 (US$ 0,058) |

**Leitura:**
- **Custo por análise:** reunião sem conselho ≈ US$ 0,0005 (só ORACLE e PULSE); reunião com conselho ≈ US$ 0,04.
- **Tokens:** a saída é 7 a 10% da entrada, então **o custo está no contexto**. A compactação já em uso reduz só 5 a 10% (`ctx_chars_compacto` contra `ctx_chars_completo`).
- **Falhas e desperdício:** 14 respostas inválidas (8%) custaram US$ 0,074, todas em 15/12, antes das correções.
- **Duplicações:** o ORACLE fez chamadas no mesmo minuto para BTC e ETH em 35 das 38 horas, com as mesmas notícias (≈ 47% das chamadas dele). É a causa da cota esgotada à tarde.
- **Processamento repetitivo:** MACRO e LEVIATHAN recalculam dados mensais ou lentos a cada hora (sem custo de IA, mas com chamadas externas).

**Cenários** (só capacidade; nenhum benefício de qualidade foi comprovado, porque a IA mudou 0 decisões):

| Cenário | Capacidade estimada | Frequência possível | Limitações | Benefício esperado (precisa de prova) |
|---|---|---|---|---|
| A — US$ 5 (atual) | ≈ 120 reuniões de conselho por mês + ORACLE e PULSE de hora em hora | conselho só com oportunidade (≈ 1 a 4 por dia hoje) | teto diário de US$ 0,50 limita picos; ORACLE com cota esgotada (corrigível sem custo) | **suficiente** para o uso atual (consumo ≈ US$ 2 por mês) |
| B — US$ 20 | ≈ 480 conselhos por mês (≈ 16 por dia) | conselho em cerca de 1/3 das reuniões | sem evidência de ganho | testar a hipótese "IA melhora decisões" em mais casos, como experimento pré-registrado |
| C — US$ 50 | conselho em quase todas as reuniões de 1 h nos 2 ativos | ≈ 40 por dia | custo de 25 vezes o atual sem efeito comprovado | mais casos para a ablação |
| D — US$ 100 | conselho em toda reunião + mais ativos, ou modelo maior | contínuo | **sem justificativa hoje**; 20 a 50 vezes o custo de IA para 0 decisões mudadas | só depois de B ou C provarem valor |

**O que pode rodar localmente** (Python, estatística, regras):
- todo o processamento quantitativo (já roda);
- PULSE (índice numérico);
- SUPERVISOR (consolidação = ata automática);
- STRATEGIST;
- triagem do ORACLE (palavras-chave e deduplicação; Ollama local já instalado).

**Uso de LLM recomendado:** só (1) leitura de notícias com linguagem livre, 1 vez por hora para todos os ativos, e (2) veto consultivo do MAGNUS em oportunidades.

**Sombra local (qwen2.5:3b):** 56 execuções por papel e 0 a 1 "número inventado". Concorda com a decisão oficial em 57 a 95% dos casos, mas a decisão oficial foi sempre WAIT, então **concordar não prova qualidade**. São cerca de 100 a 200 s por papel em CPU.

## M5. Proposta Mega Brain: 6 núcleos com os agentes existentes (nenhum agente novo)
| Núcleo | Agentes existentes | Papel |
|---|---|---|
| 1. Comando executivo | MAGNUS (veto consultivo), SUPERVISOR (ata automática) | decide só dentro das regras; **pode se abster** (WAIT); nunca altera limites |
| 2. Inteligência global | ORACLE, PULSE, MACRO, LEVIATHAN | contexto diário, consultivo, sem bloquear |
| 3. Inteligência quantitativa | ATLAS, TREND, VISION, VOLUME, FLOW, LEVELS, EINSTEIN, MULTIVERSE | sinais e evidências calculadas |
| 4. Pesquisa científica | CHRONOS, NEURAL, STRATEGIST, laboratório V3/V4 | hipóteses, pré-registros e ablação, **separada da produção** |
| 5. Proteção patrimonial | GUARDIAN, CAPITAL, SHIELD, SENTINEL + motor de risco independente | limites imutáveis por agentes; contestação independente (CHALLENGER por regras) |
| 6. Engenharia e aprendizado | AUDITOR, EXECUTOR, supervisão 24-K | qualidade dos dados, histórico de erros, avaliação dos agentes, controle de consumo |

| Necessidade | Já existe? | Lacuna |
|---|---|---|
| Memória compartilhada estruturada | parcial (`memory`, `_COLETIVA`, texto livre) | campos estruturados (sinal, confiança, evidência) |
| Registro central de hipóteses | parcial (pré-registros em Markdown) | registro único consultável (M7) |
| Registro de evidências | sim (atas, dossiê) | — |
| Qualidade dos dados | sim (SENTINEL, integridade diária) | — |
| Contestação independente | sim (regras da 24-J) | ainda não publicada (aguarda o fim do teste) |
| Detecção de contradições | não | regra simples: sinais opostos entre agentes de cálculo |
| Histórico de erros | sim (`agent_error`, `predictions`) | painel |
| Avaliação individual | parcial (`predictions` só do TREND) | gravar previsões de todos os que emitem sinal ou probabilidade |
| Controle central de consumo | sim (gateway: orçamento antes da chamada) | cota por agente do ORACLE mal dimensionada |
| Supervisão independente de risco | sim (motor de risco fora da IA) | — |
| Capacidade de abstenção | sim (WAIT padrão em qualquer falha) | — |
| Versões dos modelos | parcial (`ai_calls.model`, `versoes` na ata) | — |
| Separação pesquisa e produção | sim (contêineres e bancos separados, código congelado) | — |

## M6. Investigação dos prejuízos (sem otimizar)
| Causa candidata | Evidência | Conclusão |
|---|---|---|
| Erro de implementação | 24-J corrigiu entradas repetidas e o portão; a comparação de 21 meses confere com a simulação | contribuiu antes da 24-J; depois, núcleo = 24 agentes |
| Qualidade das informações | SENTINEL íntegro; fontes externas instáveis, mas consultivas | não explica a perda |
| Limitação estatística | expectativa bruta com IC 95% que inclui zero; entradas aleatórias equivalentes | **principal: não há sinal** |
| Falha de validação | ≈ 130 configurações testadas em dados examinados; DSR aplicado no V4 | risco controlado pelo pré-registro |
| Decisões redundantes | 21 agentes sem efeito (núcleo idêntico) | custo de complexidade, não de dinheiro |
| Custos operacionais | 0,30% por ida e volta × 20 operações por mês = 4,5 vezes a perda bruta | **transforma vantagem zero em perda** |
| Dependência de regime | lateral +41,76; tendência e queda negativas; 2 de 8 trimestres positivos | instável |
| Sobreajuste | o TREND não foi otimizado nestes dados; B e D foram desenhadas depois da auditoria | B e D otimistas |
| Vazamento temporal | teste específico no V4; cálculo causal; IA só vê o passado (`resultados_ate`, `semelhantes_ate`) | **não encontrado** |
| Erros correlacionados | todos os sinais vêm das mesmas velas de 1 h; a IA cita os mesmos indicadores | alta correlação: diversidade aparente |
| Valor da IA | 0 de 14 decisões mudadas; US$ 0,60 gastos | **sem valor demonstrado** contra a referência simples |

**Experimentos futuros com e sem cada agente**, todos pré-registrados e só em dados novos (≥ 16/12/2026):
- **E1:** ablação dos 18 determinísticos (retirar 1 por vez) sobre os dados da 24-J, sem custo.
- **E2:** conselho de IA contra regras, prospectivo, já em curso na sombra do núcleo (categoria `ia`).
- **E3:** sombra local (qwen) contra Sonnet nas mesmas oportunidades.
- **E4:** TREND contra entradas aleatórias de mesma duração, em dados novos.
- **E5:** horizonte e giro menores contra o custo.

## M7. Sistema de aprendizado controlado
**Registro de hipóteses** (sugerido: `research/hipoteses/HNNN.yaml`, versionado no git). Cada hipótese tem:
- `id`, `fundamentacao`, `criada_em`;
- `dados_disponiveis_ate`: a data de corte, que separa dados examinados de dados novos;
- `criterio_aprovacao` e `criterio_reprovacao`, numéricos e pré-registrados;
- `resultado`, `custos` (CPU, IA, horas), `limitacoes`;
- `versoes` (commit do código, sha256 dos dados, modelos);
- `estado`: proposta → pré-registrada → em teste → aprovada ou reprovada.

**Regras invioláveis:**
- Nenhum agente escreve em código, limites, risco ou critérios. Toda mudança passa por branch, testes, sombra e autorização do fundador.
- Uma hipótese aprovada não é promovida automaticamente.
- Um critério nunca muda depois de visto o dado; se mudar, abre-se uma nova hipótese.

Base já existente: `aprendizado.py`, `predictions`, os pré-registros V3/V4 e o congelamento por sha256 da 24-K.

## M8. Relatório do gestor: respostas
1. **Funcionando hoje:** infraestrutura 24 h na VPS; 24 agentes rodando; reuniões a cada hora (BTC e ETH); motor de risco; simulação; Telegram; backups; supervisão; sombras V3, B e núcleo. **Sem vantagem financeira.**
2. **VPS:** conectada. **Vence em 14/01/2027 13:24 UTC, sem renovação automática.**
3. **Os 24 existem:** sim, no código, na configuração e no banco.
4. **Funcionam de verdade:** 23 (ORACLE parcial). **Influenciam a decisão: 3** (TREND, VOLUME, SENTINEL).
5. **Usam IA real:** 6 (Anthropic); 4 deles só quando há oportunidade.
6. **Memória:** sim, persistente por agente e coletiva; os conselheiros recebem histórico, acertos e erros.
7. **Comunicação:** sim, em cadeia hierárquica; não há debate nem votação.
8. **Autonomia:** sim, inclusive com o PC do fundador desligado e sem Claude Code. Exceções: a cópia externa do backup e as decisões humanas (renovação, autorizações).
9. **Custo de manutenção:** ≈ R$ 164 por mês (VPS, domínios e IA de ≈ US$ 2). Saldo Anthropic: NÃO VERIFICADO.
10. **US$ 5 é suficiente?** Sim. O consumo real é ≈ US$ 2 por mês.
11. **Com US$ 20:** mais reuniões de conselho, útil **só** como experimento para provar se a IA agrega. Hoje não há evidência de ganho.
12. **US$ 100:** **sem justificativa** com a evidência atual.
13. **Maior gargalo tecnológico:** complexidade sem retorno (24 agentes para 3 decisivos) e correções da 24-J ainda não publicadas (dependem do fim do teste).
14. **Maior gargalo científico:** não existe sinal com vantagem bruta; os custos tornam o resultado negativo; os dados novos ainda são poucos.
15. **Rentabilidade comprovada:** **não.**
16. **Caminho mais curto:** renovar a VPS → fim do teste e da sombra (15 a 17/01) → publicar a RC com rollback → 7 dias estáveis → produto privado concluído (estado A). A pesquisa de vantagem segue em paralelo.
17. **Melhorias sem custo:** ORACLE 1 vez por hora para todos os ativos; PULSE, SUPERVISOR e STRATEGIST por regra; MACRO diário; previsões de todos os agentes gravadas; painel patrimonial; relatório diário completo; ablação E1; registro de hipóteses. **Todas dependem de autorização para a produção.**
18. **Dez problemas prioritários:**
    1. VPS vence antes dos testes;
    2. sem vantagem estatística;
    3. custo fixo maior que o rendimento possível com R$ 500;
    4. ordens abaixo do mínimo de 5 USDT com R$ 500;
    5. teste oficial tende a ser inconclusivo (0 operações);
    6. timer de restauração inativo;
    7. backup externo depende do PC;
    8. ORACLE esgota a cota (chamadas duplicadas);
    9. agentes redundantes ou negativos (GUARDIAN, CAPITAL, SHIELD, STRATEGIST, NEURAL, LEVIATHAN);
    10. falta avaliação individual de todos os agentes (só o TREND tem previsões gravadas).

**Matriz de prioridades:**
| Prioridade | Itens |
|---|---|
| Urgente e de alto impacto | 1 (VPS), 6 (timer), 7 (backup) |
| Importante e de alto impacto | 2 (pesquisa em dados novos), 5 (avaliação do teste), 10 (avaliação dos agentes) |
| Rápidos e baratos | 8 (ORACLE), 9 (simplificação), painel |
| Estratégicos | 3 e 4: capital e custos, decisão do fundador |

**Plano de implementação:** é o da seção 15 do `RELATORIO_24L.md`, mais estes itens, todos depois do teste e com autorização:
- (a) previsões de todos os agentes em `predictions`, com probabilidade;
- (b) registro de hipóteses M7;
- (c) simplificação nos 6 núcleos;
- (d) ORACLE deduplicado;
- (e) painel patrimonial.

**Custo estimado de tudo:** **≈ US$ 0 adicional** (trabalho de código; a IA permanece em ≈ US$ 2 por mês).

**Riscos e limitações desta auditoria:**
- janela de produção curta (2 dias);
- saldo Anthropic, login no Supabase e celular: **NÃO VERIFICADOS**;
- a taxa base do acerto do TREND (57%) não foi calculada nesta etapa;
- a qualidade das notícias do ORACLE não foi auditada item a item.
