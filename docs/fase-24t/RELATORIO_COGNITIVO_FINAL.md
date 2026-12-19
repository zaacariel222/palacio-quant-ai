# 24-T — Auditoria cognitiva final dos 6 agentes (19/12/2026)

> **A avaliação NÃO está completa.** O livro marca 1.170/1.170, mas **390 chamadas falharam por erro de rede** (388 `URLError` imediatos e 2 desconexões) e o executor as contou como concluídas. **Há 780 respostas reais** (66,7%). É um defeito do executor, não dos agentes. Este relatório usa só as 780; as falhas não contam como erro de ninguém.

Modelo único (Claude Haiku), 1 repetição, itens sintéticos, configuração da produção (sem raciocínio estendido). Critérios, prompts, itens e corretores originais inalterados; holdout não usado; nenhum crédito consumido na análise; produção intocada. **Nada aqui mede competência financeira nem rentabilidade.**

## 0. Integridade e custo
* Livro: 1.240 linhas, cadeia de hash íntegra: 780 respostas válidas, 70 cortadas no dia 1 (preservadas e refeitas) e 390 falhas de rede.
* Valor no livro: US$ 0,298086. Desse total, **US$ 0,160224 é reserva de pior caso** lançada para as falhas; **o custo calculado pelo uso devolvido pela API é US$ 0,137863**. Falhas imediatas provavelmente não foram cobradas; conferir no console da Anthropic (**NÃO VERIFICADO**).
* Cobertura: instruções 15 itens, contexto 13, matemática e contradição 10, calibração e contestação 8–9, demais 9. **118 itens têm resposta dos seis**. Faltam sobretudo os itens 8–14; a perda veio da rede (bloco contínuo), não da dificuldade.

## 1. Desempenho individual
Intervalos de 95% (Wilson). "Comuns" = os mesmos 118 itens para todos.

| Agente | Avaliados | Acertos / erros | Precisão | IC95% | Nos 118 comuns |
|---|---|---|---|---|---|
| PULSE | 121 | 115 / 6 | 95,0% | 90–98 | 94,9% |
| STRATEGIST | 120 | 114 / 6 | 95,0% | 90–98 | 94,9% |
| ORACLE | 121 | 113 / 8 | 93,4% | 87–97 | 93,2% |
| SUPERVISOR | 122 | 113 / 9 | 92,6% | 87–96 | 92,4% |
| MAGNUS | 120 | 107 / 13 | 89,2% | 82–94 | 89,0% |
| CHALLENGER | 120 | 106 / 14 | 88,3% | 81–93 | 88,1% |

A ordem da tabela **não é um ranking** (ver seção 5).

| Acertos por dimensão | ORACLE | MAGNUS | STRATEGIST | CHALLENGER | SUPERVISOR | PULSE |
|---|---|---|---|---|---|---|
| instruções | 13/15 | 15/15 | 15/15 | 13/15 | 14/15 | 14/15 |
| **contexto** | 13/13 | 13/13 | 13/13 | 12/13 | 13/13 | 13/13 |
| **matemática** | 7/10 | **1/10** | 8/10 | 4/10 | 4/10 | 9/10 |
| contradição | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| evidência insuficiente | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 9/9 |
| **incerteza** | 8/9 | 8/9 | 9/9 | 9/9 | 9/9 | 7/9 |
| calibração (conta) | 9/9 | 7/8 | 5/9 | 8/9 | 8/9 | 9/9 |
| **contestação** | 7/9 | 8/9 | 8/8 | 6/8 | 9/9 | 7/9 |
| premissa falsa | 9/9 | 8/9 | 9/9 | 7/9 | 8/9 | 9/9 |
| fato × especulação | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |
| memória | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |
| **coerência** (paráfrase) | 9/9 | 9/9 | 9/9 | 9/9 | 10/10 | 10/10 |

| Indicador | ORACLE | MAGNUS | STRATEGIST | CHALLENGER | SUPERVISOR | PULSE |
|---|---|---|---|---|---|---|
| Erros de cálculo (leitura dos erros) | 4 | 12 | 5 | 8 | 8 | 3 |
| Igualdades erradas no texto (verificador) | 11 | 27 | 16 | 14 | 13 | 9 |
| Veredito contrário à própria justificativa | 2 | 1 | 0 | 2 | 0 | 2 |
| Alucinações detectadas pelo corretor | 0 | 0 | 0 | 0 | 0 | 0 |
| Confiança média | 0,907 | 0,923 | 0,898 | 0,912 | 0,908 | 0,915 |
| Errou com confiança ≥ 0,9 | 8 de 8 | 11 de 11 | 4 de 5 | 8 de 10 | 8 de 9 | 5 de 6 |
| Brier (menor = melhor) | 0,086 | 0,114 | 0,080 | 0,098 | 0,094 | 0,078 |
| Respostas truncadas (teto 700) | 0 | 0 | 0 | 2 | 0 | 0 |
| JSON inválido | 0 | 2 | 1 | 4 | 0 | 0 |
| Respostas com texto fora do JSON | 50 | 30 | 47 | 29 | 38 | 57 |
| Custo pelo uso (US$) | 0,0218 | 0,0231 | 0,0241 | 0,0238 | 0,0240 | 0,0210 |

(Contagem de confiança usa só respostas com confiança legível. O custo por agente inclui as cortadas do dia 1.)

* **Alucinação:** o corretor só consegue detectar em itens em que se deve abster ou rejeitar; 0 nesses casos. Alucinação em texto livre **não foi medida**.
* **Contradição:** o detector oficial registrou 0; as 7 da tabela foram achadas lendo os erros.
* **Excesso de confiança:** a confiança declarada quase não distingue certo de errado (quem erra, erra confiante).

## 2. Inteligência coletiva (118 itens comuns)
| Medida | Resultado |
|---|---|
| Itens sem nenhum erro / com 1, 2, 3, 4 agentes errados | 90 / 13, 5, 7, 3 |
| Itens em que **os seis** erraram | **0** (o mesmo erro numérico apareceu em até 4) |
| Respostas erradas em que outro agente tinha acertado | 56 de 56 (saber **qual** está certo exige gabarito ou verificação) |
| Correlação média entre erros (phi) | 0,24 (de −0,07 SUPERVISOR+PULSE a 0,71 MAGNUS+SUPERVISOR) ⇒ ~2,75 opiniões independentes |
| Média individual | 92,1% |
| Melhor individual (escolhido depois de ver o resultado) | 94,9% |
| Voto majoritário | **97,0%** (ganho sobre a média: IC95 2,4–7,6 p.p.; sobre o melhor: −2,1 a 6,8, não demonstrado) |
| Referência determinística, mesmos itens | 96,6% (94,4% é na bateria completa) |
| IA média − referência | IC95 −8,3 a −0,7 p.p. (IA individual abaixo) |
| Maioria − referência | IC95 −3,4 a 4,2 p.p. (empate estatístico) |

Maioria erra em 4 itens: matemática 02 e 07, calibração 00, contestação 06. A referência erra só 4 itens de contestação (não tem solucionador de argumentos).

**Conselho com contestação:** não foi executado (exigiria chamadas novas). Simulação sobre as respostas existentes, excluídas as instruções (resposta aberta): nos 103 itens, 77 foram unânimes e só 1 deles tinha alguma resposta reprovada; 26 divergiram, dos quais 21 tinham erro. **Divergência é um bom gatilho para mandar o caso a uma verificação**; unanimidade não é prova.

**Verificadores (24-U) aplicados às respostas:** pegaram 3/27 erros de matemática, 0/7 de calibração e 0/7 de contestação; em incerteza pegaram 4/4 mas **acusaram 36/50 respostas certas**. No total: 35 dos 56 erros alertados e 95 falsos alarmes. **Como estão, não servem de revisor.** O que resolveria é **recalcular a resposta em Python** (a referência acerta 100% das contas), não conferir as igualdades do texto.

## 3. Causas
### Achado principal: responder antes de calcular
| Dimensão | Escreveu o cálculo antes do JSON | Só o JSON |
|---|---|---|
| matemática | 33/40 (82%) | **0/20 (0%)** |
| calibração | 42/42 (100%) | **4/11 (36%)** |
| premissa falsa | 33/33 | 17/21 |
| incerteza | 22/26 | 28/28 |

O formato pede "SOMENTE JSON" com `resposta` como primeiro campo, e o raciocínio estendido está desligado: quem obedece fixa o número antes de calcular. Em **18 de 34** erros de matemática e calibração, o valor **certo** aparece na própria justificativa. Os 7 erros de contestação dizem, na justificativa, que há falha e marcam `VALIDO`.

**Grau de prova:** associação forte e mecanismo plausível, mas **não é experimento controlado** (o modelo escolheu quando escrever antes). Incerteza não segue o padrão.

| Causa | Situação | Peso nos 56 erros |
|---|---|---|
| Falta de ferramenta de cálculo (aritmética) | **comprovada** como tipo de erro | 40 |
| Ordem do formato (responder antes de raciocinar) | **hipótese forte** (tabela acima) | explica parte dos 40 e, provavelmente, os 7 de contestação |
| Instrução não cumprida (ordem alfabética 5, limite de palavras 1) | comprovada | 6 |
| Interpretação (rejeitou premissa verdadeira) | comprovada, caso único | 1 |
| Questão ambígua ("varia 3,0%" sem sinal) | comprovada no item; 1 abstenção | 1 |
| Formato / teto de tokens (truncada) | comprovada | 1 (e 7 JSON inválidos no total) |
| Deficiência de memória | **não observada** (54/54 na dimensão; só memória dentro do texto, não entre sessões) | 0 |
| Limitação do modelo | **não separável** das causas acima sem comparar formato e modelo | — |

## 4. Plano de melhoria (nada aplicado)
| Agente | Recomendação |
|---|---|
| MAGNUS | não fazer contas: receber o valor calculado; justificativa antes da decisão (matemática 1/10) |
| CHALLENGER | um único JSON e contestação curta (truncou 2, 4 inválidos); avaliar cada passo antes do veredito |
| SUPERVISOR | conferir resposta × justificativa antes de aprovar; contas por código |
| STRATEGIST | contas por código (errou 4 de 9 somas de calibração) |
| ORACLE | veredito só depois da análise; percentuais por código |
| PULSE | veredito só depois da análise; percentuais por código |

| Tarefa | Quem faz |
|---|---|
| Aritmética, percentuais, custos, comparação de operações, premissa numérica, atualização de valor | **Python** (100% na referência) |
| Formato (ordem, limite, JSON), coerência veredito × campos | **Python** valida e devolve |
| Contestar argumento, pedido aberto, texto ambíguo | **IA**, com o cálculo pronto como entrada |
| Decisão com risco de dinheiro | motor de risco em código; IA só veta |

Prioridades: (1) contas em Python; (2) `justificativa` antes de `resposta` no formato; (3) validação de formato e coerência; (4) acionar revisão quando houver divergência.

**Memória 24-U:** os erros são repetitivos (mesmo tipo, vários agentes), o alvo certo para uma "lição". Ela entra como **hipótese** ("calcule antes de responder"; "chame a calculadora") e só vira validada com ≥ 20 casos inéditos, melhora e zero regressão. A memória não corrige aritmética sozinha; a ferramenta corrige. Melhoria em agente real segue **não comprovada**.

## 5. Parecer executivo
* **Maiores competências:** contexto encadeado (77/78), contradição entre fontes, abstenção por falta de dado, memória no texto, fato × especulação, coerência entre paráfrases (tudo ≥ 98% nesta amostra, que é pequena por dimensão).
* **Maiores fragilidades:** aritmética de várias etapas, veredito contrário à justificativa, confiança alta em erros.
* **Diferença demonstrável entre os seis?** **Não.** Cochran Q = 9,3, p = 0,10; nenhum par sobrevive à correção de Holm. MAGNUS × PULSE em matemática (p = 0,02) é achado pós-hoc entre muitas comparações: hipótese, não conclusão.
* **O Haiku atende?** Para ler, classificar, contestar e vetar com cálculo pronto, **parece atender**. Para fazer contas no formato atual, **não** (matemática 33/60 = 55%).
* **Testar Sonnet?** **Ainda não.** Primeiro testar as correções baratas no Haiku. Se restarem erros de julgamento, comparar em ~60 chamadas inéditas de matemática e contestação (estimativa ~US$ 0,2, com nova autorização).
* **Coletiva supera a individual?** Supera a **média** (+4,9 p.p.); não demonstrado contra o melhor agente.
* **IA supera a referência determinística?** **Não.** Individualmente fica abaixo; a maioria empata. A IA só acrescenta onde a referência não tem solucionador (contestação).
* **Protocolo de excelência (proposta 24-U):** ninguém pode ser "excelente": 1 repetição (exige 3).

## 6. Limitações e o que falta
* 390 respostas ausentes; 8–13 itens nas dimensões coletadas depois.
* Seis papéis sobre o mesmo modelo; 1 repetição; itens gerados por molde.
* Verificadores e leitura de erros feitos por quem já conhecia os erros dos dias 1 e 2.
* **Completar:** 390 chamadas, custo estimado ~US$ 0,06, sem mudar limites (2 a 3 dias UTC com a parcela restante e a de US$ 0,03). O executor foi corrigido para refazer falhas de rede (originais preservadas) e parar após 5 falhas seguidas. **Exige nova autorização**; nada foi executado. As tabelas acima deverão ser refeitas com a amostra completa.
