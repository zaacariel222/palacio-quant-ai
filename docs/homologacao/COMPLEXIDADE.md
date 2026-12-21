# Redução da complexidade: o que sobra, o que custa e o que dá para cortar sem perder um agente

> Somente simulação. Nenhuma chamada paga, nenhuma rede, pipeline oficial intocado, **nenhum dos 24 agentes removido ou alterado**. Números marcados "medido" saíram de scripts novos e reprodutíveis desta rodada; os demais vêm de documentos existentes, citados.
> Reprodução (local, sem rede):
> `PYTHONPATH=src python research/homologacao/medir_complexidade.py` -> `docs/homologacao/dados/complexidade.json`
> `PYTHONPATH=src:tests python research/homologacao/medir_tempo_agentes.py` -> `docs/homologacao/dados/tempo_agentes.json`
> Medido em um PC de desenvolvimento (Windows, Python 3.12). Tempos variam de uma execução para outra (medi duas vezes: importação de `palacio.api.app` 1,30 s e 1,14 s).

## 1. Conclusão primeiro

1. **Duplicação de código é pequena.** A análise estática (funções com ≥ 25 nós de AST, corpo normalizado, sem nome nem docstring) encontrou **4 grupos** de funções iguais entre 1.602 funções: nada que justifique uma refatoração dirigida pela duplicação.
2. **Há muito código que o serviço de produção não importa.** Seguindo imports estáticos a partir dos pontos de execução conhecidos (API, serviço, pipeline, Telegram, vigia, backup, CLI da corretora, relatórios, sombra), **69 dos 182 módulos (8.615 de 24.921 linhas, 34,6%)** não são alcançados. São, em sua maioria, camadas de pesquisa, avaliação e experimento (`coletivo`, `cognicao`, `verificacao`, `mega_brain`, `aprimoramento`). Isso é **indício**, não prova: import dinâmico (`importlib`) não é seguido, e esse código é usado por testes e scripts de pesquisa.
3. **O custo de processamento dos 24 agentes é desprezível; o custo de IA é o que pesa, e não muda decisões.** Um ciclo de 1 ativo leva ~118 ms com os 24 agentes (medido); 70% disso é um único agente (MULTIVERSE, 82,5 ms). Já as chamadas de IA somaram US$ 0,137 em 36 h (67 chamadas) com **0 decisões mudadas**.
4. **Nenhuma otimização foi implementada.** Todas as que dão ganho real mexem no pipeline, no gateway de IA ou na lista de agentes, que são código oficial e congelado durante o teste oficial. A regra desta rodada era implementar apenas o que fosse demonstrável por teste, atrás de flag desligada e sem alterar o pipeline oficial; nenhuma candidata atende às três condições ao mesmo tempo. Ficam propostas pré-registradas (seção 6).

## 2. Tamanho e estrutura (medido)

| Item | Valor |
|---|---|
| Módulos `src/palacio` | 182 (24.921 linhas; 1.602 funções) |
| Testes | 93 arquivos em `tests/` (15.478 linhas) |
| Maior módulo | `exchange/contas_testnet.py`, 1.655 linhas; depois `service.py` 702, `desempenho_ia.py` 696, `telegram_bot.py` 680, `resiliencia/soak.py` 657, `api/app.py` 583 |
| Maiores pacotes por linhas | raiz 5.157; `coletivo` 2.539; `exchange` 2.123; `mega_brain` 2.108; `resiliencia` 1.842; `cognicao` 1.339 |
| Módulos versionados lado a lado (`*_v2`, `*_v3`) | 9 arquivos, 1.150 linhas (`neural_v2/v3`, `trend_v2/v3`, `volume_v2/v3`, `instrucoes_v2`, `prompts_v2`, `calculo_v2`) |
| Nomes de função repetidos em ≥ 3 módulos (exceto `main`, `get`, `post`, `run`, dunders, `test*`) | 50 nomes, em geral genéricos (`chat`, `check`, `analisar`, `carregar`, `historico`); é convenção de nome, não duplicação de lógica |

### Funções duplicadas (análise estática)

| Grupo | Arquivos | Observação |
|---|---|---|
| `auth_failed` e `falhou` | `api/app.py`, `api/testnet_rotas.py` | dois manipuladores de exceção idênticos (devolvem `{detail, code}` com o status do erro); duplicação real, trivial |
| `_decimal` e `_dec` | `verificacao/calculadora.py`, `verificacao/calculo_v2.py` | conversão decimal repetida entre a calculadora e sua v2 |
| `patch` e `teste_de_reproducao` | `autonomo/engenheiro.py` | **falso positivo**: dois métodos de um protocolo (`...`) com a mesma assinatura |
| `sanitizar` e `limpar` | `autonomo/engenheiro.py`, `resiliencia/segredos.py` | a mesma linha (`SEGREDO.sub("[oculto]", texto)[:limite]`) em dois módulos (o `engenheiro.py` usa o `SEGREDO` de `resiliencia/segredos.py`); unificar é trivial, mas é código de segurança: só com revisão |

Limite do método: só vê duplicação exata de estrutura. Duplicação "parecida mas não igual" (por exemplo, as 3 famílias `*_v2`/`*_v3`) não aparece aqui e foi julgada pelos nomes e tamanhos.

### Módulos não alcançados por import estático

| Pacote | Módulos | Linhas |
|---|---|---|
| `coletivo` | 20 | 2.535 |
| `cognicao` | 12 | 1.338 |
| `mega_brain` | 8 | 1.201 |
| `verificacao` | 10 | 1.025 |
| `resiliencia` | 3 | 993 |
| `aprimoramento` | 9 | 839 |
| `autonomo` | 3 | 298 |
| `homologacao` | 2 | 256 |
| `orchestrator` (`cycle.py`) | 1 | 109 |
| raiz | 1 | 21 |
| **Total** | **69** | **8.615** |

Isso inclui os módulos novos desta e das rodadas de homologação (`ciclo_aprendizado`, `avaliacao_agentes`, `comparacao_memoria`), que são, por desenho, ferramentas de medição fora do caminho de produção. `orchestrator/cycle.py` (109 linhas) é o único candidato a código morto *dentro* do núcleo; **NÃO VERIFICADO** (precisa conferir se alguma rota o usa dinamicamente) e não foi tocado.

## 3. Importação e tempo de execução (medido)

| Item | Valor |
|---|---|
| Importar `palacio.api.app` | 1,14 a 1,30 s (FastAPI sozinho: ~0,67 s; `palacio.service`: ~0,22 s, dos quais numpy ~0,11 s) |
| Importar `palacio.service` | 0,71 a 0,80 s |
| Importar `palacio.orchestrator.pipeline` | ~0,68 s |
| Importar `palacio.coletivo.fichas` | 0,39 a 0,43 s (puxa `agents.registry` e `pydantic`) |
| Um ciclo completo, 1 ativo, 24 agentes, regras, mercado falso | **117,8 ms** (média de 3 ciclos, medido) |
| Maior consumidor por agente (trabalho dentro do ciclo) | MULTIVERSE 82,6 ms; NEURAL 28,5 ms; ORACLE 4,6 ms; PULSE 2,9 ms; CHRONOS 2,2 ms; todos os outros ≤ 0,9 ms |

Leitura: o ciclo roda uma vez por hora por ativo. Mesmo que MULTIVERSE e NEURAL fossem cortados, a economia seria ~110 ms por hora de CPU. **Não há problema de desempenho a resolver.** O consumo de memória (57 a 105 MB por processo) está em `CUSTOS_E_MEMORIA.md` e não foi repetido. Limites: um ciclo, um ativo, sem IA, sem rede; o tempo real com 2 ativos e IA ligada **NÃO VERIFICADO** nesta rodada.

## 4. Agentes redundantes (a partir da ablação 24-X, sem repetir a medição)

Fonte: `research/fase24/conclusao_24x/CONTRIBUICAO_24_AGENTES.md` e `RESULTADO_AGENTES.json` (2.928 ciclos; "retirar" = relatório vira `sem_dados`).

| Situação | Agentes | Evidência |
|---|---|---|
| Alteram decisão por código | TREND, SENTINEL, CHALLENGER, MAGNUS (VOLUME só no modo de regras, desligado em produção) | 649 decisões diferentes ao retirar TREND, CHALLENGER ou MAGNUS (regras); 537 na simulação de produção |
| **Redundantes (exercitado)** | GUARDIAN, CAPITAL | 0 de 2.928 diferenças, inclusive com queda de 15% injetada: o motor de risco vetou 60/60 sem eles |
| **Sem efeito medido nas decisões** | os outros 15 classificados "desconhecida" mais EXECUTOR, AUDITOR e ATLAS (operacionais, 0 diferenças) | 0 diferenças; "desconhecida" é falta de medida, **não** prova de inutilidade |
| Núcleo equivalente | TREND, VOLUME, SENTINEL + risco independente (6 módulos) | mesmas 31.440 decisões que os 24 em 21 meses (`RELATORIO_24L.md`) |

O que isto permite concluir: para **decisões**, 21 agentes não têm efeito medido. O que **não** permite: que sejam inúteis para explicação, auditoria, ata ou para o painel do fundador (função de transparência que ninguém medeu), nem que o conselho de IA nunca teria valor com informação nova. Por isso a recomendação é **preservar os 24** e reduzir custo e superfície onde o efeito é zero (seção 6).

## 5. Chamadas de IA sem valor mensurável

Fonte: `docs/fase-24/AUDITORIA_24I.md` (36 h, 72 reuniões, 0 ordens), `RELATORIO_24L.md`, `CUSTOS_E_MEMORIA.md`.

| Agente de IA | Chamadas (36 h) | Custo (US$) | Decisões mudadas |
|---|---|---|---|
| ORACLE | 43 | 0,0218 | 0 |
| PULSE | 12 | 0,0032 | 0 |
| SUPERVISOR | 3 | 0,0019 | 0 |
| CHALLENGER | 3 | 0,0418 | 0 |
| STRATEGIST | 3 | 0,0327 | 0 |
| MAGNUS | 3 | 0,0359 | 0 |
| **Total** | **67** | **0,1373** | **0** |

* O trio CHALLENGER + STRATEGIST + MAGNUS (Sonnet) é US$ 0,1104 do total, **80,4%**, em 9 chamadas; ORACLE + PULSE (Haiku) fazem 55 chamadas por US$ 0,025.
* O PULSE objetou em 72 de 72 reuniões e o ORACLE ficou sem orçamento em 19 de 72: ruído sem efeito.
* Economia possível ao tirar o conselho do laço de decisão: ~US$ 1,7 por mês segundo `RELATORIO_24L.md`; extrapolando o gasto medido do trio Sonnet (US$ 0,1104 em 36 h) dá ≈ US$ 2,2/mês — as duas estimativas não foram reconciliadas; o gasto total é ~US$ 2,8 por mês projetado, ~10% do custo fixo (`AUDITORIA_24I.md`). **O ganho em dinheiro é pequeno; o ganho é simplicidade e reprodutibilidade.**
* Ressalva que impede de declarar a IA "inútil": 0 decisões mudadas em amostras de 3 a 14 reuniões do conselho. A amostra é pequena e o período foi de mercado em queda, quando regras e IA concordam em WAIT. **Evidência de ausência de efeito: Parcial.**
* Custo de 15/12 (US$ 0,454) **segue não explicado** (`CUSTOS_E_MEMORIA.md`).

## 6. Otimizações experimentais propostas (nenhuma aplicada)

Cada uma preserva os 24 agentes (o agente continua existindo e produzindo relatório; muda quando ou como). Todas só depois do teste oficial (fim mínimo 15/01/2027) e com autorização, porque tocam código oficial. Critérios fixados agora.

| # | Proposta | O que muda | Ganho esperado | Critério de aceitação (fixado antes) | Risco |
|---|---|---|---|---|---|
| O1 | Conselho de IA (CHALLENGER, STRATEGIST, MAGNUS) só como veto, decisão por regras (ideia já registrada em `RELATORIO_24L.md`) | chamadas de IA | até ~US$ 1,7–2,2/mês (duas estimativas, não reconciliadas) | em sombra, ≥ 30 dias: 0 compras que o conselho teria vetado e as regras permitiram, e vice-versa; custo de IA cai ≥ 70% | médio (muda quem decide) |
| O2 | ORACLE e PULSE com resumo numérico por regra e narrativa de IA só 1×/dia fora da decisão | 55 de 67 chamadas | ~US$ 0,02 por 36 h | 0 diferença nas decisões; relatório diário continua gerado | baixo |
| O3 | Cache do MULTIVERSE e do NEURAL quando a vela e a carteira não mudaram desde o ciclo anterior | ~110 ms por ciclo | irrelevante em custo; só reduz CPU | saída idêntica byte a byte em 1.000 ciclos | baixo, ganho desprezível: **não recomendo** |
| O4 | Unificar `_decimal`/`_dec` e `auth_failed`/`falhou` | ~60 linhas | manutenção | testes existentes passam sem alteração | baixo; **não** unificar `sanitizar`/`limpar` sem revisão de segurança |
| O5 | Mover para fora de `src/` (ou marcar como `research`) os 69 módulos não alcançados | 8.615 linhas | imagem menor, menos superfície | `pytest` completo igual; nenhum import de produção quebra | médio (testes e scripts dependem deles) |
| O6 | Portão de oportunidade: "BUY e (virada **ou** objeções resolvidas)" (`AUDITORIA_24I.md` §3.2) | gatilho do conselho | mais análises, mais custo de IA | **não é redução de custo**; listado só porque a auditoria o registrou | afeta comportamento: só com pré-registro |

Prioridade por benefício/risco: **O2 e O1** (único ganho real), depois O5 (limpeza). O3 e O4 não valem o trabalho. O6 não é redução de complexidade.

## 7. O que não foi possível medir
* Consumo de memória e vazamento ao longo de dias em Linux/Docker (**NÃO VERIFICADO**).
* Tempo real do ciclo com IA ligada e 2 ativos.
* Se algum módulo "não alcançado" é usado por import dinâmico em produção.
* Valor de transparência (ata, auditoria) dos 21 agentes sem efeito nas decisões.
