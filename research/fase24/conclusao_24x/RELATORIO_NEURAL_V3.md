# NEURAL V3 — relatório (experimental, 24-X)

## Pré-registro (escrito antes de qualquer execução da V3)

Candidatos (exatamente três). Todos usam: mínimo de 150 fechamentos, nível de 2,5% e a mesma trava de custo (0,15% por lado:
ganho estimado `|b|·média|x|` por período maior que o custo das trocas de sinal).

* **C1** — coeficiente de defasagem 1 sobre retornos centrados em média móvel de 101 e cortados em ±2,5 desvios robustos; teste t
  bilateral com variância robusta a heterocedasticidade; o terço recente deve ter o mesmo sinal com t ≥ 0,5.
* **C2** — igual a C1, com t recente ≥ 1,0.
* **C3** — previsão walk-forward (treino inicial de 60, reajuste a cada ponto, MQO) e teste de Clark-West unilateral com HAC
  contra a média histórica; o terço recente fora da amostra deve ter ganho médio positivo.

Escolha (só sementes 0–99999, 1000 séries por célula): é elegível quem tiver limite superior do IC95 de falsa vantagem ≤ 5% em
todas as células nulas (4 famílias × 5 tamanhos). Entre os elegíveis com detecção φ=0,2 em 300 fechamentos ≥ 80%, vence o que menos
alega vantagem extinta (AR 0,3 nos primeiros 70% e ruído depois, 300 fechamentos); se nenhum atingir 80%, vence o de maior detecção.
Confirmação: uma única execução, sementes 2000000+, 1000 séries por célula.

---

Tudo abaixo foi escrito depois das execuções. Números completos em `RESULTADO_NEURAL_V3.json`. Só dados sintéticos: nada aqui
mede rentabilidade em mercado. Módulo: `src/palacio/aprimoramento/neural_v3.py`; a V2 e a produção não foram alteradas.

## Parecer

* **A meta de 80% em φ=0,2 com 300 velas NÃO foi alcançada**: 79,1% [76,5; 81,5] na confirmação (V2: cerca de 25%).
* **Histórico mínimo, entre os tamanhos testados, que atinge a meta: 600 fechamentos** (97,5%). Entre 300 e 600 não foi medido.
* Não é impossível em teoria com 300: um oráculo que usa o tamanho dos retornos chega a 94% (90% sem conhecer o sinal de φ).
  Este candidato perde poder nas travas de persistência e custo.
* Falsa vantagem: passa em todas as 20 células (maior limite superior do IC95: 4,13%). Com menos de 150 velas abstém 200/200.
* **M1 (vantagem extinta) NÃO foi resolvido**; com 300 velas é pior que na V2. M4 melhorou. M3 melhorou em parte.

## Por que a V2 cai de ~87% (1000) para ~26% (300)

Desenvolvimento, φ=0,2; 1000 séries em 300 e 500 em 1000.

| Variante | 300 | 1000 |
|---|---|---|
| V2 completa | 24,5% | 86,0% |
| sem a trava de sobreajuste | 24,7% | 89,0% |
| sem nenhuma trava (só o teste, p ≤ 2,5%) | 25,1% | 89,0% |
| idem, nível 5% | 35,8% | 94,2% |
| idem, nível 10% | 49,1% | 97,4% |
| treino inicial 60 (em vez de 100/200) | 27,5% | 90,2% |
| treino inicial 30 | 27,4% | 89,8% |
| oráculo conhece φ, direção, mesmo trecho fora da amostra (198 pontos em 300) | 40,6% | 97,2% |
| oráculo conhece φ, direção, amostra toda | 55,7% | 97,4% |
| oráculo conhece φ e σ, usa o tamanho dos retornos | 92,8% | 100% |

* **As travas não são a causa** (menos de 1 ponto em 300) e **o treino mínimo quase não é** (cerca de 2 pontos).
* A causa principal é a **medida**: contar só acertos de direção. φ=0,2 dá apenas 6,4 pontos acima de 50% (`arcsin(φ)/π`);
  com 198 previsões o erro padrão é 3,6 pontos (z ≈ 1,8, abaixo de 1,96). Nem conhecendo φ se passa de ~44% (teórico) assim.
* Do resto: descartar um terço dos 300 pontos como treino custa ~15 pontos no oráculo, e estimar o modelo (em vez de conhecer φ)
  outros ~15. Afrouxar o nível ajuda pouco e aumentaria a falsa vantagem (não medida nesses níveis).

## Candidatos (desenvolvimento)

| | maior limite superior nas nulas | φ=0,2 em 300 | em 600 | extinta (AR 0,3 em 70%), 300 |
|---|---|---|---|---|
| **C1** | 4,94% | **79,3%** | 98,1% | 38,2% |
| C2 | 4,02% | 71,3% | 94,8% | 22,2% |
| C3 | 2,09% | 71,4% | 98,0% | 45,4% |

Os três elegíveis; nenhum chegou a 80% em 300, então pela regra venceu o de maior detecção: **C1**. O limite de 4,94% de C1
ficou rente aos 5%; na confirmação foi 4,13%. A escolha não foi revista depois da confirmação.

## Confirmação (sementes 2000000+, 1000 séries por célula, execução única)

Detecção ("vantagem", já com a trava de custo). Entre parênteses: dependência estatística antes da trava de custo.

| φ | 300 | 600 | 1000 | 2000 | 5000 |
|---|---|---|---|---|---|
| 0,05 | 5,7% | 8,3% | 5,4% (13,3%) | 1,2% (26,9%) | 0,1% (64,8%) |
| 0,1 | 22,2% | 42,8% | 45,9% (64,1%) | 47,8% (92,3%) | 45,9% (100%) |
| **0,2** | **79,1%** | 97,5% | 99,8% | 100% | 100% |
| 0,3 | 99,2% | 100% | 100% | 100% | 100% |

Limite teórico aproximado (gaussiano; oráculo de magnitude, unilateral 2,5%, sem travas nem custo):

| φ | 300 | 600 | 1000 | 2000 | 5000 |
|---|---|---|---|---|---|
| 0,05 | 14% | 23% | 35% | 61% | 94% |
| 0,1 | 41% | 69% | 89% | 99% | 100% |
| 0,2 | 94% | 100% | 100% | 100% | 100% |
| 0,3 | 100% | 100% | 100% | 100% | 100% |

A queda da "vantagem" em φ fraco com histórico longo é intencional: a dependência é vista, mas o ganho estimado não paga 0,15%
por lado (com σ=2%, o ponto de equilíbrio fica perto de φ=0,09). O JSON traz também o limite pelo acerto de direção.

Falsa vantagem (IC95 superior):

| Família | 300 | 600 | 1000 | 2000 | 5000 |
|---|---|---|---|---|---|
| gaussiana | 2,4% (3,6) | 1,4% (2,3) | 0,4% (1,0) | 0% (0,4) | 0% (0,4) |
| caudas pesadas | 1,9% (3,0) | 0,1% (0,6) | 0% (0,4) | 0% (0,4) | 0% (0,4) |
| vol. agrupada | 2,6% (3,8) | 1,6% (2,6) | 0,5% (1,2) | 0% (0,4) | 0% (0,4) |
| deriva | 2,9% (4,1) | 1,4% (2,3) | 0,5% (1,2) | 0% (0,4) | 0% (0,4) |

Com 300 velas a V3 alega mais falsas vantagens que a V2 (cerca de 2,5% contra ~1%), ainda dentro do critério.

Custo por decisão (mediana): V3 0,5 a 1,9 ms em todos os tamanhos; V2 8 ms (300), 34 ms (1000), 283 ms (5000).

## Achados M1, M3 e M4 (estresse; alegação de vantagem)

| Caso | V3 300 | V3 1000 | V2 300 | V2 1000 |
|---|---|---|---|---|
| M1: AR 0,3 extinto em 70% | **40,2%** | **43,6%** | 18,8% | 40,0% |
| M1: extinto em 50% | 22,8% | 22,2% | 5,4% | 15,2% |
| M4: deriva inverte ±0,3σ | 1,8% | 0,4% | 5,0% | 41,0% |
| M4: inverte ±0,15σ | 2,6% | 0% | 1,0% | 5,8% |
| M4: deriva só no fim | 2,5% | 0,1% | 3,6% | 6,4% |
| M3: AR 0,2 com σ=0,1% | 0% | 0% | 27,8% | 83,4% |
| M3: preço arredondado (passo 2σ) | 4,5% | **21,5%** | 0% | 65,6% |

* **M1:** exigir t ≥ 0,5 no terço recente não basta: esse terço (cerca de 100 pontos) ainda pode conter parte do trecho com
  dependência, e o ruído passa o limiar em cerca de 30% das vezes. Quando há extinção dentro da janela de 300, 82/200 alegam e o
  líquido médio nos 1000 retornos seguintes é **-0,14% por período** (1% positivos). Quem usar precisa tratar isto como risco aberto.
* **M3:** a trava de custo elimina o caso de σ pequeno. No preço arredondado sobra 21,5% em 1000; em 6 alegações (de 200, janela
  300) o líquido médio foi +0,01% e só 33% positivas. A trava estima o ganho na própria amostra; não é um backtest.
* **M4:** a média móvel de 101 resolve os casos testados. Saltos de volatilidade, deriva oscilante curta e outras quebras não foram medidos.
* Em AR 0,2 estacionário, 160/200 alegam em 300 e o líquido futuro médio é +0,19% por período (100% positivos), em série sintética.

Correção declarada: a primeira medida de líquido do caso extinto punha a extinção depois da janela de 300 (media outra coisa).
Foi refeita só essa célula descritiva, com as mesmas sementes; nenhuma decisão, candidato ou limiar mudou.

## Limites e interface

* Só vê dependência linear de defasagem 1. `vantagem` significa "dependência persistente na amostra e acima do custo estimado";
  diferente da V2, **não é acerto comprovado fora da amostra**.
* Mesmas chaves da V2, mas `ic95_diferenca` e `p` referem-se ao coeficiente; `acerto_fora`/`base_fora` são informativos;
  `sobreajuste` é sempre falso (a V3 não tem essa heurística); há a chave extra `dependencia`.
* A trava de custo supõe posição comprada/vendida. Para só compra, a viabilidade precisa ser reavaliada por quem usar.
* φ negativo, φ=0,2 com caudas pesadas ou GARCH e dados reais não foram medidos.
* Chamadas sobre muitos ativos ou janelas são testes múltiplos (~2,5% de falsas por chamada com 300 velas).
* Recomendação: uso experimental apenas. Preferir ≥ 600 fechamentos; não usar como autoridade de decisão enquanto M1 estiver aberto.

## Reprodução
```
python research/fase24/conclusao_24x/avaliar_neural_v3.py desenvolvimento
python research/fase24/conclusao_24x/avaliar_neural_v3.py confirmacao   # recusa repetir se o JSON já tiver a confirmação
python -m pytest tests/test_fase24x_neural.py
```
