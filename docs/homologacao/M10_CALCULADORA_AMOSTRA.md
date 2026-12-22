# M10 — Auditoria matemática do tamanho de amostra para avaliações pareadas (McNemar)

SOMENTE SIMULAÇÃO / análise aritmética. Sem chamadas pagas, sem rede, sem dados de mercado. Código: `research/homologacao/inteligencia_coletiva/ic_amostra.py` (módulo + CLI, só numpy),
dados: `docs/homologacao/dados/m10_calculadora_amostra.json`, tabelas geradas por `ic_doc_amostra.py`, testes: `tests/test_m10_matematica.py`.
Reproduzir: `python research/homologacao/inteligencia_coletiva/ic_amostra.py --gerar` (semente 20261221, 20000 simulações por ponto, ~10 min) e `--acc 0.90 --delta 0.03 --poder 0.8 --disc 0.10` para um cenário.

## 1. Modelo e o fator decisivo: a proporção de discordâncias
Os mesmos n itens são respondidos pela versão A (acurácia `acc0`) e pela versão B (`acc0 + δ`). A tabela 2x2 tem q = P(B certa, A errada) e r = P(A certa, B errada), com **q − r = δ**.
O que decide o poder do McNemar não é δ sozinho, e sim **D = q + r** (só os pares discordantes carregam informação). Dadas as marginais, as quatro células precisam ser ≥ 0:

* ambas certas = acc0 − r ≥ 0; ambas erradas = 1 − acc0 − q ≥ 0  ⇒  **0 ≤ r ≤ min(acc0, 1 − acc0 − δ)**.
* Logo **D ∈ [δ, δ + 2·min(acc0, 1 − acc0 − δ)]**. O mínimo D = δ (nenhum item estragado, r = 0) e o máximo dependem só da acurácia inicial.
* Viável apenas se acc0 + δ ≤ 1. Caso degenerado: 95% → 100% (δ = 5 pp) obriga D = 5% exatamente (r = 0 e a B acerta tudo).
* Consequência prática: com 95% de acurácia inicial a discordância não passa de ~9% (δ = 1 pp); com 87%, chega a 25%. **Quanto maior a acurácia inicial, menos discordância é possível e menos amostra é preciso, mas a estimativa de D precisa vir dos dados.**

## 2. Testes comparados (mesma estatística condicional nos N = b + c discordantes)
* `exato`: binomial condicional bilateral (p = min(1, 2·P(X ≤ min(b,c)), X ~ Bin(N, 1/2)). Tamanho garantido ≤ 5%.
* `assint`: McNemar (b − c)²/(b + c) contra qui-quadrado 1 gl (z = 1,96).
* `assint_cc`: McNemar com correção de continuidade (|b − c| − 1)²/(b + c).
* **Poder por enumeração exata** (soma sobre N ~ Bin(n, D) e b ~ Bin(N, q/D)), não por aproximação normal; fórmula padrão = Connor (1987): n = (z_(α/2)·√D + z_β·√(D − δ²))² / δ².
* O poder do teste exato tem dente de serra em n; `n_min` é o menor n com poder ≥ alvo e `n_robusto` (no JSON) o menor n após o qual o poder fica ≥ alvo na janela seguinte.

Mínimo de discordâncias para o teste exato conseguir rejeitar a 5%: **6** (6 discordâncias todas a favor da B dão p = 2/64 = 0,031; com 5, o menor p possível é 0,0625). Esta é a razão de fundo pela qual a fórmula padrão falha para D pequeno: ela assume que (b − c) é normal, o que é falso com poucas discordâncias.

## 3. n necessário (teste exato, alfa 5%, poder 80%): pares de itens
Colunas: discordância no mínimo possível (D_min = δ), 2%, 5%, 10%, 20% e no máximo possível (D_max). "—" = o valor não cabe nos limites do cenário.

| acc. inicial | melhoria | D possível (min–max) | D_min | 2% | 5% | 10% | 20% | D_max |
|---|---|---|---|---|---|---|---|---|
| 87% | 1 pp | 1%–25% | 790 | 1686 | 4086 | 8032 | 15889 | 19813 |
| 87% | 2 pp | 2%–24% | 394 | — | 1035 | 2043 | 4016 | 4801 |
| 87% | 3 pp | 3%–23% | 263 | — | 463 | 920 | 1800 | 2064 |
| 87% | 5 pp | 5%–21% | 157 | — | — | 337 | 658 | 689 |
| 90% | 1 pp | 1%–19% | 790 | 1686 | 4086 | 8032 | — | 15100 |
| 90% | 2 pp | 2%–18% | 394 | — | 1035 | 2043 | — | 3620 |
| 90% | 3 pp | 3%–17% | 263 | — | 463 | 920 | — | 1536 |
| 90% | 5 pp | 5%–15% | 157 | — | — | 337 | — | 498 |
| 93% | 1 pp | 1%–13% | 790 | 1686 | 4086 | 8032 | — | 10388 |
| 93% | 2 pp | 2%–12% | 394 | — | 1035 | 2043 | — | 2438 |
| 93% | 3 pp | 3%–11% | 263 | — | 463 | 920 | — | 1009 |
| 93% | 5 pp | 5%–9% | 157 | — | — | — | — | 303 |
| 95% | 1 pp | 1%–9% | 790 | 1686 | 4086 | — | — | 7241 |
| 95% | 2 pp | 2%–8% | 394 | — | 1035 | — | — | 1645 |
| 95% | 3 pp | 3%–7% | 263 | — | 463 | — | — | 645 |
| 95% | 5 pp | 5%–5% | 157 | — | — | — | — | — |

### Poder 90% (teste exato)
| acc. inicial | melhoria | D possível (min–max) | D_min | 2% | 5% | 10% | 20% | D_max |
|---|---|---|---|---|---|---|---|---|
| 87% | 1 pp | 1%–25% | 926 | 2160 | 5396 | 10681 | 21200 | 26458 |
| 87% | 2 pp | 2%–24% | 462 | — | 1355 | 2697 | 5340 | 6393 |
| 87% | 3 pp | 3%–23% | 308 | — | 599 | 1208 | 2388 | 2740 |
| 87% | 5 pp | 5%–21% | 184 | — | — | 431 | 867 | 909 |
| 90% | 1 pp | 1%–19% | 926 | 2160 | 5396 | 10681 | — | 20149 |
| 90% | 2 pp | 2%–18% | 462 | — | 1355 | 2697 | — | 4812 |
| 90% | 3 pp | 3%–17% | 308 | — | 599 | 1208 | — | 2034 |
| 90% | 5 pp | 5%–15% | 184 | — | — | 431 | — | 652 |
| 93% | 1 pp | 1%–13% | 926 | 2160 | 5396 | 10681 | — | 13840 |
| 93% | 2 pp | 2%–12% | 462 | — | 1355 | 2697 | — | 3229 |
| 93% | 3 pp | 3%–11% | 308 | — | 599 | 1208 | — | 1325 |
| 93% | 5 pp | 5%–9% | 184 | — | — | — | — | 390 |
| 95% | 1 pp | 1%–9% | 926 | 2160 | 5396 | — | — | 9625 |
| 95% | 2 pp | 2%–8% | 462 | — | 1355 | — | — | 2168 |
| 95% | 3 pp | 3%–7% | 308 | — | 599 | — | — | 841 |
| 95% | 5 pp | 5%–5% | 184 | — | — | — | — | — |

### McNemar assintótico sem correção (80%): note os n MENORES para D pequeno, onde o teste é anticonservador
| acc. inicial | melhoria | D possível (min–max) | D_min | 2% | 5% | 10% | 20% | D_max |
|---|---|---|---|---|---|---|---|---|
| 87% | 1 pp | 1%–25% | 551 | 1456 | 3891 | 7830 | 15691 | 19616 |
| 87% | 2 pp | 2%–24% | 275 | — | 949 | 1945 | 3915 | 4704 |
| 87% | 3 pp | 3%–23% | 183 | — | 396 | 851 | 1737 | 1998 |
| 87% | 5 pp | 5%–21% | 110 | — | — | 291 | 622 | 653 |
| 90% | 1 pp | 1%–19% | 551 | 1456 | 3891 | 7830 | — | 14905 |
| 90% | 2 pp | 2%–18% | 275 | — | 949 | 1945 | — | 3521 |
| 90% | 3 pp | 3%–17% | 183 | — | 396 | 851 | — | 1472 |
| 90% | 5 pp | 5%–15% | 110 | — | — | 291 | — | 459 |
| 93% | 1 pp | 1%–13% | 551 | 1456 | 3891 | 7830 | — | 10192 |
| 93% | 2 pp | 2%–12% | 275 | — | 949 | 1945 | — | 2339 |
| 93% | 3 pp | 3%–11% | 183 | — | 396 | 851 | — | 943 |
| 93% | 5 pp | 5%–9% | 110 | — | — | — | — | 257 |
| 95% | 1 pp | 1%–9% | 551 | 1456 | 3891 | — | — | 7043 |
| 95% | 2 pp | 2%–8% | 275 | — | 949 | — | — | 1554 |
| 95% | 3 pp | 3%–7% | 183 | — | 396 | — | — | 587 |
| 95% | 5 pp | 5%–5% | 110 | — | — | — | — | — |

### McNemar com correção de continuidade (80%)
| acc. inicial | melhoria | D possível (min–max) | D_min | 2% | 5% | 10% | 20% | D_max |
|---|---|---|---|---|---|---|---|---|
| 87% | 1 pp | 1%–25% | 790 | 1689 | 4093 | 8033 | 15889 | 19815 |
| 87% | 2 pp | 2%–24% | 394 | — | 1044 | 2046 | 4017 | 4801 |
| 87% | 3 pp | 3%–23% | 263 | — | 470 | 925 | 1801 | 2064 |
| 87% | 5 pp | 5%–21% | 157 | — | — | 338 | 660 | 692 |
| 90% | 1 pp | 1%–19% | 790 | 1689 | 4093 | 8033 | — | 15102 |
| 90% | 2 pp | 2%–18% | 394 | — | 1044 | 2046 | — | 3624 |
| 90% | 3 pp | 3%–17% | 263 | — | 470 | 925 | — | 1539 |
| 90% | 5 pp | 5%–15% | 157 | — | — | 338 | — | 501 |
| 93% | 1 pp | 1%–13% | 790 | 1689 | 4093 | 8033 | — | 10388 |
| 93% | 2 pp | 2%–12% | 394 | — | 1044 | 2046 | — | 2443 |
| 93% | 3 pp | 3%–11% | 263 | — | 470 | 925 | — | 1011 |
| 93% | 5 pp | 5%–9% | 157 | — | — | — | — | 304 |
| 95% | 1 pp | 1%–9% | 790 | 1689 | 4093 | — | — | 7247 |
| 95% | 2 pp | 2%–8% | 394 | — | 1044 | — | — | 1650 |
| 95% | 3 pp | 3%–7% | 263 | — | 470 | — | — | 654 |
| 95% | 5 pp | 5%–5% | 157 | — | — | — | — | — |

(As tabelas de 90% para os dois testes assintóticos estão no JSON: campo `cenarios[*].por_discordancia[*].assint|assint_cc`.)

Comparação com avaliar as versões em itens DIFERENTES (duas proporções independentes) está no JSON (`n_independente_por_grupo`): por exemplo 90% → 93% com 80% de poder exigiria 1.356 itens por grupo; o pareamento com D = 10% exige 920 pares (e com D = 5%, 463). O pareamento só ajuda se D for pequeno; com D = D_max a vantagem diminui.

## 4. Onde a fórmula padrão falha
Poder e tamanho reais no n dado pela fórmula (80% de poder-alvo; amostra: δ e D até 10%):

| melhoria | D | n da fórmula padrão | discordâncias esperadas | poder real (teste exato) | poder real (McNemar assint.) | tamanho real do McNemar assint. | n exato necessário |
|---|---|---|---|---|---|---|---|
| 1 pp | 1% | 783 | 7.8 | 0.794 | 0.953 | 0.045 | 790 |
| 1 pp | 2% | 1568 | 31.4 | 0.765 | 0.827 | 0.051 | 1686 |
| 1 pp | 5% | 3923 | 196.2 | 0.783 | 0.803 | 0.050 | 4086 |
| 1 pp | 10% | 7847 | 784.7 | 0.791 | 0.801 | 0.050 | 8032 |
| 2 pp | 2% | 391 | 7.8 | 0.794 | 0.954 | 0.045 | 394 |
| 2 pp | 5% | 979 | 49.0 | 0.775 | 0.812 | 0.049 | 1035 |
| 2 pp | 10% | 1960 | 196.0 | 0.783 | 0.803 | 0.050 | 2043 |
| 3 pp | 3% | 260 | 7.8 | 0.794 | 0.954 | 0.045 | 263 |
| 3 pp | 5% | 434 | 21.7 | 0.771 | 0.839 | 0.053 | 463 |
| 3 pp | 10% | 870 | 87.0 | 0.776 | 0.808 | 0.051 | 920 |
| 5 pp | 5% | 155 | 7.8 | 0.792 | 0.954 | 0.045 | 157 |
| 5 pp | 10% | 312 | 31.2 | 0.764 | 0.826 | 0.051 | 337 |

Leitura: (a) com D pequeno a fórmula subestima o n exato em até ~8% (D = δ: 783 contra 790; D = 5% e δ = 1 pp: 3.923 contra 4.086, poder real 0,78; δ = 5 pp e D = 10%: 312 contra 337, poder real 0,76); (b) o McNemar assintótico aprova n menores (ex.: 551 contra 790 em D = δ = 1 pp) porque no regime de ~8 discordâncias o qui-quadrado não vale: o p assintótico é menor que o exato; (c) com D = δ o teste exato é muito conservador (tamanho 1,8% em vez de 5%) e o poder-alvo só é atingido porque todas as discordâncias favorecem a B, hipótese irreal; (d) a pergunta "n para detectar +1 pp" não tem resposta única: de 790 a ~19.800 pares conforme D varie de 1% a 25%.

## 5. Validação Monte Carlo
Para cada ponto (cenário, D, teste) foram simuladas 20000 tabelas multinomiais (semente 20261221) no `n_min` encontrado: o poder simulado reproduz o poder exato dentro do erro de Monte Carlo (EP ≈ 0,003), e o tamanho sob H0 (q = r = D/2) confere com a enumeração.

| teste | pontos | maior |MC − exato| no poder | média | tamanho MC (H0) | tamanho exato (enumeração) |
|---|---|---|---|---|---|
| exato | 124 | 0.0048 | 0.0014 | 0.0184–0.0505 | 0.0180–0.0486 |
| assint | 124 | 0.0042 | 0.0015 | 0.0474–0.0553 | 0.0464–0.0531 |
| assint_cc | 124 | 0.0051 | 0.0014 | 0.0184–0.0512 | 0.0179–0.0486 |

## 6. Conferência independente de números do repositório
`PILOTO_AE_TETO_050.md` informa, para 86 pares e 30% de discordância, poder 0,09 / 0,32 / 0,67 / 0,93 para δ = 0,05 / 0,10 / 0,15 / 0,20. Recalculado aqui por enumeração exata (confere até a 3ª casa) e, para contraste, pelo McNemar assintótico (superestima o poder):

| melhoria δ | poder (fonte: PILOTO_AE_TETO_050.md) | poder recalculado (exato, n=86, D=30%) | poder recalculado (assintótico) |
|---|---|---|---|
| 0.05 | 0.09 | 0.092 | 0.140 |
| 0.10 | 0.32 | 0.318 | 0.410 |
| 0.15 | 0.67 | 0.671 | 0.756 |
| 0.20 | 0.93 | 0.929 | 0.958 |

## 7. Estimativas do Grok / ChatGPT
**Não há texto nem tabela do Grok sobre tamanho de amostra pareada no repositório** (procurado em `docs/homologacao/*GROK*`, `AUDITORIA_RECOMENDACOES_GROK.md`, `docs/finalizacao/*GROK*`, documentos do piloto A/E); a única estimativa afim é a do `PILOTO_AE_TETO_050.md`, confirmada acima. Portanto **os números do Grok não foram comparados nem inventados: NÃO VERIFICADO**. Para comparar, rode a CLI com os parâmetros da tabela dele e compare `n_min` e o n da fórmula padrão; qualquer célula com n abaixo do `n_min` exato do cenário (ou com D fora de [D_min, D_max]) é inconsistente.
Sinais úteis para detectar inconsistência numa tabela alheia: (i) n igual para todas as acurácias iniciais com o mesmo δ e D (isso só é possível quando D é fixado, caso D = δ); (ii) D menor que δ ou maior que o limite de §1; (iii) n incompatível com a fórmula de Connor dado o D declarado.

## 8. Limites desta auditoria
Itens independentes (sem correlação por molde: com agrupamento por molde, o n efetivo cai); mesma discordância D para todas as dimensões; o D real do projeto não foi medido (NÃO VERIFICADO), por isso o cenário prudente é D_max e o otimista D_min. Duas versões do mesmo modelo avaliadas por 1 repetição ignoram a variabilidade da própria resposta (temperatura): o D real inclui ruído de amostragem do modelo, que aumenta D.
