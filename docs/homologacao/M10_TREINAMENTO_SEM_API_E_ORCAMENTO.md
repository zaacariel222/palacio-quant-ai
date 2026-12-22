# M10 — Treinamento sem custo adicional de API e orçamento do menor experimento pago útil

Nenhuma chamada paga, nenhuma rede, nenhum download. Aritmética sobre preços do repositório (`config/models.yaml`), tokens medidos no livro 24-T e a calculadora de amostra do M10 (`M10_CALCULADORA_AMOSTRA.md`).
Código: `research/homologacao/inteligencia_coletiva/ic_orcamento.py`; dados: `docs/homologacao/dados/m10_orcamento.json` e `m10_custos_chamada.json`. Reproduzir: `python ic_orcamento.py [--livro <livro_pago_t.jsonl>]`.

## 1. O que dá para desenvolver SEM gasto de API (e o que NÃO é aprendizado de modelo)
| Insumo | O que permite | O que NÃO permite |
|---|---|---|
| Histórico real: 1.170 respostas gravadas (livro 24-T) | Análise de erros, matriz de acertos (M10), correlação, conselho, calibração, causas (já feito) | Mudar o comportamento de um agente; medir efeito de nova instrução |
| Respostas anteriores dos agentes | Reprocessar com **novas regras determinísticas** (voto, filtros, roteamento) como laboratório | Concluir que o agente "aprendeu": é a regra que muda, não o modelo |
| Calculadora Python | Resolve 100% das contas dos moldes (referência 100% em 11 das 12 dimensões; 33% em contestação); roteá-la nas dimensões de cálculo dá 97,2% no laboratório (M10) | Provar competência do agente: o ganho é da ferramenta e é in-sample |
| Verificadores determinísticos | Recalcular e comparar a resposta (em vez de conferir igualdades do texto, que deu 95 falsos alarmes na 24-U) | Julgar argumentos (contestação) |
| Exercícios sintéticos (gerador `gerar_t`) | Gerar itens de treino/diagnóstico com **semente nova** (não a `24t-A` nem a reservada de holdout) para construir lições e testar o corretor | Medir agentes sem chamar o modelo; usar a semente de holdout reservada |
| Modelos locais | **Nenhum instalado nesta máquina** (`ollama` ausente). Documentados no repositório (benchmark em contêiner temporário, `docs/fase-08/BENCHMARK_MODELOS_LOCAIS.md`): qwen2.5 1,5B (incoerente), qwen2.5 3B (só repete o consenso), llama3.2 3B (0/8 no formato). Exigem baixar 1–2,5 GB e 1–3 min por resposta na CPU | Substituir o Haiku; instalar exige aprovação (download) |
| Dados públicos permitidos | Séries diárias já locais (`dados24u`, fora do git; ver `ACADEMIA_HISTORICA.md`) servem a laboratórios financeiros, não à competência cognitiva | Baixar algo novo (não feito) |
Regra mantida: **simulação (laboratório de regras, protocolo A–F simulado) não é demonstração de aprendizado de um modelo que não foi executado.** O que o M10 mostra com custo zero é que **ferramentas e roteamento determinísticos** resolvem os moldes aritméticos; se **agentes de IA** melhoram com memória/lição/formato só se sabe chamando o modelo.

## 2. Custos medidos (livro 24-T, Haiku 5.5: US$ 0,10 entrada / US$ 0,50 saída por milhão de tokens)
* 1.170 chamadas concluídas custaram **US$ 0,1748 pelo uso devolvido** (média US$ 0,000149 por chamada; 534 tokens de entrada e 192 de saída em média). O livro soma US$ 0,3537 porque inclui reservas de pior caso das 390 falhas de rede (US$ 0,160) e as respostas cortadas refeitas.
* Matemática/calibração: ≈ 474 tokens de entrada e 229 de saída por chamada (US$ 0,000162 em média; matemática sozinha US$ 0,000206).
* Mesmo tamanho em **Sonnet**: US$ 0,0030 por chamada (20 vezes mais). Os tetos duros são **US$ 0,50/dia e US$ 5/mês** (inalterados) e o runner 24-T mantém **margem de US$ 0,10/dia**.
* Consumo existente da produção (`CUSTO_REAL.md`): regime US$ 0,05 a 0,09/dia (usei 0,07), média de 4 dias US$ 0,15/dia (usei 0,15), pico 15/12 US$ 0,454. Em dezembro já constam US$ 0,60 (produção até 18/12) + US$ 0,354 (24-T): **a folga restante de dezembro não é verificável (NÃO VERIFICADO)**; os números abaixo valem para um mês cheio.

## 3. O menor experimento pago cientificamente útil (E1)
**Pergunta:** o formato "calcular antes de responder" (justificativa antes da resposta + resultado da calculadora devolvido ao agente) melhora o acerto aritmético do agente de IA?
**Por quê esta:** é a causa mais forte e a mais barata de testar (matemática 55% geral; MAGNUS 2/15; em 18 de 34 erros o valor certo aparece na justificativa; "associação forte, não experimento controlado"). Responder a ela dá a primeira evidência controlada de que uma mudança melhora um agente real, o que hoje é NÃO DEMONSTRADO.
**Desenho:** Haiku, dimensões matemática + calibração, **itens inéditos** (semente nova; nunca a `24t-A`, nem a reservada), 3 agentes de pior acerto aritmético (MAGNUS, CHALLENGER, SUPERVISOR; acerto combinado 55/90 = 0,61), pareado por item e agente (A = formato atual; B = calcular antes), verificação em Python (0 API), análise por McNemar **exato** com agrupamento por item (3 agentes no mesmo item: efeito de desenho 1,8 com correlação ≈ 0,4).
**Alvo:** +20 pontos percentuais (0,60 → 0,80), alfa 5%, uma comparação primária. Pela calculadora M10 os limites matemáticos da discordância são D ∈ [20%, 60%] (D = proporção de pares que mudam).

| D (discordância) | Poder | Pares item×agente (exato) | Itens inéditos (com agrupamento) | Repetições | Chamadas | Custo esperado | Custo no pior caso* | Dias mínimos (teto diário, produção US$ 0,15) |
|---|---|---|---|---|---|---|---|---|
| 30% | 80% | 61 | **37** | 1 | 222 | US$ 0,051 | US$ 0,091 | 1 |
| 30% | 80% | 61 | 37 | 3 | 666 | US$ 0,152 | US$ 0,274 | 2 |
| 40% | 80% | 84 | **51** | 1 | 306 | US$ 0,070 | US$ 0,126 | 1 |
| 40% | 80% | 84 | 51 | 3 | 918 | US$ 0,210 | US$ 0,378 | 2 |
| 40% | 90% | 107 | 65 | 3 | 1.170 | US$ 0,267 | US$ 0,482 | 2 |
| 60% | 90% | 162 | 98 | 3 | 1.764 | US$ 0,403 | US$ 0,726 | 3 (e **não cabe** no mês com produção média) |
\* Pior caso = entrada +30% e saída no teto de 700 tokens nos dois braços. Premissas: o braço B dobra a saída (não medido) e a memória/lição adiciona 180 tokens de entrada (não medido). 
**Leitura:** o experimento mínimo (D = 40%, poder 80%, 1 repetição, **51 itens inéditos, 306 chamadas**) custa **≈ US$ 0,07 esperado, no máximo ≈ US$ 0,13**, cabe em **1 dia** dentro do teto diário (folga US$ 0,25/dia com produção média e margem de US$ 0,10) e dentro do mês (folga mensal US$ 0,50 com a produção média de US$ 0,15/dia; US$ 2,9 com produção em regime). Com 3 repetições (a repetição é o que o protocolo de excelência exige): ≈ US$ 0,21 esperado e ≤ US$ 0,38 no pior caso, **2 dias**. Seria o primeiro experimento do projeto com **resposta causal** (mesmos itens, mudança só de formato). Ainda assim: um modelo, itens sintéticos de moldes conhecidos, 3 agentes: não generaliza para "inteligência", nem para o dinheiro.
**Sensibilidade:** se D for menor que o assumido (30%), n cai; se for 60% (efeito de formato muito instável) sobe para 98 itens (US$ 0,40 esperado com 3 repetições, 3 dias). O D real é **NÃO VERIFICADO**: a primeira rodada deve registrá-lo.
**Cruzamento com a calculadora:** o n pareado exato concorda com o n do protocolo M9 (A–F) quando comparável: n sem correção = 312 para δ = 5 pp e D = 10% (Connor) contra 337 pelo teste exato (+8%), por isso a margem de segurança.
**Nada foi executado:** exige autorização explícita do proprietário, chave fornecida por ele e o controle de gastos 24-T já existente (reserva antes de cada chamada, recusa acima do teto).

### Experimentos maiores (só para dimensionar; não propostos agora)
* **Memória/lições (protocolo M9 A–F, 4 comparações primárias):** o próprio `protocolo.json` do M9 estima 3.498 chamadas, **US$ 0,64 esperado, US$ 2,03 no pior caso** (3 a 7 dias; cabe no mês só se a produção ficar baixa). Só faz sentido depois que E1 mostrar que o formato é o gargalo, senão a memória é avaliada em cima de um erro de aritmética que a ferramenta resolve.
* **Repetir a bateria 24-T completa com o formato corrigido:** 1.170 chamadas ≈ US$ 0,175 (esperado); custo real da 24-T 0,175 a 0,354 com reservas. Serve a confirmatório com itens inéditos, não a explorar.
* **Sonnet nas mesmas 60 chamadas de matemática/contestação:** ≈ 20 vezes o custo por chamada (US$ 0,003 cada ⇒ ≈ US$ 0,18 por 60 chamadas); a 24-T autoriza só Haiku; precisa de nova autorização.

## 4. Quantas avaliações cabem: US$ 0 / US$ 5 / US$ 20 por mês
Livre para pesquisa = orçamento − produção do mês (30 dias × consumo diário). **Só US$ 0 e US$ 5 respeitam os tetos duros (US$ 5/mês); US$ 20 é só comparação** (equivale a US$ 0,66/dia, acima do teto diário de US$ 0,50).
| Orçamento/mês | Produção | Livre (US$) | Haiku simples (1 chamada) | Com memória (+180 tokens) | Com memória + braço calcular-antes (saída ×2) | Avaliação pareada A/B, 3 repetições (6 chamadas) | Sonnet simples | Baterias 24-T completas |
|---|---|---|---|---|---|---|---|---|
| **US$ 0** | qualquer | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **US$ 5** | regime (0,07/dia) | 2,90 | 19.404 | 17.318 | 11.003 | 2.340 | 970 | 16,6 |
| **US$ 5** | média (0,15/dia) | 0,50 | 3.345 | 2.985 | 1.897 | 403 | 167 | 2,9 |
| US$ 20 (comparação) | regime | 17,90 | 119.772 | 106.897 | 67.918 | 14.447 | 5.988 | 102 |
| US$ 20 (comparação) | média | 15,50 | 103.713 | 92.564 | 58.812 | 12.510 | 5.185 | 89 |
Consequências: com **US$ 0**, só análise de dados existentes, ferramentas determinísticas e geração de itens (item 1). Com **US$ 5**, E1 (306 a 1.170 chamadas) cabe em qualquer cenário; a decisão limitante é o **teto diário** (folga US$ 0,25/dia), não o mensal. A **verificação** por Python não consome API; o que consome é cada chamada ao modelo (entrada + saída + memória + repetição). O consumo da produção é o fator de maior incerteza: do ponto de vista orçamentário, **a pesquisa só cabe se a produção ficar em regime**.
Ao custo de E1 (≈ US$ 0,07–0,38), comprovar uma evolução relevante **neste desenho restrito** custa **menos de US$ 0,5**; comprovar **memória** (A–F) custa **≈ US$ 0,64 esperado a US$ 2,03** e **não** está comprovada por nenhum dado atual.

## 5. Limites desta estimativa
Preços de config; tokens do livro 24-T (Haiku, formato atual); premissas **marcadas** (saída ×2, +180 tokens de memória, D e efeito, produção diária) não medidas; cobrança de falhas de rede conferir no console (NÃO VERIFICADO); a política de produção pode mudar o consumo; o efeito de agrupamento usa correlação 0,4 como aproximação (M10 mediu 0,33, IC 0,21–0,46).
