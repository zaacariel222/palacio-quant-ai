# E1 fatorial: reformulação do experimento E1 do M10 (PREPARADO, NÃO EXECUTADO)

Nenhuma chamada paga, nenhuma chave, nenhuma operação financeira. Este documento e os arquivos `research/homologacao/e1_fatorial/e1f_*` **preparam** o experimento; executar exige autorização e chave do proprietário.
Protocolo novo, com hash próprio: `e1f_protocolo.json` + `e1f_protocolo.sha256` (sha256 `f35e0d23…2e7f`). Conferir: `python research/homologacao/e1_fatorial/e1f_desenho.py --conferir`. O protocolo M9, o piloto A/E, o protocolo prospectivo, `universidade_cargos.json` e o congelado 24-T **não foram tocados**; os hashes deles estão no protocolo novo e um teste falha se algum mudar. Testes: `tests/test_e1_fatorial.py` (18).

## 1. O E1 original mistura variáveis? Sim, três
O E1 do M10 (`M10_TREINAMENTO_SEM_API_E_ORCAMENTO.md` §3) compara "formato atual" × "calcular antes de responder (justificativa antes da resposta + resultado da calculadora devolvido ao agente)". O braço B é um **pacote**: (1) **ordem dos campos** (justificativa antes da resposta), (2) **ferramenta** (calculadora externa) e (3) **instrução** ("calcule antes"). Um ganho de +20 pp não diz qual dos três o causou; um ganho nulo não diz se um efeito positivo foi anulado por outro. Além disso:
* O custo do E1 original (306 chamadas, ≈ US$ 0,07) supõe **1 chamada por braço**; com calculadora que devolve o resultado ao agente são **2 chamadas** no braço B (459 no total; ≈ US$ 0,088 esperado, ≤ US$ 0,17 no pior caso pelas premissas abaixo).
* O diagnóstico gratuito (`DIAGNOSTICO_ERROS_24T.md`) mostrou que, nos 53 erros aritméticos da 24-T, 39 têm a `resposta` em desacordo com o valor que o próprio texto registra (todos com JSON primeiro) e 11 são só formato; erros de conta genuínos são 9. Isso torna a **ordem** e o **formato** hipóteses de primeira linha, separadas da ferramenta. A associação observada (8% de acerto com JSON primeiro × 93% com cálculo livre antes) é **confundida** (o modelo escolheu o modo; o modo também implica raciocínio mais longo).

## 2. Desenho: seis braços, um modelo, os mesmos itens
Fatores: **O** ordem dos campos (0 = `resposta` primeiro, formato original; 1 = `justificativa` primeiro, **mesmo limite de 30 palavras**), **T** ferramenta (calculadora genérica `calcular(expressao)`, avaliador AST, sem conhecer o enunciado nem a fórmula), **I** instrução ("escreva a conta e use a ferramenta em cada operação; copie para `resposta` o valor devolvido").

| Braço | O | T | I | O que é |
|---|---|---|---|---|
| **A** | 0 | 0 | 0 | formato original da 24-T (byte a byte) |
| **B** | 1 | 0 | 0 | só a ordem dos campos |
| **C** | 0 | 1 | 0 | só a ferramenta disponível (sem mandar usar) |
| **BC** | 1 | 1 | 0 | ordem + ferramenta |
| **D** | 0 | 1 | 1 | ferramenta + instrução alterada (ordem original) |
| **F** | 1 | 1 | 1 | o pacote do E1 original |

A, B, C, BC formam o **2×2 ordem × ferramenta**; D e F acrescentam a instrução (sempre com ferramenta: "instrução alterada **com** a ferramenta"). **Constantes** em todos os braços: modelo `claude-haiku-5-5`, mesmos itens e agentes (mesmo prompt de papel da 24-T), 1 repetição, temperatura padrão da API como na 24-T, o mesmo enunciado, o mesmo corretor congelado (`bateria_t.corrigir_t`), o mesmo **orçamento de saída: 700 tokens por item×braço** somados nas rodadas (em braços com ferramenta, no máximo 2 rodadas extras). A entrada difere por construção (descrição da ferramenta e instrução são parte do tratamento). Ordem de execução: braços embaralhados dentro de cada item×agente (semente fixa), para não confundir braço com deriva no tempo.

Itens: **inéditos** (semente nova `e1f-2026-12-22`; prompts disjuntos de `24t-A` e `24t-HOLDOUT`), só matemática e calibração; piloto = 12+12, principal = 40+40 (disjuntos entre si); só os hashes dos itens vão no protocolo, nenhum gabarito. Agentes: piloto MAGNUS; principal MAGNUS, CHALLENGER, SUPERVISOR (os de pior acerto aritmético: 55/90 = 0,61 combinado; MAGNUS 14/30).

## 3. Que contraste responde a qual hipótese
| Contraste | Hipótese | Identifica? |
|---|---|---|
| **P1** B − A | **H_ordem**: só trocar a ordem dos campos (mesmas 30 palavras) | sim, fator único |
| **P2** C − A | **H_ferramenta**: só ter a calculadora disponível | sim, fator único (inclui o "lembrete" implícito da descrição da ferramenta; é o tratamento) |
| **P3** D − C | **H_instrução**: dado que a ferramenta existe, mandar calcular/usar | sim, fator único, na ordem original |
| **P4** F − A | **H_pacote**: a pergunta do E1 original | **composto**: replica a pergunta, mas **não** identifica a causa |
| S1 BC − B, S2 BC − C | ferramenta dada a ordem nova; ordem dada a ferramenta | sim (secundários) |
| S3 F − BC, S5 F − D | instrução dada a ordem nova; ordem dada a ferramenta + instrução | sim (secundários) |
| S4 BC − A, S6 D − A | ordem+ferramenta; ferramenta+instrução, contra o original | compostos |
| **I1** (BC − C) − (B − A) | a ordem muda o efeito da ferramenta? (interação) | estimável; exploratório |

**NÃO identificável com este desenho** (nem com variações baratas dele):
1. **Instrução sem ferramenta** ("calcule antes" só em texto): nenhum braço a tem. Se interessar, é o braço G (O0, T0, I1), +1 chamada por item.
2. **Ordem separada da extensão do raciocínio**: B mantém 30 palavras; a diferença da 24-T (cálculo livre antes do JSON) mistura ordem e raciocínio mais longo. Exigiria um braço R (ordem nova com limite maior), que muda o orçamento de tokens (viola "constantes").
3. **Efeito sobre a extração de operandos × a conta**: todos os contrastes medem o resultado final. O protocolo só registra, de forma descritiva, a fração de expressões da ferramenta cujos operandos coincidem com os do enunciado.
4. **Calculadora genérica × solucionador do molde**: não testamos a ferramenta de fórmula fechada (a "referência determinística" acerta 100% e não mede nada do agente).
5. **Efeito de instrução dentro da interação com ordem** em separado de O×T: só S3 (F − BC) e P3 (D − C); a diferença entre os dois (interação I×O) é estimável, mas sem poder prático.
6. **Heterogeneidade por agente, outros modelos, outras dimensões, dinheiro**: um modelo, matemática/calibração sintéticas, 3 agentes; não generaliza.

## 4. Análise pré-especificada
* **Desfecho primário:** acerto 0/1 pelo corretor congelado; JSON inválido = errado (critério da 24-T mantido). **Sensibilidade pré-especificada:** acerto lendo o **último** objeto JSON (a 24-T perdeu 9 de 53 erros só por formato), reportada à parte.
* **Pareamento por caso:** o mesmo item×agente nos braços comparados. **McNemar exato** por par é a referência (binomial condicional sobre as discordâncias). Como 3 agentes respondem ao mesmo item (correlação ~0,4), o teste **primário** é a **permutação por sinal dos itens** (exata, por convolução): a diferença novo − base de cada item é somada nos agentes; com 1 agente coincide **exatamente** com o McNemar exato (teste automático em 40 tabelas).
* **Múltiplas comparações:** **Holm** sobre os 4 primários (P1–P4), α = 0,05 (FWER). Secundários e interação: descritivos (Holm sobre os 10 só como referência). IC por Newcombe (pareado) e bootstrap de itens para a interação.
* Reportar sempre: D (discordância) por contraste, tabela 2×2, taxa de JSON inválido por braço, chamadas e tokens reais, ferramenta chamada ou não por braço.

## 5. Tamanho de amostra e poder (calculados por `e1f_poder.py`; sem tabela copiada)
Método: poder **exato** do McNemar (`ic_amostra.poder`) sobre o número efetivo de pares = pares ÷ DEFF (DEFF = 1,8: 3 agentes por item, correlação 0,4, critério do M10), com α = 0,05/4 = 0,0125 (primeiro passo do Holm: conservador). Verificação por **simulação Monte Carlo do teste primário real** (permutação por sinal, 600 simulações, desfecho compartilhado no item): poder simulado × aproximado = 0,978 × 0,969 (P1 central), 0,878 × 0,872 (P2, D alta), 0,998 × 0,997 (P4); tamanho sob H0 = 0,008 ≤ 0,0125. **As premissas de efeito são hipóteses**; só o acerto-base (0,61; MAGNUS 0,47) vem da 24-T.

Poder no desenho principal (**80 itens × 3 agentes** = 240 pares; 133 efetivos), α do Holm = 0,0125, discordância moderada (r = 0,05):
| Contraste | base | efeito pessimista | central | otimista |
|---|---|---|---|---|
| P1 ordem | 0,61 | +10 pp: **0,47** | +20 pp: **0,97** | +30 pp: 1,00 |
| P2 ferramenta | 0,61 | +10 pp: **0,47** | +20 pp: **0,97** | +30 pp: 1,00 |
| P3 instrução (dado ferramenta) | 0,80 | +3 pp: **0,04** | +6 pp: **0,16** | +10 pp: **0,47** |
| P4 pacote | 0,61 | +15 pp: 0,83 | +25 pp: 1,00 | +35 pp: 1,00 |
Com discordância alta (r = 0,10) o poder cai (P1/P2 central: 0,87; P1/P2 pessimista: 0,30). Itens necessários para 80% (3 agentes, α do Holm): P1/P2 +20 pp: 51 a 69; +10 pp: 138 a 207; **P3 +10 pp: 138 a 207; +6 pp: 309 a 497**; P4 +25 pp: 38 a 50. Interação (aproximação normal): com 80 itens × 3 agentes só se detecta efeito ≥ ~0,22 (95 itens para 0,20; 377 para 0,10).
**Leitura honesta:** 80 itens × 3 agentes confirma ordem e ferramenta se o efeito for de ~20 pp ou mais, e replica o E1 original; **não confirma a instrução** (P3 está subpotente: é exploratório a menos que se aceite ~140 a 200 itens) nem a interação.

## 6. Menor piloto informativo
**24 itens inéditos × 1 agente (MAGNUS) × 4 braços (A, B, C, F) = 144 chamadas esperadas (≤ 192), ≈ US$ 0,026 esperado, ≤ US$ 0,053.** Não testa hipótese. Serve para:
1. medir tokens e chamadas **reais** por braço (substituir as premissas de custo);
2. checar o laço da ferramenta (a ferramenta é chamada? JSON inválido? expressões válidas? operandos iguais aos do enunciado?);
3. ver se A cai perto de 0,47 em itens novos (MAGNUS);
4. estimar D (meia-largura do IC de Clopper-Pearson ≈ 0,2 com 24 pares).
Poder do McNemar exato (α = 0,05, 24 pares): detecta efeito grande (+40 pp, D = 0,5: 0,80; +30 pp: 0,46); **não** detecta +15 pp (0,14). Critério de passagem **operacional** (não por efeito): taxa de JSON inválido ≤ 10% nos braços B, C, F; ferramenta chamada em ≥ 80% dos itens do F; tokens/chamadas dentro de 1,5× das premissas (senão recalcular custo). Descartado por menos informativo: piloto com 12 itens (poder +40 pp = 0,32), e piloto só de A×F (não separa nada).

## 7. Custos (esperado e máximo; nada executado)
Preços: `config/models.yaml` (claude-haiku-5-5: US$ 0,10 entrada / 0,50 saída por milhão de tokens). Tokens-base: livro 24-T agregado (`m10_custos_chamada.json`): 474 entrada e 229 saída por chamada em matemática/calibração. **Premissas NÃO medidas para os braços novos** (estão no protocolo): descrição da ferramenta +120 tokens de entrada; instrução +40; 3 expressões × 60 tokens de saída por chamada de ferramenta; 25 tokens de entrada por resultado; 1 rodada de ferramenta esperada (2 chamadas); saída final ×1,5 com instrução. **Pior caso:** entrada +30%, 700 tokens de saída por item×braço e 3 chamadas nos braços com ferramenta.

| Desenho | Chamadas esp. (máx) | Custo esperado | Custo máximo |
|---|---|---|---|
| E1 original (A × pacote, 51 itens × 3 agentes) | 459 (612) | US$ 0,088 | US$ 0,169 |
| **Piloto** A,B,C,F; 24 itens × 1 agente | 144 (192) | **US$ 0,026** | US$ 0,053 |
| Principal 2×2 (A,B,C,BC); 80 itens × 3 agentes | 1.440 (1.920) | US$ 0,245 | US$ 0,521 |
| Principal completo, 6 braços; 80 itens × 3 agentes | 2.400 (3.360) | US$ 0,444 | US$ 0,852 |
Execução deve reutilizar a `Guarda` do 24-T (`pago_t.py`: reserva do custo máximo antes de cada chamada, teto diário da avaliação US$ 0,10 por padrão): com esse teto o principal 2×2 levaria 3 a 6 dias e o completo 5 a 9; o piloto cabe em 1 dia. **Nova autorização necessária** (o orçamento 24-T de US$ 0,84 já foi dado para outra avaliação).

## 8. O que NÃO foi verificado
* Nenhum efeito (ordem, ferramenta, instrução) foi medido; os "efeitos" nas tabelas de poder são hipóteses, e o D real é desconhecido (medi-lo é um objetivo do piloto).
* Que Haiku use a ferramenta, que o laço de 2 chamadas funcione na API ou que o limite de 700 tokens por item×braço seja suficiente com ferramenta: **não foi testado** (zero chamadas). Os custos dos braços com ferramenta são premissas.
* Não há executor de chamadas neste commit (só preparação); o executor deve usar a `Guarda` existente e conferir o hash do protocolo antes de qualquer chamada.
* Aproximação do poder pelo DEFF e a simulação de cópia são modelos; a estrutura real de correlação entre agentes pode diferir.
