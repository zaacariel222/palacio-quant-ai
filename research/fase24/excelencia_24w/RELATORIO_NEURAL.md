# NEURAL V2 — relatório (experimental, 24-W)

Módulo: `src/palacio/aprimoramento/neural_v2.py`. Produção e V1 não foram alterados. Sem rede e sem IA.
Números completos em `RESULTADO_NEURAL.json`. Nada aqui prova rentabilidade.

## Hipóteses (escritas antes de qualquer medição)
* **H1.** Previsão walk-forward com treino crescente (cerca de 80% dos 1000 retornos avaliados fora da amostra) e teste unilateral a 2,5% com variância HAC mantém a falsa vantagem abaixo de 5% e detecta φ=0,2 em pelo menos 80% dos casos.
* **H2.** Um conjunto parcimonioso de atributos (último retorno e média dos 5 últimos) detecta mais do que os 4 atributos do V1, sem aumentar a falsa vantagem.
* **H3.** A trava de sobreajuste (ganho dentro da amostra muito acima do ganho fora) custa menos de 5 pontos de detecção a φ=0,2.

## O que foi tentado, inclusive o que falhou
1. **Primeira versão (reprovada).** A diferença testada era "acerto do modelo menos acerto da classe majoritária do treino", com o maior p entre HAC e binomial exata. Sementes 50000+: falsa vantagem 57/4000 (1,4%, passou), **detecção φ=0,2 de 661/1000 = 66,1% (reprovou)**. Causa: a referência majoritária oscila perto de 50% e seu ruído dobra a variância da diferença.
2. **Correção, feita depois de ver o resultado acima.** A diferença passou a ser "acerto menos acerto esperado ao acaso com as mesmas proporções de previsões" (Pesaran-Timmermann, variância HAC). Exige ainda acerto maior que o da classe majoritária e ao menos 20 previsões de cada lado. A binomial foi retirada. Os critérios e o nível de 2,5% não mudaram. A escolha foi feita nas sementes 0+ e a confirmação em sementes ainda não usadas (70000+). Como houve essa segunda tentativa, **a validação realmente independente é a do auditor**.
3. O atributo padrão mudou de (1, 5) para só o último retorno, escolhido nas sementes 0+.

**`ic95_diferenca` e `p` referem-se à diferença contra o acaso, não contra `base_fora`.** Quem comparar o intervalo com `acerto_fora - base_fora` verá valores diferentes.

## Resultado das hipóteses
* **H1: reprovada como escrita** (66% com a estatística original). Passa só com a estatística corrigida.
* **H2: confirmada em parte.** Detecção a φ=0,2 (sementes 0+, 500 séries): um atributo 89,0%; dois 83,8%; quatro (janelas 1, 2, 5, 20, parecidos em número com os do V1, não idênticos) 69,4%. Dois superam quatro, mas um supera dois.
* **H3: confirmada a φ=0,2** (89,0% com trava, 91,4% sem). A φ=0,3 a trava custa 6 pontos (93,8% contra 99,8%) e **não reduziu nenhuma falsa vantagem** (18/2000 com e sem). Seu benefício não foi demonstrado; é candidata a virar só um aviso, decisão a tomar antes de nova medição.

## Antes e depois (sementes 70000+, 1000 séries por família, 1000 retornos)
| Falsa vantagem | V1 | V2 (IC95 Wilson) |
|---|---|---|
| Passeio gaussiano | 49,1% | 1,1% [0,6; 2,0] |
| Caudas pesadas (t, 3 g.l.) | 48,0% | 0,7% [0,3; 1,4] |
| Volatilidade agrupada (GARCH) | 47,5% | 0,4% [0,2; 1,0] |
| Com deriva | 26,1% | 0,5% [0,2; 1,2] |
| **Total (4000)** | 42,7% [41,2; 44,2] | **0,68% [0,46; 0,98]** |

| Detecção AR(1) | V1 | V2 (IC95 Wilson) |
|---|---|---|
| φ=0,05 | 53,0% | 4,7% [3,6; 6,2] |
| φ=0,1 | 70,9% | 25,9% [23,3; 28,7] |
| **φ=0,2** | 91,8% | **86,7% [84,5; 88,7]** |
| φ=0,3 | 98,4% | 93,4% [91,7; 94,8] |

A "detecção" do V1 não tem valor: ele alega vantagem em quase metade do ruído puro e nunca se abstém.

## Critérios
| Critério | Exigido | Medido | Situação |
|---|---|---|---|
| Falsa vantagem | limite superior ≤ 5% e nenhuma família > 5% | 0,98%; pior família 1,1% | **passou** |
| Detecção φ=0,2 | ≥ 80% | 86,7% | **passou** (na 2ª versão) |
| Abstenção com < 150 | 100% | 200/200 | **passou** |

## Tensão entre falsa vantagem e detecção
Com n=1000 as duas metas couberam juntas. O preço está nos efeitos fracos (φ ≤ 0,1 quase sempre passa despercebido) e nas amostras menores.

## Outros tamanhos (300 séries por caso)
* Falsa vantagem nas nulas (incluindo uma assimétrica, i.i.d.): entre 0% e 2% em n=200, 400, 1000 e 3000 (limite superior máximo 4,3%).
* Detecção φ=0,2: **0% em n=200**, **41% em n=400**, 92% em n=3000.
* Na prática, abaixo de cerca de 202 fechamentos o V2 **sempre** se abstém (exige 100 previsões fora da amostra), mesmo acima do mínimo de 150.

## Estresse fora do protocolo (500 séries cada, sementes 80000+)
* **Deriva que inverte no meio** (+0,15σ e depois -0,15σ): 30/500 = **6,0%** alegam vantagem, acima de 5%. Há mudança de regime real na série, mas o resultado não significa que o próximo retorno seja previsível. Não foi ajustado.
* Volatilidade que triplica no meio, com deriva: 7/500 = 1,4%.

## Dados reais diários (sem gabarito)
60 janelas de 1001 dias (passo 250, 8 ativos, sobrepostas e correlacionadas): o V1 alega vantagem em 36, o V2 em 12 (XRP responde por 5). Os 20% estão acima da taxa nas nulas sintéticas. Pode ser dependência real fraca ou mudança de regime (ver o estresse acima); **não dá para distinguir aqui** e isso não demonstra lucro depois de custos.

## Custo computacional
Mediana de 51 ms por série de 1000 retornos no V2 contra 125 ms no V1, medidos com a máquina ocupada por outras tarefas. Os testes rodam em cerca de 1 s. A avaliação completa levou 634 s com 5 processos.

## Limites
* Só testa previsibilidade linear da direção a partir do último retorno. Padrões não lineares, de defasagem longa ou de volume passam despercebidos, e nesses casos ele se abstém.
* Não mede o tamanho do retorno nem custos.
* Chamadas repetidas sobre muitas janelas ou ativos são múltiplos testes; a correção fica a cargo de quem chama.
* "Detecta sobreajuste" é uma heurística: o aviso aparece em 6% a 12% das séries, inclusive com sinal verdadeiro.

## Reprodução
```
python research/fase24/excelencia_24w/avaliar_neural.py --dados ../dados24u --processos 5
python -m pytest tests/test_fase24w_neural.py
```
O estresse de quebra de regime foi um script avulso fora do repositório e não está no JSON.
