# 24-W: auditoria independente (NEURAL V2, TREND V2, VOLUME V2 e memória de erros)

Commit auditado: `7d9cb4c`. O protocolo (`d447d1b`) não mudou depois. Nenhum módulo foi alterado.
Reprodução: `python research/fase24/excelencia_24w/auditar.py` (cerca de 5 a 6 min em 8 núcleos, sem rede).
Números em `RESULTADO_AUDITORIA.json`. Sementes sintéticas >= 1.000.000.

## Vereditos

| Item | Veredito |
|---|---|
| NEURAL V2 | **Aprovado com ressalvas** para uso experimental |
| TREND V2 (versão final H1) | **Reprovado** para uso experimental |
| VOLUME V2 | **Aprovado com ressalvas**, só em velas diárias |
| Memória de erros (Missão 4) | **Reprovada** até corrigir G2 |
| Centro de treinamento | Aprovado com ressalvas (M7) |

## O que se confirmou

* NEURAL: bloco final (70000+) idêntico ao publicado. A primeira versão reprovada (661/1000) consta de um JSON fora do repositório.
* TREND: líquidos de 1 h de V1, H1, H2 e H3 e o bloco das 349 saídas idênticos ao publicado.
* VOLUME: bloco de validação idêntico ao publicado.
* Os 40 testes `test_fase24w_*` passam. A suíte completa e a CI Linux **não** foram executadas pela auditoria.
* Por leitura do código, não achei uso de vela futura nos três módulos. No walk-forward, treino e normalização são anteriores ao ponto previsto.
* Os três módulos e a memória são arquivos novos; a produção não foi alterada.

## Achados graves

### G1. TREND: os critérios cumpridos por H1 são tautológicos
`cenarios_mercado.py:40-46` rotula com eficiência de 60 velas (tendência >= 0,30; lateral <= 0,08). `trend_v2.py:19` abstém abaixo de 0,25 na mesma grandeza. Em toda janela de tendência H1 devolve o V1 (menor eficiência observada 0,3009); em toda lateral devolve WAIT (maior 0,0601). Os 100% de abstenção e os 92,6% de direção são garantidos por construção. O relatório diz "em boa parte circular"; é totalmente. A regra de escolha promoveu H1 usando esse critério.

Com verdade sintética independente do rótulo (500 janelas por tipo, deriva de 0,3 sigma por vela):

| | Direção alta | Direção baixa | WAIT em reversão à média | WAIT em passeio |
|---|---|---|---|---|
| V1 | 91,4% | 93,4% | 0% | 0% |
| H1 | **74,2%** | **72,4%** | 100% | 89,6% |
| H2 | 86,4% | 83,8% | 97,8% | 54,8% |
| H3 | 68,4% | 67,0% | 98,8% | 64,0% |

H1 não atinge os 80% de direção aqui. O número depende da força da deriva escolhida, mas mostra que os 92,6% não se transferem.

Financeiro:
* 1 h: um filtro **aleatório** sobre o V1, com a mesma fração e duração média de WAIT, supera H1 em 27/40 sorteios (BTC) e 25/40 (ETH). O "melhorou contra o V1" não mostra mérito do filtro.
* Diário, 8 pares, desde 2024, com custo: H1 supera o V1 em 3/8; líquido mediano -0,2% contra +22,0% do V1. Antes de 2024: 2/8.

**Correção:** rótulo independente do detector (por exemplo, processo gerador sintético ou anotação em outra grandeza), novo pré-registro e controle aleatório obrigatório. Não promover H2 a partir destes números.

### G2. Memória: lição nunca validada chega à decisão
`diario.py:22` liga toda lição nova ao **primeiro** erro da mesma categoria (`erros[0]`). `promover` consulta a validação desse erro. Cenário executado: registrar erro x1, validar x1, registrar x2 com outro texto, `promover` a lição de x2: aceito, e `licoes_para_decisao` devolve o texto nunca testado. Contraria `memoria_erros.py:3-4`. O defeito é anterior (24-V), mas a nova API o expõe.

**Correção:** `propor_licao` receber o id do erro e ligar a lição a ele; teste com duas lições na mesma categoria.

## Achados médios

### NEURAL
* **M1. Vantagem extinta ainda é declarada** (`neural_v2.py:100-132`: não há teste do período recente). AR 0,3 nos primeiros 70% e ruído depois: 235/500 = 47% declaram vantagem; acerto nos 1000 retornos seguintes 50,1%. Extinta na metade: 13,2%. `prob_alta` sai como se a vantagem existisse hoje. **Correção:** exigir ganho positivo também no terço final fora da amostra.
* **M2. Na janela da produção a detecção é baixa** (`service.py:176` entrega 300 velas). phi=0,2: 25,6% (contra 86,7% com 1000); phi=0,3: 67%; phi=-0,2: 36%. O critério só é cumprido com 1000 retornos. O relatório informa 200 e 400, não 300.
* **M3. "Vantagem" não é explorável em vários casos** (sem custos). AR 0,2 com sigma 0,1%: 89% declaram vantagem, líquido negativo a 0,15% por lado. Preço arredondado a passo grande (2 sigma): 86,7% declaram (autocorrelação negativa do arredondamento), líquido negativo. Com passo pequeno o efeito deve ser desprezível (não medido).
* **M4. Mudança de deriva sem dependência gera alegação.** Inversão de +-0,3 sigma no meio: 42% declaram vantagem; +-0,15 sigma: 4,8%; deriva só no fim: 6,6%.

### TREND
* G1 é o achado principal. Os limites (sem vantagem demonstrada, líquido negativo) estão declarados corretamente no relatório.

### VOLUME
* **M5. "Pico injetado >= 90%" depende da definição criada depois do protocolo.** Com 5x a mediana o resultado é garantido pelo limiar 4x (`volume_v2.py:22`). 3x e 3,5x: 0%; uniforme entre 3x e 10x: 87,5%; 5x o volume da véspera: 66,8%. O critério não está demonstrado de forma robusta.
* **M6. Liquidez natural é circular e não "quase":** `cenarios_mercado.py:59` e `volume_v2.py:23` são a mesma regra (99/99 em todas as datas).
* **M8. Só funciona como descrito em velas diárias.** Em BTC/ETH 1 h (12.510 janelas), `padrao_suspeito` e `divergencia` nunca disparam (limiar de 10%). A produção usa 1 h por padrão (`service.py:56`).
* **M9. Cobertura estreita.** Derrubar e recomprar: 1/786. Faixa ampla (salto 6-40%, volume 2-15x, devolução 40-100%, 1-4 velas): 23,4%. Os limites estão no relatório; a Missão 3 pede "padrões suspeitos", não só alta devolvida.

### Testes e infraestrutura
* **M7. Os testes de causalidade obrigatórios não podem falhar.** `centro.py:43-48`, `test_fase24w_volume.py:69`, `test_fase24w_neural.py:62` e, por usar `centro.causal`, `test_fase24w_trend.py:39` comparam a mesma fatia de entrada duas vezes. Cenário executado: uma estratégia que lê a vela seguinte por variável global é aprovada por `causal`. **Correção:** passar a série inteira alterada à função sob teste (fonte de dados substituível) ou retirar a alegação. O teste de `_walk_forward` do NEURAL é válido.
* **M10. Registro não é atômico** (`memoria_erros.py:46-48`). Categoria inválida grava a experiência, falha no erro, e o reenvio corrigido é recusado com "já registrada". **Correção:** validar categoria antes de gravar, ou usar transação.
* **M11. Vazamento por fuso** (`memoria_erros.py:41`, comparação de texto). Evidência `2026-11-30T23:00:00-03:00` (02:00 UTC) é aceita para decisão às 00:00 UTC. **Correção:** converter para `datetime` com fuso.

## Achados menores

* `neural_v2.py:64`: retornos nulos são excluídos olhando o alvo, o que ao vivo não se sabe.
* `neural_v2.py:127`: basta acertar mais que a classe majoritária, sem significância contra ela (declarado no relatório).
* NEURAL: a estatística foi trocada após reprovar (66% para 87%). Está declarado, o nível e o critério não mudaram e a nova passa em sementes novas (86% em 500). Não considero manipulação.
* NEURAL: o relatório diz que o benefício da trava não foi demonstrado. Nos casos de vantagem extinta/invertida o aviso dispara em 51% a 99%; vale medir sem a trava antes de removê-la. O aviso também dispara em 8% a 13% do ruído, logo "detecta sobreajuste" não está demonstrado.
* NEURAL: a avaliação original tem só quatro famílias nulas. O estresse de quebra de regime não está no JSON.
* TREND: os dados de 1 h terminam em 11/12 (declarado). O autor viu agregados do período de avaliação antes das hipóteses (declarado).
* VOLUME: o critério de 5% passa só no conjunto, não por tipo (declarado). `divergencia`, `colapso` e `rompimento_sem_confirmacao` não têm positivos rotulados.
* Custo computacional: NEURAL cerca de 50 ms por 1000 retornos e 11 ms por 300, coerente com o declarado.

## Resultados a favor

* NEURAL, ruído sem dependência (12 famílias novas, 12.000 séries, inclusive t com 2 graus, GARCH forte, volatilidade AR e deriva forte): 60 falsas, **0,50%** [0,39; 0,64]; nenhuma família acima de 1,3%.
* NEURAL, dependência plantada: AR 0,2 = 86%; AR -0,2 = 86%; -0,3 = 93%; t3 = 92%; GARCH = 82%. Fraca (-0,1): 26%.
* VOLUME, eventos em datas novas dentro do desenho: 99,4%; alta em 2 degraus 99,6%; em 3 degraus 85%. `padrao_suspeito` em todos os dias desde 2024: 18/8640 = 0,21%.

## Limites da auditoria

As séries sintéticas e as variações são escolhas do auditor. Os 8 pares são correlacionados. Todo o histórico já foi examinado: nada aqui prova nem refuta rentabilidade futura. O caso de preço arredondado não é uma nula pura e fica fora do total de 0,50% (com ele: 7,1%).
