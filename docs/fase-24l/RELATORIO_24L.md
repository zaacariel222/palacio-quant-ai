# Fase 24-L — Auditoria executiva e operacional (17/12/2026, 21:00–22:30 UTC)

> **Só diagnóstico e leitura.** Nenhum serviço foi reiniciado. Nenhuma configuração, agendamento, chave, carteira ou experimento foi alterado. Nenhuma chamada paga de IA foi feita.
> Fontes: banco da produção (consultas de leitura), registros dos serviços, systemd, Docker, código dos repositórios, painel da Hostinger (leitura) e relatórios das fases anteriores.
> **Atualização estratégica do fundador (17/12):** produto **privado e de uso pessoal**. Comercialização, SaaS, clientes, capital de terceiros e venda de sinais saíram do escopo, por isso a seção de monetização foi substituída pela seção 16 (estrutura de inteligência financeira pessoal).

## 1. Resumo executivo
- **A infraestrutura funciona sozinha, 24 horas, sem o computador do fundador.** A VPS está estável: 3 dias no ar, carga de 0,08, 27% do disco usado e nenhum reinício de contêiner.
- **Os 24 agentes existem no código e rodam em toda reunião.** Só 1 deles (TREND) produz sinal de compra ou venda. Outros 2 (VOLUME e SENTINEL) podem bloquear entradas. Os demais 21 só informam.
- **Nenhum agente de IA mudou uma decisão até hoje.** O ORACLE falha todas as tardes porque esgota a cota diária de tokens.
- **A estratégia não tem vantagem estatística.** Antes dos custos, a expectativa por operação é zero (IC 95%: −US$ 1,46 a +US$ 0,85) e as entradas não se saem melhor que entradas aleatórias. Depois dos custos, a perda é estatisticamente significativa.
- **Bloqueador crítico:** a VPS vence em **14/01/2027 13:24 UTC**, sem renovação automática, **antes** do fim do teste oficial e de todos os experimentos.
- **Defeito meu da 24-K:** o timer do teste semanal de restauração foi habilitado mas não iniciado. Ele não vai rodar até ser iniciado, e iniciar depende de autorização (é um agendamento).

## 2. Situação real da VPS
| Componente | Status | Evidência | Última atividade | Problema | Prioridade |
|---|---|---|---|---|---|
| VPS (KVM 2) | 🟢 conectada | SSH com chave; `uptime` de 3 d 8 h; carga 0,08; 2 vCPU | 17/12 21:31 UTC | **Vence 14/01/2027 13:24 UTC, sem renovação automática** | **P0** |
| Relógio | 🟢 | `date -u` coerente com a hora real | — | — | — |
| Memória | 🟢 | 7,9 GB no total, 5,9 GB disponíveis; swap de 166 MB usado | — | — | — |
| Disco | 🟢 | 26 de 96 GB (27%); Docker com 9,1 GB | — | — | — |
| API (backend) | 🟢 | `/health` 200 em 4 ms local e 35 ms pelo domínio; rotas protegidas dão 401 sem login | contínua | — | — |
| Trabalhador (reuniões) | 🟢 | 92 reuniões desde 16/12 00:00, 0 horas faltando; mediana de 2,1 s | 17/12 21:00 | Fontes externas instáveis: blockchain com tempo esgotado de hora em hora; RSS CoinDesk com 429 | P2 |
| Bot do Telegram | 🟢 | 40 de 40 mensagens entregues; o teste da supervisão chegou | 17/12 20:46 | Conexões reiniciadas pelo Telegram, recuperadas com nova tentativa | P3 |
| Frontend | 🟢 | Página 200 pelo domínio; certificado válido até 14/03/2027 | contínua | — | — |
| Postgres | 🟢 | saudável; 0 reinícios desde 14/12 | contínua | — | — |
| Redis | 🟢 | saudável; 0 chaves (só repassa avisos entre processos, não guarda fila) | contínua | — | — |
| Filas | 🟢 | saída do Telegram vazia (tudo entregue); o Redis não guarda fila de trabalho | — | — | — |
| Proxy (Caddy) | 🟢 | HTTPS no domínio | — | — | — |
| Backup do banco | 🟢 | 6 dumps diários (14:19 UTC); o mais recente tem 7 h | 17/12 14:19 | Cópia fora da VPS depende do PC do fundador (tarefa das 16:00) | P2 |
| Backup das contas da Testnet | 🟢 | diário, cifrado | 17/12 17:49 | — | — |
| Teste de restauração | 🟢 | Rodou em 17/12 20:46: 412 registros, cadeia íntegra | 17/12 | Timer iniciado em 17/12 com autorização do fundador; próxima execução domingo 20/12 06:00 UTC | resolvido |
| Rollback | 🟢 | Imagens da produção (82f58e3), da reserva e do frontend em arquivo, com sha256 | 17/12 20:47 | A imagem de reserva não é usada por nenhum contêiner (`prune` diário) | mitigado |
| Agendamentos | 🟢 | 6 timers do systemd e 12 entradas de cron, nenhuma unidade com falha | — | ver a linha do teste de restauração | — |
| Serviços de pesquisa | 🟢 | Laboratório 24/7 (`deploy-*`, `laboratorio`) com batimento ok | 17/12 21:00 | Consome recursos sem relação com a decisão (ver seção 11) | P3 |
| Sombra de IA local (Ollama, qwen2.5:3b) | 🟢 | 22 execuções por dia; cerca de 170 s de CPU a 100% em cada | 17/12 18:19 | Cerca de 1 h de CPU por dia, sem papel na decisão | P3 |
| Erros recentes | 🟡 | Só avisos de fontes externas e do ORACLE (cota de tokens); nenhum erro de ciclo | — | — | P2 |

## 3. Situação individual dos 24 agentes
**Registro oficial:** `config/agents/01_atlas.yaml` a `24_auditor.yaml`, carregados por `palacio.agents.registry.load_agents`. Modelos de IA em `config/models.yaml`. Evidência de execução: tabela `audit` (reuniões), `ai_calls`, `agent_state` e `memory` da produção.
- O escritório 3D do frontend desenha os mesmos 24, com o status vindo do backend (`agentStatus`). Os passeios dos personagens são animação aleatória e **não indicam trabalho**.
- As "reuniões de demonstração do tour" são rotuladas como demonstração.

Janela observada: 16/12 00:00 a 17/12 21:00 UTC (92 reuniões, 46 por ativo).

| # | Agente | Tipo | Responsabilidade (config) | Execução observada | Resultado | Erros | IA (desde 15/12) | Influência na decisão | Classificação |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ATLAS | cálculo | monitoramento de mercado | 92/92 | preço, variação, ATR, correlação, qualidade | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 2 | ORACLE | IA (Haiku) | notícias | 60 ok, **32 erros** | sinal WAIT 100% | 49 desde 14/12: **cota diária de 100 mil tokens esgotada** à tarde | 76 chamadas, 299 mil tokens, US$ 0,039 | nenhuma comprovada | **PARCIALMENTE FUNCIONAL** |
| 3 | PULSE | IA (Haiku) | sentimento | 92/92 (a maioria reaproveitada do cache) | Fear & Greed + objeções | 15 em 15/12 | 28 chamadas, US$ 0,007 | nenhuma comprovada | OPERACIONAL COM EVIDÊNCIA |
| 4 | LEVIATHAN | regras | grandes investidores | 92/92 | **só a taxa da rede Bitcoin** (a fonte blockchain falha de hora em hora) | 0 | — | nenhuma | OPERACIONAL COM EVIDÊNCIA (utilidade baixa) |
| 5 | MACRO | regras | macroeconomia | 92/92 | inflação, juros, data do FOMC | 0 | — | nenhuma | OPERACIONAL COM EVIDÊNCIA |
| 6 | VISION | cálculo | padrões gráficos | 92/92 | RSI, MACD, Bollinger | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 7 | **TREND** | cálculo | tendência | 92/92 | **único sinal de compra/venda** (48 BUY, 44 SELL) | 0 | — | **decisivo** | OPERACIONAL COM EVIDÊNCIA |
| 8 | VOLUME | cálculo | volume | 92/92 | 60 objeções ("volume abaixo da média") | 0 | — | **bloqueia** (24-J) | OPERACIONAL COM EVIDÊNCIA |
| 9 | FLOW | cálculo | fluxo de ordens | 92/92 | spread e desequilíbrio do livro | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 10 | LEVELS | cálculo | suporte e resistência | 92/92 | níveis e Fibonacci | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 11 | EINSTEIN | cálculo | estatística | 92/92 | teste t do retorno ("não significativo") | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 12 | CHRONOS | cálculo | backtest | 92/92 | SMA na janela contra comprar e manter | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 13 | MULTIVERSE | cálculo | Monte Carlo | 92/92 | percentis e probabilidade de queda | 0 | — | informativo | OPERACIONAL COM EVIDÊNCIA |
| 14 | NEURAL | cálculo | aprendizado de máquina | 92/92 | logística: **acerto de 44,4%, abaixo da taxa base de 58%** | 0 | — | informativo (pior que o ingênuo) | OPERACIONAL COM EVIDÊNCIA (utilidade negativa) |
| 15 | GUARDIAN | cálculo | risco | 92/92 | patrimônio e queda | 0 | — | espelha o motor de risco | OPERACIONAL COM EVIDÊNCIA |
| 16 | CAPITAL | cálculo | capital | 92/92 | exposição | 0 | — | espelha o motor de risco | OPERACIONAL COM EVIDÊNCIA |
| 17 | SHIELD | cálculo | proteção | 92/92 | posição e proteção | 0 | — | espelha o motor de risco | OPERACIONAL COM EVIDÊNCIA |
| 18 | **SENTINEL** | cálculo | integridade dos dados | 92/92 | "dados íntegros" | 0 | — | **bloqueia** com dado ruim | OPERACIONAL COM EVIDÊNCIA |
| 19 | SUPERVISOR | IA (Haiku) | coordena os analistas | 3 reuniões ok, 89 "sem evento" | WAIT | 2 formatos inválidos em 15/12 | 16 chamadas, US$ 0,010 | **0 decisões mudadas** | OPERACIONAL SOB DEMANDA |
| 20 | CHALLENGER | IA (Sonnet) | contestação | 3 ok, 89 sem evento | WAIT | 2 em 15/12 | 16 chamadas, US$ 0,210 | 0 | OPERACIONAL SOB DEMANDA |
| 21 | STRATEGIST | IA (Sonnet) | estratégia | 3 ok, 89 sem evento | WAIT | 2 em 15/12 | 16 chamadas, US$ 0,158 | 0 | OPERACIONAL SOB DEMANDA |
| 22 | MAGNUS | IA (Sonnet) | decisão final | 3 ok, 89 sem evento | **92 WAIT** | 2 em 15/12 | 16 chamadas, US$ 0,173 | autoridade formal; 0 ordens | OPERACIONAL SOB DEMANDA |
| 23 | EXECUTOR | cálculo | execução | 92/92 | "nenhuma ordem" | 0 | — | executa o que foi aprovado | OPERACIONAL COM EVIDÊNCIA |
| 24 | AUDITOR | cálculo | auditoria | 92/92 | lista os relatórios sem contribuição | 0 | — | nenhuma | OPERACIONAL COM EVIDÊNCIA |

**Totais por categoria:**
- operacional com evidência: **19** (18 determinísticos + PULSE);
- operacional sob demanda: **4** (o conselho de IA);
- parcialmente funcional: **1** (ORACLE);
- implementado sem execução comprovada, desconectado, desativado, simulado, não implementado ou não verificável: **0**.

Os 24 existem e executam; não precisei inventar nenhum. Todos gravam memória (160 entradas por agente determinístico) e estado (`agent_state`). Integração com o orquestrador: `Pipeline.analyze()` em toda reunião.

## 4–6. Quantos estão operacionais, só implementados ou desconectados
- **Efetivamente operacionais:** 23 (19 contínuos + 4 sob demanda). O ORACLE fica fora porque falha todas as tardes.
- **Só implementados:** 0.
- **Desconectados:** 0.
- **Com contribuição comprovada na decisão:** 3, ou seja, TREND (sinal), VOLUME e SENTINEL (bloqueio), mais o motor de risco independente, que não é agente.
  - Os outros 21 entregam informação, mas **nenhuma evidência mostra que ela mude decisões.**
  - Na 24-I, a IA mudou **0** decisões.
  - Na comparação de 21 meses da 24-J, o núcleo de 6 módulos, que usa só TREND, VOLUME e SENTINEL, tomou **as mesmas 31.440 decisões** que os 24 agentes.

## 7. Integrações cloud e Anthropic
| Integração | Papel | Situação | Evidência |
|---|---|---|---|
| API Anthropic (produto) | IA dos 6 agentes de IA | 🟢 **funcionando** | 41 chamadas em 17/12 (US$ 0,09); limites ativos: US$ 0,50 por dia e US$ 5 por mês (`ai_config` e ambiente do trabalhador) |
| Chave antiga exposta | — | removida do histórico; a produção usa chave nova (confirmado pelo fundador) | `SECURITY_AUDIT.md` |
| Claude Code | **só desenvolvimento** (esta assistência) | não participa da operação | nada na VPS depende dele |
| Agentes externos de desenvolvimento (Codex, Grok, Muse) | contribuições em branches | não rodam na produção | branches `grok/*`, `muse/*` |
| IA local (Ollama) | sombra experimental, só registro | 🟢 roda, sem papel na decisão | 22 eventos `sombra` por dia |
| Supabase | autenticação do frontend (chave publicável) | CONFIGURADA, MAS NÃO COMPROVADA nesta auditoria (não fiz login) | `.env` do frontend; código de autenticação |
| GitHub | código; backend público, frontend privado | 🟢 | branches até c502a0d |
| Telegram | alertas, relatórios diários e consultas só de leitura | 🟢 | 40 de 40 entregues; relatório diário (00:00), da manhã (10:00), diagnóstico financeiro e alertas |
| Dados de mercado (Binance pública) | velas e livro | 🟢 | velas até 17/12 20:00; FLOW lê o livro |
| Notícias, sentimento e blockchain | contexto | 🟡 instável | blockchain com tempo esgotado de hora em hora; CoinDesk 429; Fear & Greed ok |
| Binance Testnet | ordens de teste (sem dinheiro) | configurada; **0 ordens** desde 16/12 (nenhuma decisão BUY) | tabela `fills` vazia |

## 8. Situação dos testes oficiais
| Experimento | Janela | Estado em 17/12 | Integridade |
|---|---|---|---|
| Teste oficial (produção) | 16/12/2026 00:00 a 15/01/2027; avaliação não antes de 15/01 | 92 reuniões, **0 operações** (3 reuniões do conselho, todas WAIT) | ✅ cadeia íntegra, 0 horas faltando |
| Sombra do V3 | confirmação conta **a partir de 04/01/2027** | rodando diariamente às 00:20; código congelado (Emenda 2 aplicada antes de qualquer dado de confirmação) | ✅ |
| Observação B | descritiva, a partir de **11/01/2027** | rodando às 02:10 | ✅; B continua reprovada |
| Sombra do núcleo | velas de **18/12 00:00 a 17/01** | 2 ciclos de instalação (fora da contagem), decisões iguais nos dois lados | ✅ registro encadeado; código congelado `9752562f…` |
| Integridade diária | 04:30 UTC | última execução ok | ✅. A primeira execução, de 17/12 14:31, deu falha `v3_dados` durante a instalação, foi corrigida às 14:32, e as duas ficaram na cadeia. |
| Comparação diária | 05:00 UTC | ok | ✅ |
| Supervisão | a cada 5 min | 0 problemas ativos | ✅ |
| Teste de restauração | domingos 06:00 | **timer não iniciado** | ⚠️ defeito da 24-K |

- A carteira herdada dos ciclos de instalação e a categoria `carteira_diferente` estão documentadas em `SHADOW_CORE_COMPARISON.md` §4.
- **Risco ao teste oficial:** com 0 operações em 2 dias e o portão da produção (anterior à 24-J) disparando raramente, o teste tende a terminar **com menos de 20 operações, ou seja, inconclusivo** pela regra combinada.
- **Conflito de datas:** a VPS vence às 13:24 UTC de 14/01. Isso é **10,5 h antes** do fim do teste oficial e 3 dias antes do fim da sombra do núcleo. O V3 precisa de ≥ 180 dias de confirmação, então exige renovação de vários meses.

## 9. Backups e recuperação
- **Banco:** dump diário verificado (`pg_restore --list`). Restauração real comprovada em 17/12: Postgres descartável e sem rede, 412 registros, cadeia de auditoria íntegra, cerca de 1 s.
- **Fora da VPS:** a cópia depende do PC do fundador (tarefa agendada às 16:00). Com o PC desligado, a única cópia é a da própria VPS. É um ponto único de falha que vence junto com a VPS.
- **Rollback:** imagens em arquivo com sha256; procedimento em `ROLLBACK_PLAN.md`.

## 10. Diagnóstico da rentabilidade
**Números conferidos:**
- 429 operações: antes dos custos −135,58; taxas 405,29; deslizamento 202,64; líquido −743,51; 349 saídas por TREND com −975,76 (`OPERACOES_24K.json`, que bate com `COMPARACAO_24J.json`);
- V4: 719 pares, nenhuma hipótese aprovada; B com +74,5%, Sharpe 0,76, queda −18,2%, PF 1,63; D com +24,1%, Sharpe 0,47, queda −15,1%, PF 1,40; 2025 e 2026 negativos para todas (B: −0,6% e −4,8%) (`RESULTADO_V4.md`).
- **Ressalva:** esses números da B e da D são anteriores à Emenda 2. Sem as stablecoins, B passa a Sharpe 0,82 (p Holm 0,17) e D a 0,62, e nenhuma passa nos critérios (`AUDITORIA_24I.md`).

**Diagnóstico estatístico novo (só leitura, sem otimizar):**
| Medida | Resultado | Leitura |
|---|---|---|
| Expectativa bruta por operação | −US$ 0,32 (IC 95% bootstrap: −1,46 a +0,85; t = −0,53) | **indistinguível de zero** |
| Expectativa líquida | −US$ 1,73 (IC 95%: −2,87 a −0,57) | **negativa com significância** |
| Bruto médio por operação | −0,068% contra 0,30% de custo completo | o custo é 4 vezes maior que qualquer vantagem possível |
| Entradas aleatórias (mesmo ativo e mesma duração, 20 rodadas) | −0,061% em média (−0,30% a +0,23%) | **as entradas do TREND não são melhores que o acaso** |
| Excursão favorável / adversa (mediana) | +1,46% / −1,30% | o preço oscila nos dois sentidos de forma parecida |
| 24 h depois de uma saída por TREND | subiu em 169 de 349 (48%); média +0,05% | **a saída não é ruim nem boa: cara ou coroa.** As saídas por TREND não *causam* a perda; elas só realizam operações sem vantagem, pagando custo. |
| Frequência | 20 operações por mês; custos = 6,1% do capital em 21 meses | a frequência transforma vantagem zero em perda certa |
| Estabilidade | 2 de 8 trimestres positivos | instável |
| Concentração | os 10% maiores ganhos são 27% do ganho total; as 10% piores perdas são 23,5% das perdas | nem ganhos nem perdas concentrados: perda estrutural, não azar |

**Vieses e limites:**
- Todos esses dados já foram examinados.
- Cerca de 130 configurações já foram testadas nas fases V2, 24-G, V3 e V4, o que exige correção para múltiplos testes (o DSR já foi aplicado no V4).
- Há viés de sobrevivência residual no universo da Fase 22.
- A hipótese B foi desenhada depois da auditoria, sobre o mesmo período (viés de seleção).
- Não há vazamento de dados futuros nos motores: existe um teste específico para isso no V4 e o cálculo é causal nas velas.
- **Conclusão: não existe rentabilidade líquida comprovada, e o sinal atual não tem vantagem nem bruta.**

**Hipóteses para um laboratório independente futuro**, todas com pré-registro e **só em dados posteriores a 15/12/2026**:
- **H1:** o TREND de 1 h tem expectativa bruta zero também em dados novos (hipótese nula a confirmar).
- **H2:** horizonte maior com giro menor melhora a razão vantagem/custo. O resultado positivo acima de 48 h foi visto em dados examinados, por isso só vale como hipótese nova.
- **H3:** um filtro de regime lateral muda a expectativa (idem).
- **H4:** a regra de saída é independente do resultado (saída por TREND contra horizonte fixo).
- **H5:** a contribuição marginal de cada agente é medida por remoção (seção 12).

## 11. Custos atuais e redução
| Item | Valor medido | Fonte |
|---|---|---|
| IA desde o início do teste | US$ 0,051 (16/12) e US$ 0,091 (17/12): **cerca de US$ 0,07 por dia, ou US$ 2 por mês** | `ai_calls` |
| IA por agente (total desde 14/12) | CHALLENGER 0,210 · MAGNUS 0,173 · STRATEGIST 0,158 · ORACLE 0,039 · SUPERVISOR 0,010 · PULSE 0,007 = **US$ 0,60** | `ai_calls` |
| Por reunião (desde 16/12) | US$ 0,0015 | 0,1419 ÷ 92 |
| Por reunião do conselho | cerca de US$ 0,0375 | 24-I |
| Infraestrutura | a VPS mensal é o maior custo fixo (ver o painel da Hostinger; valores fora deste repositório público) | Hostinger |
| Custo de negociação simulado | US$ 607,93 em 21 meses sobre US$ 10.000 | seção 10 |

**Leitura:**
- **A IA já é barata** (cerca de US$ 2 por mês) e roda orientada a eventos (o conselho só é chamado com oportunidade, e o PULSE reaproveita o cache).
- O custo que pesa de verdade é o **giro de negociação**: 300 vezes o custo anual de IA.
- Na infraestrutura, o fundador deve rever as assinaturas: há uma em período de teste com **renovação automática em 14/01**, sem relação aparente com um produto privado.

**Oportunidades sem perda de qualidade** (todas dependem de autorização e ficam para depois do teste):
1. Trocar o conselho de IA (3 Sonnet e 1 Haiku) por regras, mantendo a IA só como veto (núcleo). Economia de cerca de US$ 1,7 por mês, com 0 decisões perdidas na evidência atual.
2. ORACLE: tirar da reunião de hora em hora (gasta a cota e falha à tarde) e rodar 1 vez por dia ou sob demanda.
3. Ollama: a sombra local gasta cerca de 1 h de CPU por dia sem papel na decisão. Desligar libera CPU.
4. Contêineres de pesquisa antigos (`deploy-*`, `laboratorio`): consolidar no laboratório da seção 16.

## 12. Avaliação individual dos agentes (proposta, item 12 da diretiva)
- **Agentes determinísticos:** ablação com os mesmos dados e condições da 24-J, sem custo de IA. Retirar um agente por vez e medir decisões, ordens, resultado e queda.
  - A análise do código já mostra que só TREND, VOLUME e SENTINEL entram na regra.
  - A ablação confirma isso numericamente e serve de teste de regressão.
  - Duração: uma noite de CPU na VPS ou no PC, com o pipeline de 24 agentes; minutos com o núcleo.
- **Agentes de IA:** medição **prospectiva** e gratuita. A sombra do núcleo já registra, hora a hora, a decisão só por regras ao lado da decisão da produção com o conselho. A categoria `ia` da comparação diária **é** a ablação do conselho. Ao fim de 30 dias: quantas decisões o conselho mudou e qual foi o efeito.
- **Critério de permanência:** um agente fica se (a) muda decisões **e** melhora resultado ou risco em dados não examinados, ou (b) é indispensável para segurança (SENTINEL e o motor de risco). Os demais viram informação do relatório diário, sem rodar na reunião.

## 13. Funcionalidades incompletas
1. Correções da 24-J e núcleo **não publicados** (esperam o teste e a autorização).
2. Teste semanal de restauração sem timer ativo.
3. Cópia de backup fora da VPS depende do PC do fundador.
4. ORACLE sem cota suficiente para a frequência atual.
5. Segredos compartilhados entre contêineres.
6. Acompanhamento patrimonial: só a carteira simulada (BTC e ETH) e a Testnet. **Não existe** visão do patrimônio real do fundador.
7. Relatório diário pelo Telegram existe, mas não mostra o estado dos experimentos nem da supervisão.
8. LEVIATHAN mede só a taxa da rede, por falta de fonte confiável.
9. A importação real do Supabase não foi comprovada nesta auditoria.

## 14. Percentual de conclusão (estado A do `FINAL_CHECKLIST.md`)
- **Denominador:** 17 itens indispensáveis (A1 a A17).
- **Concluídos:** A1 a A9 e A11 = **10 de 17 (59%)**. O A10 caiu para parcial porque a prova semanal não está agendada.
- **Pendentes:** A10, A12 a A17.
- Isso **não** mede rentabilidade: o estado B (estratégia validada) está em 0 de 3 critérios.

## 15. Plano de conclusão
| P | Tarefa | Evidência | Solução | Dep. | Esforço | Custo | Risco | Critério de conclusão | Autorização | Rollback |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | Renovar a VPS | vence 14/01 13:24 UTC, sem renovação automática | fundador renova; para o V3, vários meses | — | 5 min | plano atual | perda de todos os testes | vencimento além de 17/01 (ou além de 04/07 para o V3) | **sim (fundador)** | — |
| P0 | Confirmar a revogação da chave antiga | `SECURITY_AUDIT.md` | console Anthropic | — | 5 min | 0 | baixo | chave inativa | fundador | — |
| P0 | Revisar a assinatura com renovação automática em 14/01 | painel | fundador decide | — | 5 min | economia | — | decisão registrada | fundador | — |
| P1 | Iniciar o timer de restauração | sem próxima execução | `systemctl start palacio-teste-restauracao.timer` | — | 1 min | 0 | nulo | próxima execução listada | **sim** (agendamento) | `systemctl stop` |
| P1 | Cópia de backup fora da VPS e do PC | depende do PC | opção gratuita a definir (por exemplo, o Supabase existente ou outro destino já disponível) | — | 2 h | 0 se usar o que já existe | baixo | cópia diária comprovada fora | sim | desligar |
| P1 | Ablação dos determinísticos | seção 12 | script com os dados da 24-J | — | 4 h | 0 | nulo | tabela de contribuição | não (pesquisa local) | — |
| P1 | Encerrar os 30 dias da sombra do núcleo | em curso | esperar até 17/01 | VPS | — | 0 | — | relatório final de divergências | — | — |
| P2 | ORACLE diário ou sob demanda | 32 falhas | configuração | teste concluído | 1 h | reduz | baixo | 0 falhas por cota | sim | config anterior |
| P2 | Segredos por serviço | S2 | compose por serviço | teste concluído | 2 h | 0 | médio | cada contêiner só com o seu | sim | `.env` atual |
| P3 | Publicar a RC (24-J e núcleo, IA só como veto) | 0 decisões diferentes em 21 meses | `ROLLBACK_PLAN.md` §2 | teste e sombra encerrados | 1 dia | ≈ 0 (menos IA) | médio | 7 dias sem falha; estado A | **sim** | imagem em arquivo |
| P3 | Relatório diário privado completo | existe, incompleto | acrescentar experimentos, supervisão e patrimônio | P3 anterior | 4 h | 0 | baixo | mensagem diária com tudo | sim | versão atual |
| P3 | Desligar a sombra Ollama e consolidar os contêineres de pesquisa | 1 h de CPU por dia | parar serviços sem papel | teste concluído | 1 h | 0 | baixo | CPU livre | sim | `up -d` |
| P5 | Laboratório independente (H1–H5) | seção 10 | pré-registro em dados novos | dados novos acumulados | contínuo | 0 | — | relatórios pré-registrados | sim (por experimento) | — |

(P4 "preparação comercial" foi retirado do escopo pelo fundador.)

**Caminho crítico:** renovar a VPS → teste oficial e sombra do núcleo até 15–17/01 → avaliação → publicação autorizada da RC com rollback → 7 dias estáveis → **estado A declarado** (estimativa: fim de janeiro de 2027). O estado B corre em paralelo no laboratório e não tem data: depende de surgir uma vantagem em dados novos.

## 16. Estrutura de inteligência financeira pessoal (no lugar da monetização)
- **Núcleo central:** 6 módulos (dados, oportunidade, risco, capital, execução e reconciliação, auditoria). A IA é só consultiva e só pode vetar.
- **Relatório diário privado no Telegram** (já existe a base, com relatório das 00:00 e da manhã das 10:00), acrescentando:
  - o estado de cada experimento;
  - a supervisão;
  - os custos;
  - a carteira simulada;
  - mais tarde, o patrimônio.
- **Acompanhamento patrimonial:** hoje inexistente para o patrimônio real. Opções, todas exigindo autorização:
  - (a) planilha ou CSV manual;
  - (b) chaves de exchange **só de leitura**, sem negociação, sem saque e restritas por IP.
  - A análise de risco reutiliza o motor e as medidas existentes: queda, exposição, cenários do MULTIVERSE.
- **Laboratório independente:** a imagem `palacio-pesquisa`, já existente, roda sem rede. Dados separados em **examinados** (até 15/12/2026) e **novos** (a partir de 16/12/2026); hipótese nova só com pré-registro e só em dados novos.

## 17. Ações possíveis sem interferir na produção
- Ablação dos agentes determinísticos (local, sem custo).
- Especificar o relatório diário completo e o módulo de patrimônio (documento).
- Preparar o pré-registro do laboratório com H1–H5.
- Acompanhar a sombra e os testes (só leitura).

## 18. Ações que exigem autorização do fundador
1. Renovar a VPS (e por quanto tempo).
2. Revisar a assinatura que renova sozinha em 14/01.
3. Confirmar a revogação da chave antiga.
4. Iniciar o timer de restauração.
5. Escolher o destino do backup fora da VPS.
6. Publicar a RC depois do teste.
7. Mudar o ORACLE, a Ollama e os contêineres de pesquisa.
8. Segredos por serviço.
9. Fonte do patrimônio real.
10. Desligar a execução automática da Testnet no fim da janela.

## 19. Evidências e limitações desta auditoria
- **Evidências:** consultas de leitura ao banco (`audit`, `ai_calls`, `agent_state`, `memory`, `telegram_saida`), systemd, Docker, registros, código do backend (c502a0d) e do frontend implantado (82f58e3), painel da Hostinger (leitura) e relatórios V4, 24-I, 24-J e 24-K.
- **Limitações:**
  - Não fiz login na Central nem no Supabase.
  - Não testei a interface no celular (só verifiquei no código que existem layouts responsivos).
  - "Utilidade" foi medida como efeito sobre decisões, não como qualidade da informação.
  - A janela de produção observada tem só 2 dias.

## 20. Parecer técnico final
O Palácio é **tecnicamente sólido e autônomo**: roda sozinho, é auditável, tem recuperação comprovada e custo de IA mínimo. Mas é **excessivamente complexo para o que decide**: 24 agentes, dos quais 3 sustentam todas as decisões, com resultado idêntico ao de 6 módulos. E **não tem vantagem financeira**: o sinal atual é estatisticamente equivalente a entradas aleatórias antes dos custos. O produto privado pode ser concluído (estado A) no fim de janeiro, **se a VPS for renovada**. A rentabilidade (estado B) continua sem prova e só pode vir de pesquisa nova, pré-registrada, em dados ainda não vistos. Dinheiro real segue não recomendado.

## Respostas objetivas
| Pergunta | Resposta |
|---|---|
| A VPS está conectada? | **Sim.** Mas vence em 14/01/2027 13:24 UTC, sem renovação automática. |
| Os 24 agentes existem? | **Sim**, 24 no código e no banco. |
| Os 24 agentes estão funcionando? | **23 sim** (19 contínuos e 4 sob demanda); o **ORACLE falha parcialmente** (cota de tokens). |
| A IA está integrada? | **Sim** (Anthropic, cerca de US$ 0,07 por dia), mas **mudou 0 decisões** até hoje. |
| O sistema funciona sem o computador do fundador? | **Sim.** Só a cópia de backup fora da VPS depende do PC. |
| Os agentes produzem resultados úteis? | **3 de 24** influenciam decisões; os demais só informam. |
| O frontend mostra informações reais? | **Sim** no modo normal (API com login); o modo demonstração é rotulado como fictício; a animação 3D não indica trabalho. |
| Os testes estão íntegros? | **Sim.** Ressalvas: o timer de restauração não iniciado e o risco de o teste oficial terminar inconclusivo. |
| O produto está pronto para comercialização? | **Fora do escopo** (produto privado). Para uso pessoal: 10 de 17 itens do estado A. |
| Existe rentabilidade líquida comprovada? | **Não.** Expectativa bruta igual a zero; líquida negativa com significância. |
| Cinco maiores impedimentos | (1) nenhuma vantagem estatística; (2) VPS vence antes do fim dos testes; (3) teste oficial tende a ser inconclusivo (0 operações em 2 dias); (4) correções e núcleo só podem ser publicados depois do teste; (5) complexidade sem valor medido (21 agentes sem efeito na decisão; ORACLE falhando). |
| Caminho mais rápido para concluir o produto | Renovar a VPS → esperar 15–17/01 → publicar a RC com rollback → 7 dias estáveis → estado A. Pesquisa de rentabilidade em paralelo, só com dados novos. |

---

# Complemento 24-L — Capital de R$ 500 e meta aspiracional (17/12/2026)

> **Premissas do fundador:** capital inicial de R$ 500; objetivo de longo prazo acima de R$ 10.000 de lucro líquido por mês. A meta é **aspiracional** e não vira obrigação dos agentes.
> **Proibições respeitadas:** sem alavancagem, sem aumento de risco, sem projeção inventada, sem tocar nos testes, sem operação real, sem custo novo.
> **Método:** `research/fase24/patrimonio_24l/simulador_patrimonial.py` só **reamostra resultados já medidos**: as 429 operações, os anos da hipótese B do V4, os meses do BTC e a Selic. São 10.000 caminhos. Saída em `RESULTADO_PATRIMONIAL_24L.json`.
> Dólar: PTAX de 17/12 = R$ 5,7256. Selic anualizada: 13,65% (Banco Central, série 4189, 12/2026).

## C1. Simulador patrimonial (R$ 500)
- Entradas: capital, custo fixo mensal, cenário e horizonte.
- Saídas: mediana, faixa de 5% a 95%, probabilidade de perda, probabilidade de ruína (patrimônio ≤ R$ 50) e queda máxima.
- O simulador está pronto para ser o motor do painel patrimonial (C9). Não gera nenhuma projeção própria.

## C2. Viabilidade econômica com custos
| Custo | Valor mensal | % de R$ 500 |
|---|---|---|
| VPS atual | ≈ R$ 109 | 21,8% |
| Domínios (rateio anual) | ≈ R$ 43 | 8,7% |
| IA (≈ US$ 2) | ≈ R$ 11 | 2,3% |
| **Fixo mínimo para manter a operação atual** | **≈ R$ 164** | **32,8% ao mês** |
| Negociação (taxas e deslizamento, ritmo atual) | ≈ 0,28% do capital ao mês | — |

- **Para empatar, a carteira precisaria render 32,8% ao mês só para pagar a infraestrutura**, ou seja, cerca de 3.000% ao ano. Nenhum resultado medido em nenhuma fase chega perto: o melhor descritivo, a B reprovada, dá cerca de 9,7% ao ano.
- **Limite mínimo de ordem da corretora:**
  - BTCUSDT e ETHUSDT exigem pelo menos **5 USDT por ordem** (consultado na API pública da Binance).
  - O sistema aloca cerca de 4,7% do patrimônio por operação (mediana das 429 operações). Com R$ 500 (≈ US$ 87), isso dá **≈ US$ 4,1, abaixo do mínimo: as ordens seriam recusadas.**
  - Para operar com o dimensionamento atual, o capital mínimo técnico é de cerca de US$ 106 (≈ R$ 610). Aumentar o tamanho da posição para caber no mínimo seria aumentar risco, o que está proibido.

## C3. Impacto dos custos fixos sobre pequeno capital
- O custo fixo independe do capital, então pesa na proporção inversa dele.

  | Capital | Custo fixo em % ao ano |
  |---|---|
  | R$ 500 | ≈ 393% |
  | R$ 10 mil | ≈ 19,7% |
  | R$ 100 mil | ≈ 2% |
  | R$ 1 milhão | ≈ 0,2% |

- **Abaixo de cerca de R$ 20 mil, nenhuma estratégia já medida cobre a infraestrutura.** Por isso, com pequeno capital, a infraestrutura deve ser tratada como **custo de pesquisa pessoal**, pago fora da carteira, e não como custo da carteira.

## C4. Simulações de crescimento (todas já medidas; nenhuma é projeção)
Faixa 5% a 95% entre parênteses.

| Cenário | 12 meses, custo pago fora | 36 meses, custo pago fora | Custo pago pelo capital |
|---|---|---|---|
| 429 operações, líquido (sistema atual) | R$ 480 (465–495); perda em 98% dos caminhos | R$ 441 (418–466); perda em 100% | **ruína em ~3 meses em 100%** |
| 429 operações, **sem custos** (teórico, inalcançável) | R$ 496 (481–512); perda em 65% | R$ 489 (463–516) | ruína em 100% |
| Hipótese B do V4 (**reprovada**, dados examinados, otimista) | R$ 548 (512–591) | R$ 660 (585–749) | ruína em 100% |
| BTC comprar e manter (03/2025 a 12/2026) | R$ 356 (159–751); perda em 77% | R$ 176 (48–653); perda em 91% | ruína em 100% |
| Renda fixa (Selic 13,65%, sem IR) | R$ 568 | R$ 734 | ruína em 100% |
| Caixa | R$ 500 | R$ 500 | ruína em 100% |

**Leitura:**
- No período medido, **a renda fixa supera todos os cenários de mercado**, inclusive o melhor descritivo (B), que nem foi aprovado.
- **Cenário negativo:** o sistema atual perde dinheiro com quase certeza, só por causa dos custos de negociação.

## C5. Risco de perda integral
- **Custo fixo pago pelo capital:** a perda é praticamente integral (≤ R$ 50) em **100% dos caminhos de todos os cenários**, em cerca de 3 meses, inclusive com renda fixa ou caixa. O risco aqui é **estrutural, não de mercado**.
- **Custo pago fora:**
  - estratégia atual: ruína 0% (a camada de risco limita a exposição), mas perda de 12% em 36 meses (mediana);
  - BTC sem proteção: 7,7% de chance de perder 90% em 36 meses, com queda mediana de 75%.
- **Conclusão:** com R$ 500, o maior risco de perda integral é **pagar a infraestrutura com o capital**.

## C6. Agentes contra benchmarks apropriados
| Período | Sistema (agentes) | BTC | ETH | Caixa | Renda fixa |
|---|---|---|---|---|---|
| 03/2025 a 12/2026 (429 operações) | **−7,4%** (líquido; −1,4% bruto) | −47,2% | −37,7% | 0% | positiva (Selic de 2 dígitos) |
| 2021–2026, V4 (laboratório, não é o sistema) | B +74,5% / D +24,1% (reprovadas) | +50,7% (queda −77%) | — | 0% | não consultada para o período |

- O sistema perdeu **menos** que BTC e ETH porque ficou quase sempre fora do mercado (exposição de cerca de 5% por posição).
- Isso é **proteção de capital, não habilidade**: perdeu para o caixa e para a renda fixa.
- **O benchmark correto para um investidor pessoal em reais é a renda fixa**, não o BTC.

## C7. Contribuição financeira individual dos 24 agentes
| Agente(s) | Contribuição financeira medida | Evidência |
|---|---|---|
| TREND | **todo o resultado**: −US$ 135,58 bruto e −US$ 743,51 líquido em 429 operações | único sinal de entrada e saída |
| VOLUME, SENTINEL | bloqueios; o efeito isolado **ainda não foi medido** (proposta de ablação na seção 12) | regra da 24-J |
| Motor de risco (não é agente) | limitou a queda: −18% contra −41% sem a camada (V4) | `RESULTADO_V4.md` |
| Os outros 21 (incluindo os 6 de IA) | **US$ 0,00**: o núcleo sem eles tomou as mesmas 31.440 decisões em 21 meses | `COMPARACAO_24J.json` |
| 6 agentes de IA | custo de ≈ US$ 0,60 desde 14/12, sem nenhuma decisão alterada | `ai_calls`, 24-I |

## C8. Estratégias negativas antes dos custos
- **TREND de 1 h (a estratégia em produção):** expectativa bruta de −0,068% por operação (IC 95% inclui zero); não é melhor que entradas aleatórias.
- **NEURAL:** acerto de 44,4% contra taxa base de 58%, **pior que o palpite ingênuo** (é informativo, não opera).
- **V4 A e C:** negativas **depois** dos custos (−5,7% e −2,8%). A C perde mesmo acertando 60%. A separação bruto/líquido por hipótese não está gravada no resultado do V4 e **não foi reprocessada** (fase sem otimização).

## C9. Proposta de painel patrimonial (não implementar agora)
- **Fonte:** carteira simulada (`/api/portfolio`, `/historico`) e, no futuro e só com autorização, patrimônio real por chave só de leitura ou planilha.
- **Indicadores:**
  - patrimônio total em R$ e US$;
  - lucro líquido acumulado e do mês;
  - **custos acumulados separados**: negociação, infraestrutura e IA;
  - queda máxima e queda atual;
  - exposição;
  - comparação com caixa, renda fixa e BTC;
  - **distância até o empate** (custo fixo contra lucro);
  - progresso descritivo da meta, sem prometer data.
- **Entrega:** tela no frontend existente e linha no relatório diário do Telegram, ambos **só de leitura**.

## C10. Viabilidade da meta de R$ 10.000/mês líquidos
Aritmética, não é projeção.

| Rendimento anual suposto | Capital necessário | Anos sem aporte | Aporte de R$ 500/mês | R$ 1.000/mês | R$ 3.000/mês |
|---|---|---|---|---|---|
| Renda fixa (13,65%, sem IR) | ≈ R$ 894 mil | **nunca** (o custo fixo consome o capital) | 26 anos | 20 anos | 12 anos |
| 10% ao ano | ≈ R$ 1,22 milhão | nunca | 36 anos | 27 anos | 16 anos |
| B descritivo (≈ 9,7% ao ano, **reprovado**) | ≈ R$ 1,25 milhão | nunca | 37 anos | 27 anos | 16 anos |

(Os aportes já descontam R$ 164 por mês de custo fixo.)

**Conclusões:**
- **Sem aportes, a meta é inatingível** com qualquer rendimento já observado: o custo fixo é maior que o rendimento de R$ 500.
- **Com aportes, o caminho é poupar, não negociar.** Mesmo com renda fixa e R$ 3.000 por mês, são cerca de 12 anos. A estratégia de negociação atual **afasta** a meta (rendimento líquido negativo).
- Chegar mais rápido exigiria rendimentos que nenhuma pesquisa do projeto demonstrou, ou alavancagem e risco maior, **ambos proibidos e não recomendados**.

## Recomendações (dependem de autorização; nada foi alterado)
1. **Não operar R$ 500 com o sistema atual:** a expectativa líquida é negativa e as ordens ficariam abaixo do mínimo da corretora.
2. Tratar a infraestrutura como custo de pesquisa pessoal, separado do capital, e avaliar reduzi-la depois dos testes. Exemplos: rever o plano da VPS, os domínios e a assinatura em teste que renova sozinha em 14/01.
3. Usar a renda fixa como benchmark oficial do painel.
4. Manter o laboratório buscando vantagem **só em dados novos**. Qualquer capital real só depois de critérios pré-registrados cumpridos e autorização expressa.
