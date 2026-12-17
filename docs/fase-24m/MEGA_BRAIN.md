# Fase 24-M — Mega Brain: ORACLE, conselho, IA local e memória

Tudo nesta fase roda **isolado** em `src/palacio/mega_brain/` e `research/fase24/mega_brain_24m/`. Nenhum módulo
oficial (worker, API, núcleo, executor, motor de risco) importa `mega_brain`; há teste que verifica isso
(`test_conselho_nao_toca_no_executor`). Nenhuma chamada paga de IA foi feita: a IA é sempre um analisador falso
nos testes, e as comparações usam respostas **já registradas** na produção.

## 1. ORACLE — correção isolada (`oracle_otimizado.py`)

### Causa da falha diária (medida na 24-L, reproduzida aqui)
- Uma chamada **por ativo** (BTC e ETH) com as **mesmas 12 manchetes**, ≈ 3.951 tokens cada.
- O cache só acerta quando a lista de manchetes é idêntica; como entra 1–2 manchete nova por hora, quase nunca acerta.
- Cota de 100 mil tokens/dia esgota depois de 25 chamadas, entre 14 h e 15 h UTC. Daí em diante: falha até meia-noite.

### O que a versão otimizada faz
| Requisito | Implementação |
|---|---|
| Deduplicação | identificador por URL sem parâmetros ou por palavras do título; similaridade de trigramas ≥ 0,72 junta reescritas da mesma notícia e soma as fontes |
| Análise compartilhada BTC/ETH | **uma** chamada por hora para os dois ativos; a IA marca a que ativo cada notícia se refere |
| Análise específica por ativo preservada | `sintese(symbol)` filtra só as notícias do ativo (ou de mercado geral) e reporta quantas são específicas |
| Cache com validade | cada análise vale 12 h; notícia com mais de 24 h nem entra |
| Notícias já processadas | só itens novos vão para a IA; sem notícia nova, **nenhuma chamada** |
| Controle por agente e ritmo diário | `OrcamentoDistribuido`: libera a cota proporcionalmente à hora do dia (+2 h de folga); madrugada não consome a cota da tarde |
| Monitoramento de tokens | `estado()`: cota, usados, restantes, liberado agora, projeção de fim de dia, recusas por ritmo |
| API indisponível | disjuntor: 2 falhas seguidas ⇒ pausa crescente (5 min até 6 h); enquanto isso, a triagem por regras cobre as notícias, marcada como tal |
| Sem chamada redundante / sem resposta pela metade | resposta incompleta (falta item do lote) é rejeitada inteira |
| Nunca reutilizar informação vencida | análise vencida é descartada e contada (`vencidas_descartadas`) |

### Evidência (replay com as 112 reuniões reais de 15–17/12; `RESULTADO_ORACLE.json`)
O modelo antigo reproduz **exatamente** a produção nos dias completos:

| Dia | Produção: falhas | Replay antigo: falhas | Última chamada ok |
|---|---|---|---|
| 16/12 | 19 | **19** | 14:00 |
| 17/12 | 13 | **13** | 15:00 |

O modelo novo, nas mesmas reuniões e nas mesmas manchetes:

| Cenário de tokens | Chamadas | Tokens (3 dias) | Economia | Pior dia | Falhas | Adiadas pelo ritmo |
|---|---|---|---|---|---|---|
| estimativa padrão | 50 | 97.295 | **64,8%** | 40.770 | **0** | 0 |
| pessimista (2× por item) | 50 | 126.590 | 54,2% | 51.620 | **0** | 0 |
| pessimista (base alta) | 50 | 191.590 | 30,7% | 80.220 | **0** | 0 |

- O modelo antigo gastou 276.570 tokens **e ainda deixou 32 reuniões sem ORACLE**. O novo cobre as 112.
- **Orçamento não aumentado:** a cota continua 100 mil tokens/dia; o pior dia fica abaixo dela em todos os cenários.
- **Limitação:** os tokens do modelo novo são **estimativas** (o prompt em lote nunca foi enviado à API, por
  regra desta fase). A primeira medição real só pode acontecer com autorização, depois do teste oficial.

## 2. Triagem local sem IA paga (`triagem_local.py`, `RESULTADO_TRIAGEM.json`)
Comparação com as 78 respostas **históricas** do Haiku (nenhuma chamada nova):

| Medida | Resultado |
|---|---|
| Sinal devolvido pelo Haiku | **WAIT em 78 de 78** — o ORACLE nunca trouxe sinal direcional |
| Títulos distintos / duplicatas semânticas | 188 / 1 (as fontes RSS quase não repetem notícia com outro texto) |
| Manchetes citadas no resumo do Haiku | 56 |
| Dessas, quantas a triagem por regras põe entre as 3 mais relevantes | 21 (**37,5%**; ao acaso seriam 25%) |
| Assuntos do resumo do Haiku que as regras também detectam | **96,4%** |

Leitura: as regras reconhecem **os assuntos** quase sempre, mas escolhem as **manchetes principais** de forma
diferente do Haiku (só um pouco melhor que o acaso). Como o Haiku nunca produziu sinal, **não há perda de decisão
medida** ao usar regras; há perda de resumo em linguagem natural. Dedup semântica rendeu pouco aqui porque o problema
real era repetir as **mesmas** manchetes a cada hora e a cada ativo, e isso o identificador resolve.

## 3. IA local — viabilidade
| Recurso | VPS de produção | PC de desenvolvimento |
|---|---|---|
| CPU | 2 vCPU (carga 0,06–0,09) | Ryzen 5 7520U, 8 threads |
| Memória | 7,9 GB (≈ 6,0 GB livres) | 7,3 GB |
| GPU | nenhuma | Radeon integrada (512 MB) |
| Modelo instalado | qwen2.5:3b no Ollama (sombra da 24-K) | **nenhum** (Ollama não instalado) |

Sombra local existente (24-K, qwen2.5:3b, 56 rodadas por papel, só leitura dos registros):

| Papel | Respostas válidas | Números inventados | Tempo médio |
|---|---|---|---|
| SUPERVISOR | 51/56 | 0 | 200 s |
| CHALLENGER | 32/56 | 0 | 191 s |
| STRATEGIST | 53/56 | 1 | 88 s |
| MAGNUS | 49/56 | 1 | 108 s |

- A concordância com a decisão oficial é igual à taxa de resposta válida, porque a decisão oficial foi **sempre
  WAIT**: isso **não prova** qualidade.
- Com 2 vCPU, cada papel leva 1,5–3,5 min; um conselho completo levaria ≈ 10 min por hora, disputando CPU com o
  teste oficial. **Nenhum experimento novo foi rodado na VPS** (proibido nesta fase) e **nenhum modelo foi baixado
  no PC** (download exige autorização).
- Para as tarefas pedidas (classificação, resumos, dedup semântica, tópicos, repetição), a comparação feita mostra
  que **métodos determinísticos já cobrem o essencial** (assuntos 96%, dedup por identificador). O ganho de um
  modelo local ficaria no resumo em linguagem natural, que hoje não altera nenhuma decisão.
- **Conclusão:** IA local é viável só como tarefa de fundo lenta (resumo diário), não no ciclo horário. NÃO VERIFICADO
  em hardware próprio sem autorização para baixar um modelo.

## 4. Memória experimental estruturada (`memoria.py`)
SQLite **somente acréscimo** (gatilhos do banco abortam UPDATE e DELETE) com cadeia de hashes por tabela.

| Proteção pedida | Como é garantida | Teste |
|---|---|---|
| Vazamento de informação futura | resultado só pode ser gravado depois do horizonte; consultas recebem `ate` e só veem o que já era conhecido | `test_memoria_sem_vazamento_e_sem_reescrita` |
| Mudança retroativa de previsão | id único; UPDATE/DELETE bloqueados pelo banco; cadeia de hashes | idem |
| Repetir erro conhecido | `erros_conhecidos(assinatura)`: ≥ 10 casos com acerto ≤ 40% vira argumento contrário no conselho | `test_conselho_veto_de_protecao_e_memoria_de_erro` |
| Informação desatualizada | evidências têm validade; `evidencias_validas(ate)` | `test_memoria_evidencia_vencida...` |
| Excesso de confiança | `calibracao` (Brier por agente) | idem |
| Sobreajuste | hipótese registra critério de aceitação e rejeição antes; só conta previsões posteriores ao registro; dados até ≤ registro | `test_memoria_hipotese_criterio_fixo...` |

Tabelas: hipóteses, previsões, resultados, evidências (com fonte e confiabilidade), divergências entre agentes,
custos de processamento e lições. **Nenhuma alteração automática de produção**: a memória só informa o conselho
experimental.

## 5. Conselho experimental e comparação A/B/C/D
Regra (pré-registrada, hash d24efe73…): APOIAR somente sem vetos, com ≥ 3 famílias a favor e nenhuma contra; caso contrário ABSTER.
SENTINEL e GUARDIAN são vetos independentes que a maioria não supera. Resultado: ver `VALIDACAO.md` e `CAMPEONATO_ARQUITETURAS.md`.
Mecanismos avaliados: comunicação estruturada (Ata), memória compartilhada (SQLite encadeado), contestação por família, verificação
de evidências (prompts v2: números devem existir na entrada), detecção de contradições (475) e de consenso artificial (111), aprendizado
controlado (só consulta histórico anterior ao instante), registro de erros, abstenção (1.620 ABSTER), supervisão de risco independente.
**Funcional? Sim, como simulação** (testes passam, nunca conectado ao executor). **Útil? Não provado**: não supera o núcleo com significância e a calibração é pior que o acaso.
