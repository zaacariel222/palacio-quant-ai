# Piloto A/E: como cumprir o teto absoluto de US$ 0,50 (somente análise; nada foi executado)

Branch `claude/hml-conhecimento`. Nenhuma chamada paga, nenhuma credencial, nenhum acesso ao holdout. O protocolo congelado (`research/fase24/experimento_ae/protocolo.json`, hash dos 8 arquivos) **não foi alterado**. Cálculo reprodutível: `research/homologacao/piloto_ae_poder.py` (saída `docs/homologacao/dados/piloto_ae_poder.json`; testes `tests/test_piloto_ae_poder.py`, 9 passam).

## 1. Como o custo de US$ 0,88 foi calculado (lido no código congelado)

* `experimento.estimar()`: percorre `plano()` (validação com braços A, B, V; teste com A, B, C, D) para os 3 agentes do piloto (PULSE, MAGNUS, CHALLENGER), **supondo todas as lições aprovadas** (limite superior): **1.999 chamadas**.
* Preço do `config/models.yaml` para `claude-haiku-5-5`: US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão de saída.
* **Esperado (US$ 0,374):** entrada = caracteres / 3,3; saída = 170 tokens (A, B, V) ou 420 (C, D). Essas saídas são **premissa**, não medida (NÃO VERIFICADO).
* **Pior caso (US$ 0,88):** entrada = caracteres / 2 + 20 e **saída = 700 tokens (`MAX_TOKENS`) em todas as chamadas**. Só a saída máxima vale 1.999 × 700 × US$ 0,50/1e6 = **US$ 0,70** dos US$ 0,88; a entrada pessimista vale ≈ US$ 0,18. Reproduzi 1.999 chamadas, US$ 0,8804 e US$ 0,3736 (teste automático).

## 2. Achado principal: o teto de US$ 0,50 já é imposto por código, o que excede é um pior caso teórico

`coletar()` chama `Guarda.reservar(estimar_maximo(...))` **antes de cada chamada** e para com `LimiteExcedido` se `gasto_acumulado_real + máximo_da_chamada > teto_avaliacao`; o teto vem de `autorizado_usd = 0,5` e a parcela diária de `0,25`. Logo o **gasto acumulado nunca passa de US$ 0,50** (e de US$ 0,25 por dia). Simulei o plano inteiro pela `Guarda` real, em livro temporário, sem nenhuma chamada:

| Cenário de gasto real por chamada | Gasto final | Chamadas feitas (de 1.999) | Itens de teste tocados (de 150, incluindo 30 externos) | Dias |
|---|---|---|---|---|
| Esperado do protocolo (k = 1,0) | US$ 0,374 | 1.999 | 150 | 2 |
| Saída 1,5 × a esperada | US$ 0,4997 | 1.974 | 148 | 3 |
| Saída 2 × | US$ 0,4995 | 1.602 | 112 | 2 |
| Saída 3 × | US$ 0,4996 | 1.187 | 74 | 2 |
| **Pior caso (700 tokens em toda chamada)** | **US$ 0,4999** | 1.152 | 71 | 3 |

O gasto real só atinge o teto se a saída média for **1,475 vez** a esperada (170/420 tokens). Abaixo disso o piloto termina inteiro. O que o teto causa, se for atingido, **não é gasto acima do autorizado: é amostra incompleta** (ordem do plano é por item, embaralhada por hash, então sobra um subconjunto aleatório de itens com todos os braços juntos). O protocolo já prevê isso ("o que faltar fica como não medido"). Limites desta conclusão: (a) a simulação supõe consumo de produção zero no dia e no mês; no uso real o operador digita o consumo da produção, que reduz a folga diária (NÃO VERIFICADO); (b) a saída real média nunca foi medida para estes agentes nesta bateria (NÃO VERIFICADO); (c) o teto é do código e da digitação correta de quem executa.

**Consequência.** A pergunta "o pior caso é US$ 0,88 e o teto é US$ 0,50" tem duas leituras, e a decisão é do fundador: (i) "teto absoluto = o que a trava mecânica deixa gastar" (já cumprido, **sem alterar protocolo**); (ii) "o pior caso teórico declarado também precisa caber no teto" (exige alternativas abaixo, todas com novo pré-registro).

## 3. Alternativas (custo nominal recalculado com as mesmas fórmulas; um novo pré-registro é um novo arquivo datado, nunca edição do atual)

| Id | Alternativa | Pior caso (US$) | Esperado (US$) | Cabe em 0,50? | Novo pré-registro? | Observação |
|---|---|---|---|---|---|---|
| ALT-0 | **Sem mudança**; a `Guarda` impõe o teto | 0,880 (teórico) | 0,374 | gasto real sim; pior caso teórico não | **Não** | risco: amostra incompleta se a saída real passar de 1,475 × a esperada |
| ALT-1 | Teto de saída 450 tokens | 0,631 | 0,374 | não | Sim | pode truncar C/D (saída esperada 420); truncamento NÃO VERIFICADO |
| ALT-2 | Teto de saída 320 | 0,501 | 0,335 | não (por centavos) | Sim | abaixo da saída esperada de C/D: invalida a comparação |
| ALT-3 | 2 agentes (MAGNUS, CHALLENGER) | 0,600 | 0,257 | não | Sim | menos replicação |
| ALT-4 | 3 agentes só com A e B (e validação) | 0,505 | 0,149 | quase | Sim | elimina C-A, D-C, E-D |
| ALT-5 | 60% dos itens | 0,528 | 0,224 | não | Sim | muda o hash dos itens; poder menor |
| **ALT-6** | **2 agentes + teto de saída 450** | **0,433** | 0,257 | **sim** | Sim | duas mudanças; risco de truncamento |
| **ALT-7** | **1 agente (MAGNUS), resto igual** | **0,299** | 0,128 | **sim** | Sim | um agente; sem generalizar para "os agentes" |
| ALT-8 | Sem braço V (lição errada) | 0,855 | 0,366 | não | Sim | remove o controle de dano; não resolve |

Descartadas por argumento, sem cálculo próprio:
* **Modelo mais barato:** `claude-haiku-5-5` já é o menor preço do `config/models.yaml` (US$ 0,10/0,50); o código recusa outro modelo (`ModeloProibido`). Não verifiquei a existência de modelo mais barato fora do `config`.
* **Cache de prompt:** a entrada pessimista vale ≈ US$ 0,18 do pior caso e a esperada ≈ US$ 0,11 (0,374 menos ≈ 0,27 de saída); mesmo cache perfeito não leva o pior caso (dominado pela saída máxima) a ≤ 0,50. Além disso o cálculo de custo do livro (`verificar_livro`) confere `custo = f(usage)`, então usar cache exigiria mudar código congelado. O tamanho mínimo cacheável do Haiku 5.5 não foi verificado.
* **Pares pareados:** o desenho já é pareado (mesmos itens nos braços A, B, C, D); não há ganho adicional.
* **Executar só um agente por vez**, em dias seguidos: não reduz o pior caso total, só o distribui.

## 4. Poder estatístico (cálculo local, semente 20261221, 1.500 simulações por ponto)

Teste primário do protocolo: troca de sinais por molde (11 grupos no teste: 4 dimensões + 7 moldes de linguagem natural); critério: diferença média ≥ 0,05 **e** p de Holm < 0,05 sobre 4 comparações, por isso o primeiro degrau exige p ≤ 0,0125. Com 11 grupos o menor p possível é 2/2048 = 0,001 (verificado em teste), logo o critério é alcançável. Verificação de erro tipo I: com efeito nulo, a taxa de rejeição simulada fica em 0,2% a 1,5% (≤ alfa).

Premissas de planejamento (NÃO medidas, NÃO VERIFICADO): 30% dos itens discordantes entre os braços por agente; efeito homogêneo entre moldes; os 30 itens externos fora da conta. Poder = P(diferença média ≥ 0,05 e p ≤ alfa); mostro **p ≤ 0,0125 / p ≤ 0,05**. "Correl." = os agentes acertam e erram juntos (pior caso de variância, plausível pois são o mesmo modelo); "indep." = independentes (melhor caso). A realidade fica entre os dois.

Comparação C-A (todos os 120 itens do teste):

| Desenho | Cenário | δ = 0,05 | 0,10 | 0,15 | 0,20 | 0,30 |
|---|---|---|---|---|---|---|
| 3 agentes (protocolo) | correl. | 0,02/0,07 | 0,09/0,28 | 0,26/0,62 | 0,51/0,86 | 0,96/1,00 |
| 3 agentes | indep. | 0,08/0,24 | 0,41/0,76 | 0,81/0,98 | 0,97/1,00 | 1,00/1,00 |
| 2 agentes | indep. | 0,05/0,16 | 0,25/0,57 | 0,61/0,90 | 0,89/0,99 | 1,00/1,00 |
| 1 agente | correl. (única possibilidade) | 0,02/0,07 | 0,09/0,28 | 0,26/0,62 | 0,51/0,86 | 0,96/1,00 |
| 3 agentes, 60% dos itens (70) | correl. | 0,01/0,04 | 0,03/0,15 | 0,09/0,35 | 0,19/0,59 | 0,61/0,96 |

Comparações B-A e D-C (só os ≈ 87 itens com lição aprovada), 3 agentes: correl. 0,01/0,05, 0,04/0,20, 0,14/0,46, 0,34/0,75, 0,86/1,00; indep. 0,05/0,18, 0,29/0,61, 0,66/0,94, 0,93/0,99, 1,00/1,00. McNemar exato por item (descritivo, ignora a dependência por molde), 86 pares e 30% de discordância: poder 0,09 / 0,32 / 0,67 / 0,93 para δ = 0,05 / 0,10 / 0,15 / 0,20 em alfa 0,05.

**Leitura honesta:**
1. Mesmo o piloto original (3 agentes) só detecta com 80% de poder efeitos de **≈ 0,15 a 0,20** (agentes independentes) ou **≈ 0,25 a 0,30** (correlacionados) na comparação C-A, e mais alto em B-A. O critério do protocolo ("≥ 0,05") **não é o tamanho de efeito detectável**: um efeito de 0,05 a 0,10 passa despercebido na imensa maioria dos casos. Resultado "não demonstrado" é o esperado e **não é evidência de ausência de efeito**; o protocolo já declara esse limite (`limite_de_poder`).
2. Reduzir agentes custa **pouco poder se os agentes são correlacionados** (o poder com 1 agente é o mesmo do cenário correlacionado com 3) e custa mais se forem independentes. A correlação real entre os agentes deste modelo é NÃO VERIFICADA aqui (existe `RESULTADO_INDEPENDENCIA.json` no protocolo; não o reanalisei).
3. Reduzir itens custa muito poder (60% dos itens derruba o poder de δ = 0,20 de 0,51 para 0,19 no cenário correlacionado). Reduzir itens é a pior forma de baixar o custo.
4. O piloto não mede "o time de agentes": 3 agentes da mesma família, mesmos moldes. Mesmo um resultado positivo vale só para esse modelo, essa bateria e essas dimensões.

## 5. Recomendação (a escolha é do fundador; nenhuma foi executada)

1. **Se a leitura (i) bastar:** executar o piloto como registrado (ALT-0). O gasto real fica ≤ US$ 0,50 por construção e termina inteiro se a saída média for ≤ 1,475 × a esperada. Pedir ao fundador que registre por escrito que o "teto absoluto" é o da trava mecânica.
2. **Se a leitura (ii) for exigida:** o desenho que cumpre ≤ US$ 0,50 com a menor perda de validade é **ALT-7 (1 agente, tudo mais igual)**: não muda tokens, itens, braços nem estatística; o poder é o do cenário correlacionado de 3 agentes; perde-se replicação entre agentes (o estudo passa a ser sobre um agente). Qual agente escolher deve ser fixado no novo pré-registro **antes** de ver qualquer resposta. Segunda opção, **ALT-6** (2 agentes + saída 450), só depois de medir a saída real de um agente em itens já corrigidos (hoje NÃO VERIFICADO se 450 trunca C/D).
3. Em qualquer caso o novo pré-registro é arquivo novo e datado (ex.: `protocolo_piloto_v2.json`) com novo hash; o `protocolo.json` atual permanece como está. Para o gasto adicional além do piloto (ex.: outros 3 agentes, ORACLE/STRATEGIST/SUPERVISOR) o fundador precisa autorizar valor e data (pendência já registrada em `APRENDIZADO_AE.md` §7).

## 6. O que NÃO foi feito

Nenhuma chamada paga; nenhum item de holdout gerado; `protocolo.json`, `experimento.py`, `pago_t.py` e demais arquivos congelados intactos. Não há resultado de aprendizado: **aprendizado NÃO demonstrado**.

Reprodução: `PYTHONPATH=src python research/homologacao/piloto_ae_poder.py --rapido` (cerca de 3 minutos) e `python -m pytest tests/test_piloto_ae_poder.py -p no:cacheprovider -W ignore`.
