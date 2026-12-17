# Fase 24-J — Preparação para a conclusão do Projeto S

> Branch `claude/fase-24j-conclusao`. **Nada foi publicado na produção.** O teste oficial (desde 16/12), a sombra do V3 (04/01) e a observação B (11/01) seguem congelados. A etapa de pesquisa experimental da Fase 24 está encerrada, e o V5 não foi iniciado.

## 1. Preservação dos experimentos
- **Verificação diária de integridade**, instalada na VPS em 17/12 (timer `palacio-integridade`, 04:30 UTC). Ela só lê dados, roda sem rede e grava só em `/var/lib/palacio-v4/integridade`. Confere:
  - a cadeia de hash da auditoria oficial desde 16/12, com cada registro recalculado;
  - se existe reunião em todas as horas, para BTC e ETH;
  - o custo de IA contra os limites de US$ 0,50 por dia e US$ 5 por mês;
  - as cadeias dos registros do V3 e da B;
  - a impressão digital dos códigos congelados (qualquer alteração gera falha);
  - os dados públicos: ordem das datas, lacunas e ausência das stablecoins excluídas.

  O resultado do dia vai para `AAAA-MM-DD.json`, e um resumo encadeado vai para `resumo.jsonl`.
- **Primeira execução (17/12 14:31 UTC): tudo íntegro.** Foram 210 registros de auditoria e 39 reuniões por ativo, sem nenhuma hora faltando. A IA está dentro dos limites. Registros, códigos e dados do V3 e da B estão inalterados.
- **Nenhum parâmetro do teste oficial, do V3 ou da B foi tocado nesta fase.** A Emenda 2 do V3 foi feita antes, em 17/12, com autorização do dono, e antes de qualquer dado de confirmação.

## 2. Correções operacionais (fora da produção; 10 testes em `tests/test_fase24j_correcoes.py`)
| Problema (AUDITORIA_24I) | Correção | Teste |
|---|---|---|
| O portão só disparava na virada do TREND; o ETH de 17/12 11:00 ficou sem análise | Cada alta do TREND (episódio) é avaliada **quando aparece e de novo na primeira hora em que todas as condições calculadas ficam favoráveis**. No máximo duas avaliações por alta. | `test_portao_avalia_quando_as_condicoes_ficam_favoraveis_na_mesma_alta`: antes chamava só na virada; agora chama na virada e quando as condições se resolvem |
| PULSE objetava em 72 de 72 reuniões, e o modo de regras nunca compraria | **Só objeções calculadas bloqueiam** pelas regras: tendência longa, volume, integridade dos dados e carteira. As de PULSE, ORACLE, LEVIATHAN e MACRO **continuam na ata** como "consultivas", sem bloquear sozinhas. Nenhuma objeção foi apagada. | `test_regras_nao_travam_por_objecao_consultiva`, `test_challenger_por_regras_registra_consultivas_sem_bloquear` |
| Reinício contado como oportunidade (estado só na memória) | O estado do portão fica **no banco**. Reiniciar não cria oportunidade nem reavalia a mesma hora. | `test_reinicio_nao_cria_oportunidade_nova` |
| Cinco cópias da premissa de custo; o Testnet projetava só a taxa | **Fonte única `palacio/custos.py`**: taxa 0,10% + deslizamento 0,05% por lado. A premissa de estresse da pesquisa (0,15% + 0,05%) fica declarada à parte. O Testnet passa a projetar taxa + deslizamento, que é mais conservador. | `test_custos_tem_uma_fonte_unica` |
| Texto corrompido ("frĂĄgil") | O texto é reparado trecho a trecho. Se ainda sobrar suspeita, entra uma incerteza na ata. | `test_texto_corrompido_e_reparado`, `test_resposta_corrompida_da_ia_chega_reparada_na_ata` |
| Resposta reaproveitada aparecia como chamada nova de IA | Campo `reaproveitada=True` no relatório do agente. | `test_resposta_reaproveitada_e_identificada` |
| Risco de ordens duplicadas | A chave de duplicidade passa a ser **por alta** (`SIMBOLO:1h:entrada:EPISODIO`). Uma alta gera no máximo uma entrada, mesmo depois de stop, reinício ou repetição da decisão. Uma recusa do risco não reserva a chave. | `test_uma_alta_gera_no_maximo_uma_entrada` |

- **Efeito colateral declarado:** depois de um stop dentro da mesma alta, o sistema **não reentra** até surgir uma nova alta. Isso preserva capital, mas reduz o número de operações.

## 3. Arquitetura simplificada (`src/palacio/nucleo`, experimental, não ligada ao worker)
| Módulo | Substitui | Conteúdo |
|---|---|---|
| 1. Mercado e qualidade dos dados | ATLAS, SENTINEL, TREND, VOLUME, ORACLE, PULSE, LEVIATHAN, MACRO, VISION, LEVELS, FLOW, CHRONOS, EINSTEIN, MULTIVERSE, NEURAL | Mesmos cálculos de TREND, VOLUME e SENTINEL. Sentimento e notícias entram como números consultivos. |
| 2. Oportunidades | SUPERVISOR, STRATEGIST, parte do MAGNUS | Alta do TREND sem objeção calculada, com estado de episódio no banco |
| 3. Risco | CHALLENGER, travas de código | Bloqueios (dados, parada), parecer da IA **só como veto** e o motor de risco independente atual, com os mesmos limites |
| 4. Capital e carteira | GUARDIAN, CAPITAL, SHIELD, parte do MAGNUS | Tamanho de no máximo metade da fração de posição; não acumula; não vende a descoberto |
| 5. Execução e reconciliação | EXECUTOR | Mesma corretora (simulada ou Testnet). **Reconcilia caixa e posições a cada ciclo**; divergência aciona a parada de emergência. |
| 6. Auditoria e supervisão | AUDITOR | Registro por ciclo na trilha encadeada existente |

A IA é auxiliar: só é chamada quando há uma entrada candidata nova (no máximo duas vezes por alta), e **só pode vetar**. Não cria, não aumenta e não mantém ordens contra o risco. Os limites de risco são os mesmos da produção, sem mudança.

## 4. Comparação: 24 agentes x 6 módulos (mesmos dados e condições)
Período de 01/03/2025 a 15/12/2026 (15.720 horas, BTC e ETH, velas públicas de 1 h da Binance). Os dois lados usam o mesmo motor de risco (`config/risk_limits.yaml`), corretora simulada com US$ 10.000, custos de 0,10% + 0,05% por lado, e as mesmas cotações e horários. A IA ficou desligada nos dois lados (sem rede), porque rodar 21 meses com IA real seria gasto pago. O custo de IA é **estimado** pelo número de avaliações que cada portão pediria. Os dados completos estão em `research/fase24/comparacao_24j/COMPARACAO_24J.json`, e o código em `comparar.py`.

| Métrica | 24 agentes (corrigida) | 6 módulos (núcleo) |
|---|---|---|
| Ciclos (hora × ativo) / erros | 31.440 / 0 | 31.440 / 0 |
| Decisões WAIT / BUY / HOLD / CLOSE | 20.526 / 845 / 9.720 / 349 | **idênticas** |
| Decisões diferentes, hora a hora | — | **0** |
| Recusas do risco | 392 por ordem duplicada; 24 por circuit breaker | idênticas |
| Ordens executadas (compras / vendas) | 858 (429 / 429) | idênticas |
| Saídas automáticas (stop, alvo) | 80 | 80 |
| Operações fechadas / ganhadoras | 429 / 131 (30,5%) | idênticas |
| Resultado realizado | **−US$ 743,51** | **−US$ 743,51** |
| Taxas pagas (fora o deslizamento de US$ 202,64; correção feita na 24-K) | US$ 405,29 | US$ 405,29 |
| Patrimônio final / retorno | US$ 9.256,49 / **−7,44%** | idêntico |
| Queda máxima (fechamento diário) | −7,99% | −7,99% |
| Tempo médio por ciclo | 227,8 ms | **1,74 ms** (~130× menor) |
| Relatórios por ciclo | 24 | 6 |
| Avaliações de IA pedidas pelo portão | 4.399 (portão antigo: 4.130) | 430 |
| Custo de IA estimado no período | ~US$ 165 (~US$ 7,9 por mês, **acima** do limite de US$ 5; na prática o limite cortaria as chamadas) | ~US$ 0,27 |
| Trilha de auditoria íntegra | sim | sim |
| Referência: comprar e manter | BTC −47,16%; ETH −37,67% | — |

**Leitura honesta:**
- Com as mesmas regras, as duas arquiteturas tomam **exatamente as mesmas decisões**. A simplificação não muda o resultado, só reduz complexidade, tempo e custo de IA.
- **A estratégia perde dinheiro** no período: −7,44%, com só 30,5% de operações ganhadoras. As taxas (US$ 405) são mais da metade da perda. Ela perdeu menos que comprar e manter num mercado em queda forte (−47% e −38%), mas isso **não é vantagem comprovada**: ficar fora do mercado teria dado 0%.
- O período inteiro já foi examinado e não serve como teste inédito. Esta comparação mede equivalência entre arquiteturas, não rentabilidade.
- A comparação roda **sem IA**. Com IA real, a arquitetura atual pode decidir diferente (o conselho pode recusar entradas). No núcleo, a IA só pode vetar, então só pode reduzir entradas.
- O portão corrigido pede **mais** avaliações (4.399 contra 4.130), porque reavalia quando as condições ficam favoráveis. No núcleo, a avaliação vale só para entradas novas e custa uma chamada Haiku, não um conselho inteiro.

## 5. Validação operacional (18 testes em `tests/test_fase24j_validacao.py`; suíte total: 230 passam e 17 pulados, que dependem de Postgres)
| Cenário | Atual (corrigida) | Núcleo |
|---|---|---|
| Oportunidade legítima (queda longa e depois alta) | 1 entrada | 1 entrada; **decisões idênticas, hora a hora** |
| Mercado adverso (queda) | 0 compras | 0 compras |
| Falha de conexão da IA | WAIT por falha técnica, sem ordem | IA auxiliar indisponível: segue a regra e registra o motivo |
| API de IA indisponível (sem chave) | WAIT por falha técnica | Funciona só com regras |
| Dados de mercado indisponíveis ou curtos | Ciclo interrompido (erro registrado) | WAIT |
| Reinício | Sem nova oportunidade | Posição recuperada e reconciliada; HOLD; sem reavaliação |
| Cotação atrasada (2 h) | Entrada bloqueada (SENTINEL) | Entrada bloqueada |
| Ordem duplicada (mesma decisão / mesma alta depois do stop) | Recusada | Recusada |
| Divergência contábil | Detectada **só no reinício** (parada) | Detectada **no ciclo seguinte**: parada e entradas bloqueadas |
| Parada de emergência | Sem compra | Sem compra |
| IA pedindo compra em queda | — | Ignorado: a IA só pode vetar |
| Orçamento de IA esgotado | WAIT, sem ordem | — (não depende de IA) |

## 6. Custos e viabilidade econômica
- **Custo fixo atual:** cerca de R$ 1.809 por ano (VPS e domínio), já contratado; nenhum serviço novo nesta fase.
- **IA no teste oficial:** cerca de US$ 2,8 por mês com a arquitetura atual, dentro dos limites de US$ 0,50 por dia e US$ 5 por mês. Com o núcleo, a IA só é chamada para entrada candidata nova e só pode vetar, o que leva o custo estimado para perto de zero (ver seção 4).
- **Custo de negociação:** 0,10% de taxa + 0,05% de deslizamento por lado, ou seja 0,30% por operação completa, agora numa fonte única.
- **Viabilidade:** até hoje **nenhuma estratégia mostrou vantagem comprovada** depois dos custos. A hipótese B segue reprovada, o V4 foi rejeitado, e o V3 e o teste oficial ainda não têm dados suficientes. Sem vantagem comprovada não existe ponto de equilíbrio a calcular: com capital simulado de US$ 10.000, cobrir R$ 1.809 por ano exigiria um retorno líquido de cerca de 3,3% ao ano só para pagar a infraestrutura, e nada do que foi medido sustenta isso hoje. **A viabilidade econômica real continua não demonstrada.** A decisão sai da avaliação do teste oficial (após 15/01/2027) e da sombra do V3, pelos critérios do PLANO_FASE_25 §6.

## 7. Checklist para um produto operacional completo
### Indispensável
| # | Pendência | Por quê |
|---|---|---|
| 1 | Avaliar o teste oficial após 15/01/2027 (com menos de 20 operações o resultado é inconclusivo e se propõe uma extensão) | É a única medida prospectiva da produção |
| 2 | Avaliar a sombra do V3 (desde 04/01) e a observação B (desde 11/01) pelos critérios congelados | Sem vantagem comprovada não há produto lucrativo |
| 3 | Rodar o núcleo em sombra ao lado da produção por pelo menos 30 dias, com os mesmos dados ao vivo | A comparação histórica não substitui a operação ao vivo |
| 4 | Publicar as correções 24-J na produção **só com autorização do dono, depois do teste**, com rollback (imagem atual preservada) | Corrige portão, PULSE, reinício, custos, texto e duplicidade |
| 5 | Dono troca a chave Anthropic exposta no histórico de comandos da VPS | Incidente de segurança em aberto |
| 6 | Renovar a VPS antes de 14/01/2027 (dono) | Sem ela, param o teste, as sombras e a verificação |
| 7 | Desligar a execução automática no Testnet no fim da janela de 30 dias, salvo confirmação do dono | Regra permanente |
| 8 | Alerta (Telegram, só leitura) quando a verificação diária de integridade falhar | Hoje a falha só fica no arquivo |
| 9 | Manual de operação e de rollback em uma página | Para operar sem depender do histórico das conversas |
| 10 | Dinheiro real **só** depois de uma estratégia com vantagem comprovada pelos critérios do PLANO_FASE_25 §6 e autorização explícita do dono | Preservação de capital |

### Opcional
| # | Pendência | Observação |
|---|---|---|
| 11 | Resumo diário em texto feito pela IA | Só se couber no orçamento atual |
| 12 | Limpeza do cache de build da VPS | Só com autorização |
| 13 | Central mostrando os 6 módulos em vez dos 24 agentes | Facilita a leitura; não muda resultado |

### Desnecessária (não fazer)
| # | Item | Motivo |
|---|---|---|
| 14 | Novos agentes | Nenhuma evidência de necessidade; a comparação mostra que 6 módulos bastam |
| 15 | Ajustes estéticos | Sem ganho mensurável |
| 16 | Quant Lab V5 ou novas estratégias sobre dados já examinados | Proibido reutilizar dados examinados como teste inédito |
| 17 | Mais chamadas de IA ou maior frequência | Aumenta custo sem efeito demonstrado nas decisões |
