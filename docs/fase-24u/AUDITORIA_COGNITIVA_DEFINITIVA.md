# Auditoria cognitiva definitiva — 24-T e 24-U (19/12/2026)

**Veredito em três linhas**
1. A 24-T está **completa**: 1.170/1.170 respostas reais.
2. Nas respostas inéditas, o **revisor v2 com calculadora** e o **conselho com calculadora** se saíram melhor. O ganho vem de **recalcular em código**, nos moldes desta bateria, não de a IA ter ficado mais inteligente.
3. **Nenhum agente demonstrou excelência**, nenhum aprendeu nada e **nada aqui mede rentabilidade**.

> **Independência:** este parecer foi escrito pelo mesmo assistente que construiu o revisor e o conselho. **Não é uma revisão independente.** Recomenda-se que um revisor externo (Grok) confira os números; os programas e resultados estão no repositório.

## 1. Integridade
| Verificação | Resultado |
|---|---|
| Chamadas necessárias com resposta real | **1.170 de 1.170**, nenhuma faltando ou fora do plano |
| Respostas válidas duplicadas | 0 |
| Cadeia de hash e tetos autorizados | íntegros (0,30 em 18/12 e 0,33 em 19/12, ambos autorizados pelo fundador) |
| Falhas de transporte no livro | 390 (388 `URLError`, 2 desconexões), **todas refeitas**; nenhuma nas 390 chamadas novas |
| Truncadas | 2 (CHALLENGER, teto 700); mais 70 do dia 1 (teto 400), preservadas e refeitas |
| Respostas vazias / sem uso informado | 0 / 0 |
| JSON inválido (contam como erro) | 17 |
| Critérios, itens e corretor | iguais aos congelados antes da coleta |
| Holdout reservado | não enviado a nenhum modelo nem usado nas análises |

SHA-256 do livro auditado: `eb30811536ec9904cc7fdd687273784a1c9d639b263c6c5cfecb996a24dad0c7`. O livro fica fora do repositório.

> Com o código antigo da 24-U (teto 0,30), a verificação do livro acusava o dia 19 acima do limite. Com a exceção autorizada de 0,33, passa.

### Custos: o que se sabe e o que é reserva
| Parcela | US$ |
|---|---|
| Uso devolvido pela API — 1.170 respostas válidas | 0,174846 |
| Uso devolvido pela API — 70 respostas cortadas do dia 1 | 0,018598 |
| **Custo calculado pelo uso** (uso × preço de tabela) | **0,193444** |
| Reserva de pior caso das 390 falhas (**não é cobrança conhecida**) | 0,160224 |
| Total registrado no livro | 0,353667 |

A fatura real no console da Anthropic está **NÃO VERIFICADA**. Esta auditoria não gastou nada.

## 2. Os seis agentes (180 itens cada)
| Agente | Acertos | Precisão | IC95% | Dados antigos | 390 novas |
|---|---|---|---|---|---|
| PULSE | 169 | 93,9% | 89–97 | 115/121 | 54/59 |
| STRATEGIST | 167 | 92,8% | 88–96 | 114/120 | 53/60 |
| SUPERVISOR | 166 | 92,2% | 87–95 | 113/122 | 53/58 |
| ORACLE | 164 | 91,1% | 86–94 | 113/121 | 51/59 |
| CHALLENGER | 159 | 88,3% | 83–92 | 106/120 | 53/60 |
| MAGNUS | 157 | 87,2% | 82–91 | 107/120 | 50/60 |

As duas colunas da direita **não são comparáveis entre si**: as chamadas novas quase não têm itens de instruções e contexto. Nos 58 itens inéditos comuns: SUPERVISOR 53, PULSE 53, STRATEGIST 51, CHALLENGER 51, ORACLE 50, MAGNUS 48.

### 12 dimensões (15 itens por agente)
| Dimensão | ORACLE | MAGNUS | STRATEGIST | CHALLENGER | SUPERVISOR | PULSE |
|---|---|---|---|---|---|---|
| Instruções | 13 | 15 | 15 | 13 | 14 | 14 |
| Contexto | 15 | 15 | 15 | 14 | 15 | 15 |
| **Matemática** | **8** | **2** | 13 | **7** | **8** | 14 |
| Contradição entre fontes | 15 | 15 | 15 | 15 | 15 | 15 |
| Evidência insuficiente | 15 | 15 | 15 | 15 | 15 | 15 |
| Incerteza | 13 | 13 | 15 | 14 | 15 | 13 |
| Calibração (conta) | 15 | 12 | **8** | 14 | 12 | 14 |
| **Contestação** | 10 | 11 | 12 | 10 | 13 | **9** |
| Premissa falsa | 15 | 14 | 14 | 12 | 14 | 15 |
| Fato × especulação | 15 | 15 | 15 | 15 | 15 | 15 |
| Memória no texto | 15 | 15 | 15 | 15 | 15 | 15 |
| Coerência entre paráfrases | 15 | 15 | 15 | 15 | 15 | 15 |

IC95% com n = 15 são largos: 15/15 → 80–100%; 12/15 → 55–93%; 9/15 → 36–80%; 8/15 → 30–75%; 2/15 → 4–38%.

### Erros, contradições, alucinação e confiança
| Indicador | ORACLE | MAGNUS | STRATEGIST | CHALLENGER | SUPERVISOR | PULSE |
|---|---|---|---|---|---|---|
| Erros em itens numéricos | 9 | 19 | 9 | 12 | 10 | 4 |
| Erros de contestação | 5 | 4 | 3 | 5 | 2 | 6 |
| Outros (formato, instrução, interpretação, corte) | 2 | 0 | 1 | 4 | 2 | 1 |
| Veredito contrário à justificativa (revisor, heurística) | 5 | 4 | 2 | 4 | 0 | 6 |
| Número da resposta diferente do concluído no texto | 0 | 5 | 3 | 3 | 3 | 0 |
| Informação inventada detectada | 0 | 0 | 0 | 0 | 0 | 0 |
| Absteve-se ou rejeitou quando devia | 23/23 | 23/23 | 23/23 | 23/23 | 23/23 | 23/23 |
| Confiança média quando **acerta** | 0,892 | 0,899 | 0,880 | 0,912 | 0,884 | 0,899 |
| Confiança média quando **erra** | 0,942 | 0,952 | 0,900 | 0,924 | 0,876 | 0,967 |
| Errou com confiança ≥ 0,9 | 14 | 20 | 8 | 14 | 9 | 10 |
| Brier (menor = melhor) | 0,112 | 0,152 | 0,111 | 0,107 | 0,106 | 0,104 |
| Erro de calibração (ECE) | 0,119 | 0,127 | 0,086 | 0,082 | 0,072 | 0,073 |

**A confiança declarada não avisa do erro:** em cinco dos seis, é maior nos erros que nos acertos. Alucinação só é detectável onde se deve abster ou rejeitar; em texto livre **não foi medida**. As contradições "veredito × justificativa" são achadas por regra de texto e podem ter falsos positivos.

### Há diferença entre os agentes?
Cochran Q = 11,3 (p = 0,046): indício **fraco** de que nem todos são iguais. **Nenhum par** se distingue após correção de Holm (o menor, MAGNUS × PULSE, p = 0,017 antes e 0,25 depois). Correlação média entre erros 0,33 (de 0,10 a 0,63): são seis papéis sobre o mesmo modelo, não seis opiniões independentes. Em 2 itens os seis erraram.

## 3. Teste prospectivo (390 chamadas inéditas)
**Protocolo:** código do revisor e do conselho congelado e publicado (commit `6fa2403`, 19/12 00:57 de Brasília), quando o livro tinha 1.240 linhas. Impressões digitais dos 6 arquivos conferidas **antes** de abrir as respostas novas. `avaliar.py --prospectivo` executado **uma vez**; nenhum dos 6 arquivos foi alterado depois.

390 chamadas = 356 avaliações + 34 segundas chamadas de coerência. O conselho só se aplica aos **58 itens com os seis agentes inteiramente novos**; nenhum deles tinha resposta anterior de agente algum.

**Limite da independência:** os itens são novos, mas saem dos **mesmos moldes** que o autor do revisor já conhecia. Isto mostra que o sistema funciona em itens novos desta bateria, **não em texto livre**.

### 3.1 Revisor: achar respostas erradas
| Versão | Antigas: precisão / revocação | **Novas: precisão / revocação** | Alarmes falsos (novas) |
|---|---|---|---|
| v1 | 27% / 62% | 36% / 69% | 16,2% |
| v2 sem calculadora | 76% / 52% | **91% (IC 76–97) / 69% (54–81)** | 1,0% |
| v2 com calculadora | 81% / 96% | **91% (79–96) / 98% (88–100)** | 1,3% |

Novas: 42 erradas em 356; v2 com calculadora achou 41, com 4 alarmes falsos. A calculadora teve o que conferir em 57% das respostas.

### 3.2 Estratégias de decisão
| Estratégia | Antigas (118) | **Novas (58)** | IC95% (novas) | Todos (180, misto) |
|---|---|---|---|---|
| Média individual | 108,7 | 51,0 | 77–94% | 163,7 |
| Melhor agente (escolhido depois) | 112 | 53 | 81–96% | 169 |
| Referência sem IA | 114 | 52 | 79–95% | 170 |
| Voto majoritário | 113,0 | 53,5 | 82–97% | 170,5 |
| Conselho sem calculadora | 116 | 54 (decidiu 54) | 84–97% | 174 (decidiu 175) |
| **Conselho com calculadora** | 118 | **56 (decidiu 56; escalou 2)** | 88–99% | 178 (decidiu 178) |

Item não decidido conta como não acertado. "Todos" mistura dados contaminados com novos e inclui 4 itens mistos: **não é validação**.

| Comparação pareada nos 58 novos | Diferença (IC95%, reamostragem) | Leitura |
|---|---|---|
| Conselho com calculadora − maioria | +4,3 p.p. (1,2 a 8,6) | indício favorável, são 2,5 itens |
| Conselho sem calculadora − maioria | +0,9 p.p. (−3,9 a 6,0) | **não demonstrado** |
| Maioria − média individual | +4,3 p.p. (1,2 a 7,9) | votar ajuda |
| Conselho com calculadora − referência | +6,9 p.p. (1,7 a 13,8); McNemar p = 0,125 | **inconclusivo** |
| Conselho com calculadora × PULSE | McNemar p = 0,25 | **inconclusivo** |

Várias comparações, amostra pequena e itens agrupados por molde: tratar como indícios, não como prova.

### 3.3 Calculadora
Nos 33 itens novos em que o conselho usou o cálculo, a calculadora acertou **33**; a média individual nesses itens foi 29,0 e a maioria 31,5. Nos 65 antigos, 65 × 57,8. **Limite:** quem transforma o enunciado em cálculo é um leitor feito para estes moldes; a capacidade de a IA fazer essa tradução **não foi testada**, e o acerto se aproxima do da própria referência determinística.

### 3.4 Formato: responder antes de calcular
Hipótese registrada no relatório das 780 respostas, **antes** de existirem as novas:

| Dimensão | Antigas: calculou antes / só JSON | **Novas: calculou antes / só JSON** |
|---|---|---|
| Matemática | 33/40 / **0/20** | 19/20 / **0/10** |
| Calibração | 42/42 / 4/11 | 29/30 / **0/7** |
| Premissa falsa | 33/33 / 17/21 | 27/27 / 7/9 |
| Incerteza | 22/26 / 28/28 | 8/9 / 25/27 |

**A associação se repetiu em dados inéditos** em matemática (19/20 contra 0/10) e calibração. É o achado mais forte desta auditoria. Continua sendo observação: o modelo escolheu quando escrever antes; falta o experimento controlado. Incerteza não segue o padrão.

## 4. Há evidência de aprendizado?
| Pergunta | Resposta | Grau |
|---|---|---|
| O conselho melhora as decisões? | Com calculadora, indício favorável contra o voto majoritário; sem ela, não demonstrado | indício |
| O revisor identifica erros? | **Sim, em itens novos destes moldes** (91% de precisão; 98% de revocação com cálculo) | comprovado neste escopo |
| A calculadora reduz erros matemáticos? | Sim no sistema, onde o problema é traduzido corretamente; o agente não muda | comprovado neste escopo |
| A memória melhora casos novos? | **Sem evidência.** Nenhum agente recebeu lição e foi testado de novo | hipótese |
| Os agentes reconhecem seus limites? | **Parcialmente:** abstêm-se quando falta dado (23/23), mas erram contas e contestações com confiança alta | comprovado (a falha) |
| Algum agente melhorou? | **Não.** Não houve intervenção nos agentes | — |

## 5. Parecer executivo
**Melhor arquitetura?** IA para ler e julgar + cálculo em código + revisor + escalar o que não fechar. Nesta bateria: conselho com calculadora. Falta ligar uma IA à calculadora de verdade (hoje um leitor de moldes faz esse papel).

**Algum agente excelente?** **Não.** PULSE teve mais acertos, sem diferença demonstrável, e é o pior em contestação (9/15). O protocolo exige 3 repetições; houve 1.

**Maior deficiência?** Aritmética de várias etapas no formato atual (matemática 52/90 = 58%), seguida de contestação (65/90 = 72%), **ambas com confiança alta nos erros**.

**O Haiku é suficiente?** Para contexto, memória no texto, fontes em conflito, abstenção, coerência e separar fato de especulação, sim nesta amostra. Para fazer contas respondendo direto, **não**. Para contestar argumentos, ainda não.

**Vale testar Sonnet?** **Só depois** do conserto barato. Ordem: (1) pedir justificativa antes da resposta e dar a calculadora, em itens novos, no Haiku; (2) se a contestação continuar perto de 70%, teste pareado Haiku × Sonnet em cerca de 60 itens inéditos (ordem de US$ 0,2; exige nova autorização).

**Prontos para a sombra?** Para a **infraestrutura** da sombra, prontos em laboratório, sem medição na VPS e sem autorização para iniciar (`docs/fase-24t/PRONTIDAO_SOMBRA.md`). A sombra V3 está instalada para começar em 04/01 (registro anterior; não reconferido hoje). **Os agentes de IA não estão prontos para ela:** hierarquia, conselho e calculadora não estão ligados ao trabalhador. Hoje, só leitura: os 15 contêineres da produção estão no ar, carga 0,01, 5,9 GB de memória disponível, disco a 17%.

**O que impede a validação financeira?** Não há estratégia aprovada (as testadas reprovaram); não sobra histórico inédito, então só dado futuro decide (não antes de cerca de julho/2027); o teste oficial vai até pelo menos 15/01; e a **VPS vence em 14/01/2027** sem renovação (último registro). Esta auditoria não mede rentabilidade.

**Caminho mais curto para concluir o produto?**
1. **Renovar a VPS antes de 14/01** (só o dono pode).
2. Deixar o teste oficial terminar, sem mexer.
3. Revogar a chave antiga que ficou no histórico do servidor.
4. Conferir telas × backend (só leitura) e abrir os PRs.
5. Entregar o produto atual como **plataforma de simulação**, sem promessa de rendimento.
6. Após o teste e com autorização: publicar as correções e, em experimento, ligar calculadora e formato novo aos agentes.

## Reprodução (sem IA)
```
python research/fase24/conselho_24u/avaliar.py <livro> --prospectivo
python research/fase24/conselho_24u/auditoria_final.py <livro> --saida resultado.json
```
Resultados: `RESULTADO_PROSPECTIVO.json` (execução única) e `RESULTADO_AUDITORIA_FINAL.json` (análise complementar escrita **depois** do teste prospectivo; descritiva). O revisor e o conselho ficam congelados; qualquer mudança exige novos dados para ser validada.
