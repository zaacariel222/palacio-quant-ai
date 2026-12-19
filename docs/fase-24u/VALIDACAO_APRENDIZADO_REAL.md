# Validação de aprendizado real — 24-U (19/12/2026)

## Conclusão primeiro
**Não há evidência de aprendizado. Nenhum agente aprendeu nada até aqui.** O experimento que pode mostrar isso está construído, registrado e **não executado**: exige chamadas pagas e a sua autorização. Nada desta entrega chamou IA.

A auditoria do Grok sobre o commit `705e980` foi recebida só como o resumo enviado pelo fundador; o documento original não foi lido.

## 1. Desenho pré-registrado (A–F)
| Braço | O que é | Chamadas |
|---|---|---|
| A | agente original, sem memória | sim |
| B | original + memória **validada**, recuperada pelo texto do problema | sim |
| C | agente com ferramenta matemática (instruções v2) | sim |
| D | memória validada + ferramenta | sim |
| E | conselho e revisor sobre D | nenhuma |
| F | referência determinística sem IA | nenhuma |
| C0 | respostas de C sem executar a ferramenta (separa instrução de ferramenta) | nenhuma |
| V | original + lição **errada** de propósito (mede o estrago de memória ruim) | sim, só na validação |

**Duas etapas.** Na validação (70 itens) rodam A, B com lição candidata, e V. Uma lição só sobe, **por agente e por categoria**, com ≥ 20 itens inéditos, mais acertos e **nenhum** item que passe de certo a errado. No teste (120 itens) rodam A, B, C, D; sem lição aprovada, B é A e D é C.

**Itens:** sementes próprias, nenhum repete enunciado da 24-T nem passa de uma etapa para outra; o holdout não foi gerado nem lido (por isso não dá para provar que não haja coincidência com ele). Há 40 problemas em linguagem corrida, em 7 formas novas.

**Estatística:** acerto por item (média dos agentes); teste de troca de sinais **por molde**, porque itens do mesmo molde não são independentes; Holm sobre B−A, C−A, D−C e E−D; melhoria só com diferença ≥ 0,05 e p < 0,05. McNemar por item aparece só como descrição. **Limite de poder:** são 11 grupos; um efeito pequeno não será visto.

Registro: `research/fase24/experimento_ae/protocolo.json` (impressões digitais de itens e código; `autorizado_usd: null`). O analisador recusa se algo mudar. O protocolo foi regravado durante o desenvolvimento, para corrigir defeitos, **sempre antes de qualquer chamada**.

## 2. O que se mede
| Pedido | Como |
|---|---|
| Redução de erros recorrentes | erros de B contra A nas categorias em que o agente errou na 24-T |
| Generalização e transferência | B contra A nos problemas em linguagem corrida (formas que a memória nunca viu) |
| Efeito negativo | itens certos sem memória e errados com ela; braço V |
| Recuperação de experiências | categoria recuperada contra a categoria do item (já medida, abaixo) |
| Custo e tempo | dólares, tokens e segundos por braço |
| Interpretação × cálculo | números lidos certos, operações certas, separado da conta (feita em Python) |
| Autonomia com ferramenta | usou quando precisava / quando não precisava; percebeu dado faltante; pediu revisão nos erros |
| Operação | JSON inválido, respostas cortadas, falhas |

**Memorização não conta:** nenhum item de teste foi visto, e as lições são sobre método, sem números nem respostas.

## 3. Já medido, sem IA
### 3.1 Recuperação da memória: fraca em linguagem nova
| Itens do teste | Pares agente × item | Recuperou algo | Categoria certa |
|---|---|---|---|
| Moldes da 24-T | 540 | 520 | 401 (74%) |
| Linguagem corrida | 180 | 40 | 40 (22%) |

A busca é por **palavras em comum**, não por sentido. Em texto novo, ela quase nunca encontra a experiência. **A memória, como está, generaliza mal**; isso limita o que o braço B pode demonstrar. Não ajustei o limiar olhando os itens de teste.

### 3.2 Calculadora v2
* Operações em lista fechada, unidades conferidas, arredondamento explícito, Decimal com repetição em Fraction, dados faltantes e contradições; nada é executado como código.
* Os problemas em linguagem corrida podem todos ser expressos nela e reproduzem o gabarito (especificações escritas por mim: isto testa a **calculadora**, não a interpretação pela IA).
* Recusa número que não está no enunciado ou unidade trocada. **Não detecta a escolha errada da operação** (há um teste que demonstra o limite).
* A leitura de números assume o formato brasileiro.

### 3.3 Instruções v2 dos seis agentes
Original preservado; a v2 é o original mais um bloco: evidências, dados insuficientes, cálculo estruturado, conferência passo a passo, incertezas, pedido de revisão, veredito e confiança. Não pede raciocínio interno. **Efeito desconhecido** até o braço C rodar.

### 3.4 Memória institucional
Seis estados (observação, hipótese, evidência parcial, validado, rejeitado, desatualizado), com origem, data, evidência, limitações, contexto, validade e histórico só de acréscimo, encadeado. O autor não aprova o próprio conhecimento; validar exige 20 casos, ganho e zero regressão; **validar para um agente não vale para os outros**; vencido sai sozinho. Um filtro barra lições com número, com resposta pronta, contraditórias ou vencidas. **Limite:** filtro por texto não sabe se uma lição bem formada está certa; o braço V existe para medir esse risco.

As 5 lições atuais continuam **hipótese**.

## 4. Fluxo hierárquico
memória → analista → calculadora → revisor → contestação independente e conselho (só se preciso) → controle de risco → trilha com impressão digital. Testado de ponta a ponta com respostas roteirizadas: isso prova o **encadeamento**, não a inteligência. Ele não está ligado ao trabalhador de produção.

Na releitura das 180 respostas da 24-T (exploratória; regras escolhidas depois de ver os dados):

| Arquitetura | Acertos (média por agente inicial) | Chamadas |
|---|---|---|
| Um agente | 163,7 | 195 |
| Um agente + calculadora | 174,8 | 195 |
| **Seletivo** (chama os outros só quando não há cálculo e o revisor alerta) | **178,0** | **≈ 223** |
| Conselho sempre | 178 | 1.170 |

**A arquitetura simples empatou com a complexa usando cerca de um quinto das chamadas.** Não é prova; é o que o fluxo passa a fazer por padrão no experimento de campo, se você quiser.

## 5. Quanto custa executar
| Opção | Chamadas (teto) | Custo esperado | Pior caso | Dias a US$ 0,03 | Dias a US$ 0,25 |
|---|---|---|---|---|---|
| Piloto: PULSE, MAGNUS, CHALLENGER | 1.753 | US$ 0,32 | US$ 0,77 | 11 | 2 |
| Completa: seis agentes | 3.456 | US$ 0,64 | US$ 1,52 | 22 | 3 |

Estimativa pelo tamanho dos textos; a saída da v2 (420 tokens) é suposição. **Recomendo o piloto, com teto total de US$ 0,45 e parcela de US$ 0,25 por dia**, dentro dos limites de US$ 0,50/dia e US$ 5/mês. É orçamento novo: exige autorização. `coletar_ae.py` recusa rodar enquanto o protocolo não registrar o valor.

**Itens externos (registrados em 19/12):** 30 problemas escritos pelo Grok, em `itens_externos.json` (partição `externo`). Na conferência da primeira versão, 6 gabaritos estavam errados e 2 mal arredondados; o fundador os devolveu ao Grok e os 9 itens reenviados conferem. Os outros 21 entraram sem alteração. Instruções, lições e calculadora não mudaram depois da leitura. **Limites:** são análise secundária (o critério de melhoria vale para a partição `teste`), 30 itens detectam pouco, e a conferência dos gabaritos foi feita por mim.

O custo com eles está no campo `opcoes` do protocolo; a tabela acima é anterior.

**Autorização (19/12):** o fundador autorizou o piloto (PULSE, MAGNUS, CHALLENGER), teto total US$ 0,50 e até US$ 0,25 por dia. O coletor soma sozinho o gasto da 24-T aos limites diário e mensal e só começa o teste com a validação completa. Ainda sem resultados.

## 6. Competência financeira
**Não há relação demonstrada** entre acertar esta bateria e analisar bem o mercado. São três coisas separadas:

| Competência | Como medir | Situação |
|---|---|---|
| Cognitiva | bateria e experimento acima | 24-T medida; aprendizado não |
| Confiabilidade operacional | falhas, JSON válido, retomada, custo | medida em laboratório |
| Qualidade analítica | (a) resultado líquido calculado a partir de um histórico de operações; (b) detectar afirmação falsa em relatório de teste; (c) valor do veto | **não medida** |
| Financeira | resultado simulado em dados futuros | **não demonstrada** |

**Protocolo financeiro (proposta, não executada):** decisões simuladas pareadas, com e sem o veto dos agentes, sobre os mesmos sinais, **somente em dados posteriores ao registro**; métrica: resultado líquido por decisão e queda máxima; parâmetros fixados antes; no mínimo 180 dias e 30 operações. O histórico até 15/12/2026 já foi examinado e serve só para desenvolver. O período reservado desde 16/12/2026 não é usado.

**Viabilidade econômica:** com R$ 500 de capital e R$ 109 por mês de VPS, seriam precisos cerca de 22% brutos ao mês só para empatar. Não é viável nessa escala.
