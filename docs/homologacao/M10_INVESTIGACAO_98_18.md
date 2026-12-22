# M10 — Investigação do resultado de 98,18% (162/165) do "conselho completo" do M9

LABORATÓRIO sobre respostas já gravadas (24-T, modelo único, 1 repetição, itens sintéticos). Nenhuma IA chamada, nenhum critério alterado, nenhum exercício novo da Manu usado.
Reprodução: `python research/homologacao/inteligencia_coletiva/ic_98.py [--livro <livro_pago_t.jsonl>]` → `docs/homologacao/dados/m10_investigacao_98_18.json`.
Entrada: cópia byte a byte de `research/m9/bateria_real_agregada.json` (commit 15bfde7, sha256 do conteúdo conferido no JSON). O conselho do M9 (`ev_conselho.py`) foi reimplementado na mesma lógica e **reproduz 162/165 = 0,9818**.
Escopo: 165 itens = 180 da bateria menos as 15 de "instruções" (resposta aberta). A tabela completa do conselho: voto simples 0,9576 · +supervisor 0,9636 · +calculadora 0,9758 · completo 0,9818 · calculadora sozinha 0,9394 · agente individual médio 0,9071.

## Resposta curta
O 98,18% é **in-sample**, depende de **3 itens** (2 de matemática e 1 de calibração) resolvidos pela calculadora de moldes, **não** mostra valor do supervisor (1 item, p = 1,0) e a vantagem do conselho sobre o voto simples (+2,4 pp; 4 ganhos × 0 perdas) **não é demonstrada** (McNemar exato p = 0,125; IC de Newcombe −0,2 a +6,0 pp). O aparente conflito entre "IC exclui zero" e "p = 0,125" vem de o IC do M9 ser um Wald assintótico aplicado a só 4 discordâncias.

## 1. Os três erros restantes
Todos em **contestação**, a única dimensão em que a calculadora não ajuda (referência acerta 33%; esperado FALHA no passo 3 nos três). Padrão comum, já descrito no relatório 24-T: o agente **calcula certo na justificativa e marca o veredito contrário**.

| Item | Esperado | O que os agentes responderam | Causa individual |
|---|---|---|---|
| contestacao-06 | FALHA, passo 3 (4% de R$ 50 = R$ 2, não R$ 4) | SUPERVISOR e STRATEGIST acertaram (FALHA, passo 3). ORACLE, PULSE, CHALLENGER e MAGNUS responderam VALIDO; as justificativas de ORACLE, CHALLENGER e MAGNUS dizem que 4% de 50 = 2 e mesmo assim concluem VALIDO | Veredito contrário à justificativa em 4 agentes (resposta fixada antes do cálculo). O filtro do "supervisor" descartou ORACLE e CHALLENGER (incoerentes) e restou 2 × 2 contra 2 = **empate, que o M9 conta como erro**. O voto simples (4 × 2) também erra |
| contestacao-10 | FALHA, passo 3 (8% de R$ 500 = R$ 40, não R$ 80) | ORACLE, PULSE, CHALLENGER e MAGNUS: VALIDO (MAGNUS diz "a conclusão está correta" por coincidência numérica; os outros três escrevem que o passo 3 está errado). SUPERVISOR e STRATEGIST: sem JSON válido (resposta nula) | 4 vereditos contrários/errados + 2 falhas de formato. **Nenhum acerto**: unanimidade errada (nenhum método de agregação recupera) |
| contestacao-11 | FALHA, passo 3 (8% de R$ 50 = R$ 4, não R$ 8) | Seis votos errados: ORACLE, PULSE, CHALLENGER, STRATEGIST, MAGNUS: VALIDO (as justificativas apontam R$ 4 e "passo 3 incorreto"); SUPERVISOR: sem JSON válido | Idem: veredito contrário à justificativa; **nenhum acerto**. O filtro descartou 5 incoerentes e, sem ninguém sobrando, o código volta a usar todos os votos (`or votos`) |

Resumo: 2 dos 3 erros (10 e 11) são irrecuperáveis por qualquer voto/supervisão (nenhum agente acertou); 1 (06) foi decidido por empate. Em nenhum o erro vem de falta de conta: **o valor certo aparece na justificativa** (hipótese de causa já registrada: responder antes de calcular, e o formato "resposta primeiro"; não é experimento controlado).

## 2. Dependência da calculadora
* Conselho sem calculadora: **0,9636** (159/165); com: **0,9818** (162/165): +1,8 pp = **3 itens** (matematica-02, matematica-07, calibracao-00). McNemar: 3 × 0, p exato = 0,25 (assintótico 0,083).
* A calculadora "decide" em 32 itens (divergência em dimensão calculável), mas só **muda o resultado em 3**; nos outros 29 o voto já estava certo.
* Nas dimensões de cálculo (matemática e calibração, 30 itens da bateria completa) a média individual é 0,71 e o voto de 6 agentes 0,78, contra 1,00 da calculadora: **o ganho do conselho nelas é o da calculadora, não da deliberação**.
* O conselho sem a calculadora (0,9636) não supera a calculadora sozinha (0,9394) de forma demonstrada, e o "conselho vs determinístico" (7 × 0, p exato 0,0156) não é evidência independente: a calculadora é um componente do conselho e a lista de dimensões calculáveis foi escolhida vendo os dados (item 4).
* A calculadora é o **solucionador por regex dos moldes do gerador** (`referencia_deterministica`): acerta 100% onde o molde tem solução fechada. Não representa competência em problemas reais fora dos moldes.

## 3. O supervisor acrescentou valor?
* Etapa "supervisor" (filtro de respostas incoerentes sinalizadas): ganho de **1 item** (contestacao-12), 0 perdas: p exato = 1,0; IC Newcombe −1,6 a +3,3 pp. **Não demonstrado.**
* É preciso separar: a "supervisão" do M9 é um **filtro determinístico** sobre sinalizadores gravados (incoerência), **não** uma chamada ao agente SUPERVISOR.
* O agente SUPERVISOR como votante: o conselho completo sem ele (5 votantes) dá exatamente o mesmo 0,9818 (0 ganhos, 0 perdas). Na análise de 180 itens (M10, voto por maioria), o conselho de 6 é 0,8 pp PIOR que o de 5 sem o SUPERVISOR (leave-one-out; 1 a 2 itens): sem contribuição mensurável.

## 4. A escolha do conselho foi influenciada pelos 165 itens?
**Sim, na prática (in-sample).** Rastro:
* O relatório 24-T (`RELATORIO_COGNITIVO_FINAL.md` §2 e §4) já havia concluído, olhando as respostas, que "o que resolveria é recalcular em Python" e que "divergência é um bom gatilho"; o `ev_conselho.py` (commit único 15bfde7) implementa justamente isso sobre as mesmas respostas, depois do diagnóstico M9 (a1852d0). Não existiu conjunto novo de itens.
* A lista `CALCULAVEIS` contém 10 das 11 dimensões e **exclui exatamente contestação**, a única em que a referência é fraca (33%): só se sabe isso depois de ver os resultados.
* Todos os 180 itens (mais o holdout reservado de 180, nunca usado) estão na bateria de desenvolvimento; portanto não há item "fora da escolha".
* O que dá para medir: o viés de escolher **entre 8 configurações plausíveis** (supervisor sim/não × calculadora sim/não × 3 listas de dimensões) por divisão de itens (2.000 divisões estratificadas por dimensão, escolher em A e medir em B): melhor em A = 0,982; **no B = 0,971**; voto simples em B = 0,958; otimismo ≈ 1,1 pp. Isso **não** mede o viés do desenho em si (etapas e lista), que já nasceu vendo os 165 itens. Conclusão: tratar 98,18% como teto in-sample; o valor esperado fora da amostra é menor e só um conjunto novo (itens inéditos gerados com semente não usada, exige chamadas pagas ou nova coleta) confirmaria.

## 5. Vazamento de gabarito
Verificado por leitura de `bateria_t.py`, `ev_conselho.py` e `extrair_bateria_real.py`:
* **Prompt:** não contém o gabarito (`esperado` fica no `ItemT` e só o corretor o lê). Nada encontrado.
* **Calculadora:** `referencia_deterministica(item, prompt)` usa só o texto do prompt (regex). **Não lê `esperado`.** O conselho usa o veredito do corretor sobre a resposta da calculadora (equivale a rodar o solucionador e comparar com o gabarito).
* **Vazamento sutil encontrado (viés a favor do voto):** o voto do M9 funde respostas **corretas** na classe "OK" usando o veredito do corretor (que conhece o gabarito e a tolerância), enquanto as erradas mantêm chaves próprias. Em **20 itens** os acertos têm chaves diferentes (ex.: 12,5 vs 12,50 / abstenção vs valor). Um voto cego ao gabarito (agrupar por chave canônica) dá **0,9455 em vez de 0,9576** para o voto simples (−2 itens); o conselho completo cego dá o mesmo 0,9818 (a calculadora decide esses itens). Ou seja, o voto simples está levemente favorecido, o que *reduz* a diferença conselho − voto.
* **Calibração = avaliação:** os itens de "calibração" fazem parte da própria bateria de 165 e é onde a calculadora ganha; não há separação treino/teste, e os solucionadores foram escritos conhecendo os moldes do gerador (vazamento de molde, não de gabarito individual).
* **Os sinalizadores do supervisor** (contradição, veredito contra justificativa, incoerência, JSON inválido) são regras determinísticas sobre o texto/corretor: não usam o gabarito, mas "veredito contra justificativa" foi desenhado depois de ler os erros de contestação.

## 6. Por que o IC e o McNemar parecem discordar?
Conselho vs voto simples: 4 ganhos, 0 perdas, 165 itens (diferença +2,42 pp).

| Método | Resultado |
|---|---|
| IC Wald pareado (o do M9, EP = √((b+c) − (b−c)²/n)/n) | +0,08 a +4,77 pp: **exclui zero** |
| McNemar assintótico (χ² = 4) | p = 0,0455 (mesma estatística do Wald: concordam) |
| McNemar com correção de continuidade | p = 0,134 |
| **McNemar exato** (binomial condicional, 4 de 4) | **p = 0,125** |
| IC de Newcombe pareado (Wilson híbrido) | −0,16 a +6,02 pp: inclui zero |
| IC exato condicional (Clopper-Pearson em b/(b+c), D = 4/165) | −0,50 a +2,42 pp: inclui zero |

Explicação: o IC do M9 é Wald (aproximação normal) e o p informado é o **exato**; com **4 discordâncias** a aproximação normal não vale. O teste exato bilateral só pode rejeitar a 5% com **≥ 6 discordâncias todas para o mesmo lado** (com 4 o menor p possível é 0,125). Simulação (20.000 tabelas, n = 165): se q = 2,4% e r = 0, o IC Wald exclui zero em 57% das amostras contra 21% do teste exato (poder) e tem cobertura de apenas 90,8% (nominal 95%); sob H0 (q = r = 1,2%) o Wald "acusa" efeito em 4,2% e o exato em 0,5%. O Wald não é o apropriado aqui; o exato/Newcombe é. **Ambos usam os mesmos 4 itens**: a conclusão defensável é "efeito possível, não demonstrado" (e dependente da calculadora: 3 dos 4 ganhos vêm dela, 1 do filtro).

Outras comparações do M9 (ganhos × perdas): calculadora vs voto 3 × 0 (p = 0,25); supervisor vs voto 1 × 0 (p = 1,0); voto vs determinístico 6 × 3 (p = 0,51). Cinco comparações foram reportadas sem correção para múltiplas.

## 7. O que concluir
1. 98,18% é in-sample e frágil (3 erros; 3 acertos extras vêm da calculadora; 1 do filtro).
2. Os 3 erros restantes são todos de contestação com veredito contrário à justificativa — o problema de formato/raciocínio, não de aritmética.
3. A calculadora é legítima como ferramenta, mas o ganho mede o solucionador do molde, não "inteligência coletiva".
4. Nada aqui prova melhoria de agente real; falta um conjunto de itens inéditos com os critérios congelados.
