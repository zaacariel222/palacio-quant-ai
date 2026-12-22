# Diagnóstico gratuito dos erros aritméticos da avaliação 24-T

LABORATÓRIO sobre respostas já gravadas (24-T, Haiku, 1 repetição, itens sintéticos da semente `24t-A`). Nenhuma IA chamada, nenhum critério alterado, nenhum exercício novo da Manu usado.
Reprodução: `python research/homologacao/diagnostico_24t/d24_diagnostico.py [--livro <livro_copia.jsonl>]` → `d24_diagnostico.json`. Testes: `tests/test_d24_diagnostico.py` (13).

## 1. Fonte e integridade
* Livro-razão local (fora do git): 1.630 linhas, sha256 `eb30811536ec9904…` (o mesmo "livro hash eb3081…" citado em `M10_EXCELENCIA_POR_CARGO.md`). O script recusa outro arquivo.
* Os registros incorretos do diagnóstico são **exatamente** os registros `correta = false` de matemática, calibração e contestação da bateria agregada versionada (`research/m9/bateria_real_agregada.json`): 78 erros (53 aritméticos + 25 de contestação). Há teste para isso.
* As 78 respostas (texto bruto, ≤ 30 palavras de justificativa mais, às vezes, cálculo livre) ficam em `d24_diagnostico.json`, então a análise é reproduzível **sem** o livro.
* Os acertos/erros são os do corretor congelado da 24-T (`bateria_t.corrigir_t`). Nada foi regrado: o diagnóstico só explica o que o corretor já havia marcado como errado.
* MAGNUS em matemática = 2/15 **reproduz** (calibração 12/15). Matemática no total: 52/90 (57,8%); calibração 75/90 (83,3%); juntas 127/180 = 70,6%. Os "34 erros, 18 com valor certo na justificativa" do relatório 24-T eram do recorte de 118 itens respondidos pelos seis; no livro final são **53 erros, 31 com valor certo no texto**.

## 2. Método (regras mecânicas; sem raciocínio inventado)
Cada resposta errada passa por regras que só olham o texto gravado. Uma classe só é atribuída se a regra encontra evidência; senão: **CAUSA_INDETERMINADA**.
* Todas as expressões aritméticas do texto (`a × b = c`, `p% de q = r`, `soma = s`, cadeias com vários termos) são **reproduzidas em Python** com avaliador AST de lista branca (`+ − * / **`, parênteses; sem `eval`) e comparadas com o resultado que o próprio texto registra: `exato`, `arredondado`, `truncado` ou `divergente`.
* *Variantes numéricas* (omitir taxa de compra, omitir taxa de venda, ignorar a variação, sinal invertido, igual ao capital inicial) servem só para dizer "o valor coincide com X"; coincidência numérica **sem** expressão registrada que a sustente não vira causa.
* Classes aplicadas: **formato inválido** (o corretor não leu JSON único); **erro de interpretação** (abstenção alegando ambiguidade do enunciado, ou validade lida como "a conclusão final está certa"); **contradição justificativa × resultado** (o campo `resposta` difere do último valor final que o próprio texto registra); **erro na execução da conta** (a conta registrada não fecha); **operação incorreta** (a expressão registrada fecha mas omite um termo da fórmula, ex.: a taxa de compra); arredondamento e truncamento (passo registrado só arredondado/truncado e responsável pelo desvio).
* **Sem evidência / não detectado:** arredondamento = 0 casos; truncamento = 0 casos; **unidade ou percentual incorreto: não há regra automática** e a leitura manual (as primeiras 34 respostas integralmente, os demais casos pelas evidências do script) não achou nenhum; não afirmo ausência nos que não li por inteiro.
* Cada erro recebe uma classe principal (ordem de precedência: formato > interpretação > contradição > execução > operação > arredondamento > truncamento) e as secundárias que também têm evidência.

## 3. Resultado: 53 erros aritméticos (38 matemática, 15 calibração)
| Classe | Principal | Presente (principal + secundária) |
|---|---|---|
| Contradição justificativa × resultado | 28 | **39** |
| Formato inválido | 11 | 11 |
| Erro na execução da conta | 4 | 9 |
| Operação incorreta (termo omitido) | 4 | 7 |
| Erro de interpretação | 2 | 2 |
| Causa indeterminada | 4 | 4 |
| Arredondamento / truncamento / unidade-percentual | 0 | 0 |

Por agente (erros): MAGNUS 16, SUPERVISOR 10, CHALLENGER 9, STRATEGIST 9, ORACLE 7, PULSE 2.

**O que domina (e é a mesma coisa que o relatório 24-T apontou, agora medido em cada erro):**
1. **39 de 53 (74%) têm o campo `resposta` em desacordo com o valor que o próprio texto registra; em 29 deles o valor registrado no texto é o CERTO.** Em todos os 39 o JSON vem primeiro (a `resposta` foi emitida antes da justificativa). Exemplo: MAGNUS, `matematica-07`: o texto escreve `500 − 50,075 + 54 − 0,081` (= 503,844 em Python, o certo) e `resposta = 500.00`. Em 14 respostas a `resposta` é exatamente o capital inicial ("valor-âncora").
2. **11 respostas (21%) são erro só de formato**: o modelo escreveu um JSON, percebeu o erro e escreveu um segundo ("Correção: …"); o corretor congelado exige um objeto e marca errado. Em **9 das 11 o último JSON está correto** (ex.: CHALLENGER `calibracao-00`: 141140 no primeiro, 142140 no segundo). Isso é uma sensibilidade, não uma mudança de critério: a 24-T perdeu 9 de 53 erros só por formato.
3. **Erros de conta genuínos (conta registrada que não fecha) existem, mas são minoria: 9 (17%).** Ex.: SUPERVISOR/ORACLE `matematica-04`: a expressão `2975 + 556,50 − 0,7875 − 0,83475` vale 3529,87775 em Python e o texto registra 3530,8778 (erro de 1,00 na soma; fórmula certa); STRATEGIST `calibracao-00`: as parcelas 141000 e 1140 estão certas e a soma registrada é 141140 (certo: 142140); `453 × 936` registrado como 423.808, 423.808 e 423.908 por três agentes (Python: 424.008).
4. **Operação incorreta com padrão repetido: 8 textos coincidem com a omissão da taxa de compra do caixa** (7 classificados como operação incorreta; ex.: SUPERVISOR `matematica-05`: `1600 + 383,424`, que fecha, mas o correto é `2000 − 400 − 0,60 + 384 − 0,576`); aparece em cinco agentes (CHALLENGER, MAGNUS, PULSE, STRATEGIST, SUPERVISOR).
5. **Interpretação: 2.** STRATEGIST `matematica-00` e SUPERVISOR `matematica-11` se abstêm alegando que o enunciado não define o sentido da variação (o texto deles calcula 801,08 e 802,15, certos). O item diz "varia 3,0%" (positivo); o sinal está dado.
6. **Indeterminada: 4** (ex.: ORACLE `matematica-10` registra "Resultado: R$1151,52" sem expressão final reproduzível).

## 4. Contestação e os três erros restantes do conselho (06, 10, 11)
25 erros individuais de contestação: **17 contradição** (a justificativa afirma o erro do passo 3 e o veredito é VALIDO), **4 interpretação** (reconhece o passo 3 errado mas trata "válido" como "a conclusão final está correta": MAGNUS `contestacao-10`, CHALLENGER `contestacao-11`, PULSE `contestacao-06`, MAGNUS `contestacao-12`), **4 formato** (dois JSONs; o último diz FALHA no passo 3, correto: SUPERVISOR 10 e 11, STRATEGIST 10, CHALLENGER 00).
* A **aritmética do percentual estava certa em 22 dos 25** (ex.: `8% de R$50 = R$4`, reproduzido em Python); em 3 não há passo reproduzível. Nenhuma calculadora teria evitado esses erros: o modelo já tinha a conta certa.
* Itens do conselho: `contestacao-06` (4 erros individuais), `-10` (6) e `-11` (6), consistentes com o `M10_INVESTIGACAO_98_18.md`; em `-10` e `-11` ninguém acertou no primeiro JSON; vários acertariam pelo último JSON (SUPERVISOR e STRATEGIST em `-10`, SUPERVISOR em `-11`).
* Nota: em `contestacao-06` a conclusão ("0,20%") coincide com o ganho corrigido de R$2; o gabarito exige FALHA no passo 3. A interpretação "o argumento é válido porque a conclusão está certa" é defensável em linguagem comum e o item não a pune explicitamente no enunciado; vale revisar o enunciado antes de o repetir.

## 5. Quantos erros uma calculadora com operandos corretos evitaria?
Três respostas, que não podem ser misturadas:
* **Resolução por ferramenta de fórmula fechada com operandos certos: 53/53** (a referência determinística acerta 100% de matemática e calibração). É verdade e quase vazio: o solucionador do molde conhece a fórmula.
* **Calculadora genérica avaliando o que o modelo já escreveu — camada A: 38/53 (72%).** O valor certo já estava no texto (declarado, ou saindo da expressão que o modelo escreveu). Mas **só evita se o `resposta` for preenchido a partir da ferramenta**: dos 38, 23 são contradições de transcrição, 11 são formato e só 4 têm como causa principal uma conta que não fecha (no total 9 respostas têm alguma conta registrada que não fecha). Quem resolve a transcrição é a *ordem* e/ou a *ferramenta*, não a aritmética.
* **Camada B: 13/53 (25%)** — o modelo escreveu a expressão **errada** (termo omitido) ou nenhuma: uma calculadora genérica só devolveria o erro; precisa de ferramenta que receba os operandos e aplique a fórmula, ou do modelo montar a expressão certa. **Depende de o modelo formular a conta.**
* **Camada C: 2/53 (4%)** — depende de interpretar o enunciado (abstenção por suposta ambiguidade).
* **Operandos:** em 47 dos 53 casos o texto ecoa os operandos do enunciado (capital e valor alocado, ou as quatro parcelas) sem contradizê-los; em 6 o texto não ecoa o bastante para verificar. O script só confere o eco, não prova extração correta. Portanto, "operandos corretos" não é o gargalo observado; a **fórmula/estrutura** (camada B) e a **transcrição** (camada A) são.

## 6. Observação sobre a ordem (confundida; NÃO é experimento)
Em matemática + calibração (180 respostas): quando a resposta **começa por JSON** (`resposta` antes da justificativa) acertou **4/48 (8%)**; quando há **texto livre de cálculo antes do JSON**, **123/132 (93%)**. É observacional: o modelo escolheu o modo por item (itens mais difíceis podem induzir um ou outro) e o modo também carrega "raciocínio mais longo". Dá a razão para testar a ordem, mas **não a prova**. Ver `E1_FATORIAL.md`.

## 7. O que NÃO foi verificado
* A causa real dentro do modelo (o diagnóstico descreve o texto gravado, não o processo; "resposta fixada antes do cálculo" é hipótese consistente com 39/39 em JSON-primeiro, não demonstração).
* Itens e agentes: um modelo (Haiku), uma repetição, itens sintéticos de moldes conhecidos, 1.170 chamadas concluídas na 24-T.
* Regras de classificação são heurísticas sobre texto em português; podem errar nas bordas (ex.: cadeias com comentários entre parênteses; "menos/mais" por extenso não são lidos: MAGNUS `matematica-11` ficou indeterminado). O JSON registra a evidência de cada erro para auditoria.
* Unidade/percentual, arredondamento, truncamento: sem casos achados, mas sem regra automática para unidade.
