# Aprendizado com erros — experimento A/E e pipeline de métricas (homologação, missão 4)

Branch `claude/hml-inteligencia-agentes`. Sem chamada paga, sem rede, sem dinheiro real. Critérios, itens, `protocolo.json` e holdout **não foram alterados**.

## 1. Declaração obrigatória

> **aprendizado NÃO demonstrado.**
> Nenhum agente aprendeu nada comprovadamente. O experimento pago real **não foi executado**. Executá-lo exige autorização do fundador com o custo informado antes (limites: US$ 0,50 por dia e US$ 5 por mês). O que esta entrega prova é que o **instrumento de medição funciona**, usando agentes FALSOS, e **não** que algum agente aprende.

## 2. Estado atual do experimento A/E (verificado)

| Item | Estado | Como foi verificado |
|---|---|---|
| Protocolo | registrado em `research/fase24/experimento_ae/protocolo.json` (19/12/2026), commits `1bf8397`, `fffb2c3`, `1e7f6f6`; **nenhum commit posterior altera a pasta** | `git log --all -- research/fase24/experimento_ae` |
| Integridade do congelado | impressões digitais (SHA-256) dos 8 arquivos do protocolo conferem, com normalização de fim de linha | `tests/test_comparacao_memoria.py::test_protocolo_ae_congelado_nao_foi_tocado` (passa) |
| Braços | A original; B + memória validada; C + ferramenta (instruções v2); D = B + C; E conselho sobre D; F referência determinística; V lição errada de propósito (só validação) | `VALIDACAO_APRENDIZADO_REAL.md` §1 |
| Partições | validação 70, teste 120, externo 30 itens (30 do Grok, em `itens_externos.json`) | `protocolo.json` |
| Autorização | **piloto de 3 agentes (PULSE, MAGNUS, CHALLENGER), teto total US$ 0,50, até US$ 0,25 por dia** (fundador, 19/12/2026); custo esperado US$ 0,374, pior caso US$ 0,88 (**o pior caso excede o teto autorizado de US$ 0,50**; só o esperado cabe nele) | `protocolo.json` (`autorizacao`, `opcoes.piloto_3_agentes`) |
| Execução | **não executado.** Não há livro de respostas do A/E nem arquivo de resultado no repositório; o coletor não foi acionado nesta missão | ausência de resultado em `git log`; nenhuma chamada feita aqui |
| Resultado | **nenhum.** Todo "resultado de aprendizado" do projeto é, portanto, inexistente | |
| Lições atuais | 5 por agente de IA, **todas em hipótese, 0 validadas** (24-V) | `research/fase24/memoria_24t/RESUMO.json` |
| Achado sem IA (24-U §3.1) | recuperação da memória por palavras: 74% de categoria certa nos moldes conhecidos, **22% em linguagem corrida nova**: a memória, como está, **generaliza mal** | `VALIDACAO_APRENDIZADO_REAL.md` |
| Poder estatístico | 4 dimensões + 7 moldes de linguagem natural = 11 grupos; **um efeito pequeno não será detectado** | `protocolo.json` (`limite_de_poder`) |

**Nota sobre o piloto:** a autorização cobre os 3 agentes do piloto. Os outros 3 agentes de IA (ORACLE, STRATEGIST, SUPERVISOR) não têm autorização de gasto para o A/E. Nada do piloto foi tocado aqui.

## 3. O que foi construído (aditivo, sem tocar no congelado)

| Arquivo | Função |
|---|---|
| `src/palacio/coletivo/comparacao_memoria.py` | Pipeline de métricas COM x SEM memória + guarda contra lição-código + agentes falsos determinísticos |
| `tests/test_comparacao_memoria.py` | 30 testes: as 3 situações (ajuda, neutra, prejudica), confiança, estatística, segurança do código |
| `research/homologacao/validar_pipeline_ae.py` | executa os 4 cenários falsos e grava `docs/homologacao/dados/aprendizado_ae_simulacao.json` |

Entrada do pipeline: respostas já corrigidas de **dois braços pareados** (mesmos itens), com categoria, molde, situação (recorrente, generalização, inédita), confiança e lições usadas. Pareamento estrito: item sem os dois braços, duplicado ou com metadados diferentes **é erro**, não é descartado em silêncio. O braço sem memória não pode receber lição.

### Métricas pedidas e como cada uma é calculada

| Métrica | Definição (fixada antes dos resultados simulados) | Quando vira `null` |
|---|---|---|
| Reincidência de erros | taxa de erro nos itens das categorias em que o agente **já errou antes** (registro prévio informado), com e sem memória; redução relativa | sem registro prévio, ou < 20 itens |
| Evolução em situações inéditas | acerto com − acerto sem nos itens de situação `inedita` | < 20 itens |
| Generalização | idem, itens de `generalizacao` (mesma categoria, molde novo) | < 20 itens |
| Falsas lições | por lição: usos, itens corrigidos, itens estragados. **Falsa** = estragou ≥ 2 itens e mais do que corrigiu. Também aponta lição **sem efeito** (≥ 20 usos, 0 corrigido, 0 estragado) | |
| Regressões | itens certos sem memória e errados com ela (certo→errado), listados por agente, item e lição | |
| Excesso de confiança | entre os erros, fração com confiança ≥ 0,8, com e sem memória; **aumentou** se a fração subiu ≥ 0,05 (abaixo disso é ruído). Reporta também a taxa absoluta e a lacuna confiança−acerto | sem confiança informada |
| Benefício líquido | (corrigidos − estragados) / itens pareados; McNemar exato (descritivo) e **teste de troca de sinais por molde** (o do protocolo, reimplementado) | |
| Promoção de lição | **a regra congelada**: por agente e categoria, ≥ 20 itens, mais acertos com a memória e **zero** item certo→errado | |
| Veredito | simulação ⇒ sempre "aprendizado NÃO demonstrado"; real ⇒ exige diferença ≥ 0,05 e p < 0,05 (o Holm sobre as 4 comparações primárias é feito por quem agrega; `holm()` está disponível) | |

## 4. Validação do pipeline com agentes FALSOS — SIMULAÇÃO, NÃO É APRENDIZADO REAL

Dois agentes falsos determinísticos (hash dos identificadores, sem estado e sem IA), 2 categorias × 60 itens × 6 moldes, 240 itens pareados. Só a primeira categoria recebe a lição. Efeito conhecido de cada política:

| Política do agente falso | Acerto sem → com | Corrigidos / regressões | Benefício líquido | p (troca de sinais por molde) | Reincidência (taxa sem → com) | Inéditas | Generalização | Fração de erros confiantes (sem → com) | Falsa lição? | Leitura do pipeline |
|---|---|---|---|---|---|---|---|---|---|---|
| **ajuda** | 0,521 → 0,671 | 36 / 0 | +36 | 0,031 | 0,458 → 0,158 (−65%) | +0,163 | +0,100 | 0,383 → 0,392 (ruído, não alarma) | não | **ajuda** detectada; lição promovida só onde ajudou |
| **neutra** | 0,521 → 0,521 | 0 / 0 | 0 | 1,000 | 0,458 → 0,458 | 0 | 0 | 0,383 → 0,383 | não (marcada "sem efeito") | **neutra** detectada; nenhuma promoção |
| **prejudica** | 0,521 → 0,413 | 0 / 26 | −26 | 0,031 | 0,458 → 0,675 (piora) | −0,138 | −0,075 | 0,383 → 0,497 (**+0,114**) | **sim** (`LICAO_FALSA`) | **prejudica** detectada, 26 regressões listadas, confiança alta nos erros novos, promoção negada |
| **ajuda_mas_confiante** | 0,521 → 0,671 | 36 / 0 | +36 | 0,031 | 0,458 → 0,158 | +0,163 | +0,100 | 0,383 → 0,532 (**+0,149**) | não | acerto sobe **e** o excesso de confiança piora: a média do acerto sozinha esconderia isso |

Todos os quatro cenários devolvem: `aprendizado NÃO demonstrado` + o rótulo "SIMULAÇÃO DO PIPELINE com agentes falsos determinísticos: NÃO é resultado de aprendizado real". Há teste que falha se qualquer cenário simulado devolver outra coisa.

**O que isto prova e o que não prova.** Prova que as métricas separam memória que ajuda, que não ajuda e que prejudica, e que apontam a falsa lição, a regressão e o excesso de confiança. **Não prova** que a memória real ajuda, que os agentes reais generalizam, nem que o experimento real terá poder estatístico. Os efeitos dos agentes falsos foram escolhidos por mim: o pipeline recuperou o que foi plantado, nada mais.

**Limites do próprio pipeline (declarados):**
* Com 6 moldes por categoria, o menor p possível do teste de troca de sinais por molde é 0,031; com poucos moldes, o poder é baixo (o mesmo limite do protocolo).
* "Reincidência" depende do registro prévio de erros por categoria; sem ele a métrica é `null` e diz que não foi medida.
* Lição "falsa" por regra de contagem (≥ 2 estragados e mais estragados que corrigidos) é limiar escolhido por mim; com poucos usos, uma lição ruim pode passar despercebida.

## 5. Nenhuma lição altera código de produção — confirmado e testado

Resposta curta: **a memória só grava dados (texto e metadados em SQLite); nenhuma rota dela escreve em arquivo de código ou executa o texto da lição.** Evidências, todas por teste:

1. `test_memoria_e_filtro_nao_tem_rota_de_execucao_nem_escrita_de_codigo`: varredura estática de `memoria.py`, `memoria_controlada.py`, `memoria_erros.py`, `memoria_tarefas.py` e do módulo novo: nenhum `exec`, `eval`, `subprocess`, `os.system`, `importlib`, `pickle`, `shutil`, nem escrita de arquivo.
2. `test_ciclo_completo_de_licoes_nao_altera_nenhum_arquivo_de_codigo`: publica 3 lições (uma maliciosa), tenta promover sem validação (**`PermissionError`**: "sem validação independente aprovada"), filtra, e roda o pipeline; o hash de **todo** `src/` e `config/` antes e depois é idêntico.
3. A promoção de lição exige validação independente (≥ 20 casos, ganho, zero regressão; autor não aprova a própria lição; validar para um agente não vale para outro): regra já existente em `coletivo/memoria.py`, e a lição só chega ao agente por `memoria_controlada.filtrar` como **texto de método** entre lembretes.
4. As lições entram como **texto dentro do prompt**; não há caminho que as converta em alteração de `src/`, `config/` ou parâmetros de risco.

**Achado honesto (lacuna fechada de forma aditiva):** o filtro `memoria_controlada.filtrar` (congelado no protocolo A/E) barra número, resposta pronta e contradição, mas **deixa passar texto com aparência de código sem dígitos**, por exemplo `import os` (teste `test_filtro_existente_deixa_passar_codigo_sem_digito_e_a_guarda_aditiva_fecha`). Como o texto só vai ao prompt, não vira execução, mas é indesejável. Criei `licao_e_dado_puro()`: recusa crase, `import`, chamadas executáveis, comandos de shell, nomes e caminhos de arquivo, URLs, sintaxe de programa e credenciais (10 casos de ataque testados, e uma lição legítima passa). **Ela não está ligada ao filtro congelado** (isso mudaria o hash do protocolo); fica disponível para o experimento real e para a memória futura. Ligá-la é decisão pendente (ver §7).

## 6. Pipeline para o experimento real (quando autorizado)

1. O coletor congelado (`coletar_ae.py`) grava as respostas (livro fora do repositório).
2. Converter cada resposta corrigida pelo corretor congelado em `Resposta(agente, item, categoria, molde, situacao, braco, correto, confianca, licoes)`. Braço A = `sem_memoria`; braço B = `com_memoria` (D sobre C na comparação D−C).
3. `metricas(respostas, origem="real_pago", categorias_com_erro_previo=...)`; aplicar `holm()` sobre B−A, C−A, D−C, E−D.
4. Critério do protocolo: melhoria = diferença ≥ 0,05 **e** p de Holm < 0,05 na partição `teste`; senão **NÃO demonstrado**. O pipeline também entrega regressões, falsas lições, confiança e custo-benefício por agente, o que o analisador original não separa.
5. **Custo:** piloto de 3 agentes, US$ 0,374 esperado (US$ 0,88 pior caso), ≈ 1.999 chamadas, cerca de 2 dias na parcela de US$ 0,25. **Não executado; precisa da sua autorização explícita (data e custo).**

## 7. Pendências que dependem do fundador

* Autorizar a execução do piloto A/E (3 agentes) com o custo acima, ou outra opção do protocolo (6 agentes: US$ 0,738 esperado, US$ 1,739 pior caso, ≥ 3 dias).
* Decidir se `licao_e_dado_puro` passa a ser exigida na publicação de lições (exige novo registro de protocolo se for dentro do A/E; pode entrar já na memória de produção futura).
* Nenhuma lição está validada; nenhum agente tem "aprendizado comprovado". O checklist do produto deve registrar **aprendizado: NÃO demonstrado**.

## 8. Como reproduzir

```
python research/homologacao/validar_pipeline_ae.py
python -m pytest tests/test_comparacao_memoria.py -p no:cacheprovider -W ignore
```
