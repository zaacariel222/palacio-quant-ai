# Fase 24-F — Auditoria independente do motor quantitativo

**Pergunta:** as perdas de 84% a 99% do Lab V2 vêm de um erro no motor ou são reais sob as regras pré-registradas?

**Conclusão verificável:** **não há erro de contabilidade que explique as perdas.**
- Um segundo motor, escrito do zero com caixa, unidades e preço de execução explícitos, reproduz o motor V2 nos dados reais com diferença de no máximo 0,17 ponto percentual no retorno final.
- As perdas vêm, nesta ordem, de quatro fatores:
  1. um universo de ativos que desabou: a mediana dos ativos caiu 82% no período, e só 9% dos ativos subiram;
  2. estratégias somente compradas, quase sempre totalmente investidas;
  3. a regra de escolha, que compra os ativos que mais subiram nas últimas 20 barras;
  4. os custos, que são decisivos só nas famílias de alto giro.

> **Natureza deste documento:** DIAGNÓSTICO. Os dados de 2023–2026 já foram examinados na confirmação de 16/12. Nada aqui é nova confirmação nem evidência de rentabilidade. As configurações usadas são as congeladas no commit 68ffabd, sem nenhuma alteração.

## 1. O que foi implementado
| Arquivo | Conteúdo |
|---|---|
| `motor_ref.py` | Motor de referência independente: caixa, unidades, preço de execução com deslizamento, taxa paga em caixa e livro de operações. Tem dois modos de carteira (`unidades`, realista; `pesos`, réplica da convenção do V2) e confere a identidade contábil a cada barra. Os sinais da F1 (Donchian) e da F4 (momentum) foram reescritos sem reaproveitar código. |
| `test_motor_ref.py` | 21 testes: casos com resultado matematicamente conhecido, comparação entre os dois motores e perturbação do futuro em todas as famílias. |
| `diagnostico_24f.py` | Reprocessamento do período de confirmação, como diagnóstico, nos dois motores, com decomposição das perdas. |
| `DIAGNOSTICO_24F.json` | Saída completa, gerada na VPS em contêiner sem rede e separada da operação oficial. |

## 2. Evidências matemáticas (testes com resultado conhecido)
| Caso | Resultado exato esperado | Resultado obtido |
|---|---|---|
| Preço constante, entrada e saída com taxa t, peso 1/10 | 1 − 0,2t | igual (erro < 1e-15) |
| Com deslizamento s | 0,9 − 0,1t + 0,1·(1−s)/(1+s)·(1−t) | igual (< 1e-14) |
| Crescimento geométrico g por N barras, modo unidades | 0,9 + 0,1·(1+g)^N | igual (rel. < 1e-12) |
| O mesmo, modo pesos (rebalanceado) | (1 + 0,1·g)^N | igual (rel. < 1e-12) |
| Salto de +50% entre o fechamento do sinal e a abertura da execução | 1,0 (nenhum ganho) | 1,0 |
| Ativo deslistado com posição aberta | sai ao último fechamento (−10% → 0,99) | 0,99 |
| 15 candidatos para 10 vagas | os 10 de maior retorno de 20 barras | exatamente esses |
| Identidade contábil (400 barras × 25 ativos, aleatório) | patrimônio final = 1 + Σ(recebido − pago) | igual (< 1e-10) |
| Perturbação do futuro: dados após a barra 1000 trocados ao acaso, em 6 configurações (F1–F5, com e sem regime) | decisões até a barra 1000 inalteradas | inalteradas; depois de 1000, mudam |
| Sinais reescritos (Donchian 20/55/120, momentum 42/168) contra o motor V2 | idênticos | idênticos, também nos dados reais (F1 e F4) |

O caso de crescimento geométrico mostra uma diferença de modelo real. Com g = 5% por barra durante 30 barras:
- **sem rebalanceamento** (posição mantida em unidades), o patrimônio final é **1,332**;
- **com rebalanceamento a cada barra** (convenção do V2), é **1,159**.

O rebalanceamento corta os grandes vencedores. Nos dados reais, porém, esse efeito foi pequeno (seção 4), porque quase não houve grandes vencedores.

No total, 35 testes passam: 21 do motor de referência e 14 do Lab V2.

## 3. Auditoria item a item
| Item | Verificação | Veredito |
|---|---|---|
| Rentabilidade composta | Produto dos retornos por barra (V2) contra patrimônio contábil (referência) | **Correto** |
| Dimensionamento das posições | 1/10 do patrimônio por vaga; testado | **Correto** |
| Distribuição entre ativos | Regra de seleção reescrita e testada | **Correto** (a regra em si é um problema; ver seção 5) |
| Exposição simultânea | Nunca mais de 10 posições (verificado a cada barra); exposição média de 38% a 97% | **Correto** |
| Rebalanceamento | O V2 reajusta para pesos iguais a cada barra **sem cobrar taxa do reajuste** | **Aproximação otimista.** Cobrando o reajuste, as famílias pioram de 0,1 a 1,1 p.p. Não muda nenhuma conclusão |
| Taxas de entrada e saída | 0,15% por lado, pagas em caixa no motor de referência | **Correto** |
| Cobrança duplicada de custos | Os dois motores (giro de pesos contra taxa em caixa) coincidem | **Não há duplicação** |
| Deslizamento | Não modelado no pré-registro; o diagnóstico com +0,1% por lado só piora tudo (F2 vai a −98,5%) | **Ausente, e a ausência é otimista** |
| Alinhamento dos candles | Sinal no fechamento i, execução na abertura i+1; teste do salto | **Correto** |
| Preços de execução | Abertura da barra seguinte | **Correto** |
| Ativos deslistados | O V2 conta retorno 0 quando falta a próxima abertura, perdendo o movimento da última barra; a referência sai ao último fechamento | **Diferença desprezível** (≤ 0,17 p.p. no total) |
| Dados ausentes | 49 barras ausentes no meio das séries em todo o período; o V2 encerra a posição no buraco e reabre depois (operação partida) | **Desprezível** |
| Viés de sobrevivência | O universo da Fase 22 exige ≥ 1.095 candles diários **contados até dez/2026**: exclui ativos listados depois de ~dez/2023 e os que morreram antes de 3 anos | **Viés real, documentado.** Ele **favorece** as estratégias, porque remove os ativos de vida curta; logo, **não** explica as perdas |
| Look-ahead | Perturbação do futuro em todas as famílias e no filtro de regime | **Ausente** |
| Percentual × decimal | Os dois motores calculam a mesma coisa de forma independente | **Correto** |
| Comparabilidade do benchmark | O comprar e manter do V2 é rebalanceado a cada barra entre ~300 ativos, **sem custo de rebalanceamento** (−28,45%); comprar e manter sem rebalanceamento dá **−44,8%** | **Benchmark otimista**, o que tornou os critérios 1 e 6 mais difíceis. Não muda o veredito, porque as famílias ficaram muito abaixo dos dois |
| Integridade do patrimônio | Identidade caixa + posições conferida a cada barra; caixa nunca negativo no modo unidades | **Íntegra** |

**Diferença entre os motores em dados sintéticos** (1.200 barras, modo pesos): até 1,6 p.p. no retorno final, sempre com o V2 levemente mais favorável. A causa são convenções de segunda ordem: o V2 marca de abertura a abertura, ignora as duas últimas barras e cobra a taxa sobre o peso, e não sobre o valor já variado.

## 4. Resultados do diagnóstico (2023–2026, configurações congeladas)
| Família | V2 | Referência (pesos, como o V2) | Referência cobrando reajuste | Referência em unidades (realista) | Unidades **sem taxa** | Unidades + 0,1% de deslizamento |
|---|---|---|---|---|---|---|
| F1 Donchian 120 | −99,22% | −99,23% | −99,38% | −99,03% | **−98,86%** | −99,16% |
| F2 reversão 1,5 | −93,52% | −93,59% | −93,95% | −93,60% | **−45,45%** | −98,46% |
| F3 rompimento 0,5 | −99,16% | −99,16% | −99,28% | −99,43% | **−97,69%** | −99,78% |
| F4 momentum 168 | −97,87% | −97,88% | −98,32% | −98,91% | **−98,62%** | −98,97% |
| F5 regime | −84,33% | −84,16% | −85,29% | −87,37% | **−70,16%** | −92,88% |

Modo unidades, em detalhe:

| Família | Operações | Acerto | PF | Média por operação | Mediana por operação | Exposição média | Posições médias |
|---|---|---|---|---|---|---|---|
| F1 | 822 | 22,6% | 0,63 | −5,24% | −12,52% | 94,3% | 9,6 |
| F2 | 7131 | 54,0% | 0,85 | −0,32% | +0,34% | 53,6% | 5,4 |
| F3 | 4774 | 34,0% | 0,79 | −0,89% | −2,69% | 83,3% | 8,4 |
| F4 | 904 | 29,3% | 0,72 | −3,52% | −9,45% | 97,0% | 9,6 |
| F5 | 2910 | 34,4% | 0,85 | −0,54% | −1,93% | 38,4% | 3,9 |

## 5. Por que as estratégias perderam
1. **O universo desabou.** Dos ativos do universo:
   - 2023: mediana **+56%**, com 82,5% dos ativos em alta;
   - 2024: mediana **−12%**, com 38% em alta;
   - 2025: mediana **−77%**, com **4,5%** em alta;
   - 2026: mediana **−64%**, com **4,1%** em alta.

   No período inteiro, a mediana por ativo foi **−82,4%**, e só **9,2%** dos ativos fecharam positivos.
2. **Ficar comprado o tempo todo.** F1 e F4 ficaram 94–97% investidas, com ~10 posições, enquanto 95% do mercado caía. A F5, com o filtro de regime, ficou 38% investida e perdeu bem menos; mesmo assim, perdeu. **A exposição a condições inadequadas é a principal causa** (hipótese a ser medida na 24-G).
3. **A regra de escolha compra os ativos que mais subiram** (maior retorno de 20 barras). Na F1, os rompimentos no quintil de **maior** volume perderam em média **−11,6%** por operação; no quintil de menor volume, ganharam **+2,9%**. Na F4, o padrão é o mesmo (quintil 5: −6,7%; quintil 1: +1,0%). Comprar picos de volume e de alta foi sistematicamente ruim no período.
4. **Custos:** decisivos só no alto giro.
   - A F2 sairia de −45% sem taxa para −94% com taxa: 7.131 operações pagaram taxas que somam **106% do capital inicial**.
   - Na F5, o custo leva o resultado de −70% para −87%.
   - Na F1 e na F4, o custo é irrelevante: elas perdem mesmo sem taxa.
5. **Ativos que depois foram deslistados** concentram boa parte das perdas:
   - F4: −126% do capital inicial em 220 operações, contra +27% nos demais;
   - F5: −89% contra +2%;
   - F3: −87% contra −12%.

   ⚠️ A classificação "deslistado hoje" usa informação de 2026. Ela **explica** o que aconteceu, mas **não pode ser usada como filtro**. A pergunta útil para a 24-G e a 24-H é se havia **sinais observáveis antes** da deslistagem (liquidez em queda, por exemplo).

## 6. Riscos e limitações deste diagnóstico
- O "resultado em capital inicial" soma resultados em dinheiro; com capitalização, perdas no início pesam mais do que no fim.
- Os quintis de liquidez usam o volume médio de 20 barras **antes** da entrada (sem look-ahead), mas são quintis das operações, não do mercado.
- O motor de referência também não modela impacto de mercado nem a profundidade do livro de ofertas.

## 7. Estratégias rejeitadas
Nenhuma mudança: F1 a F7 continuam **rejeitadas**. O diagnóstico confirma que a rejeição não foi causada por erro do motor.

## 8. Pendências que este diagnóstico cria (para as fases seguintes)
- **24-G:** medir quanto das perdas viria de estar exposto em regimes de queda ampla. As ferramentas são indicadores de amplitude (fração de ativos acima da média), filtro de liquidez **causal** e caixa como posição padrão.
- **24-H:**
  - pré-registrar hipóteses defensivas: rotação ativo/caixa, exposição ajustada pela volatilidade, preferência por liquidez estável e exclusão de picos de volume;
  - corrigir o viés do universo: usar só ativos elegíveis **na data** (pontual), sem exigir 3 anos de vida no futuro;
  - preparar dados genuinamente inéditos para a confirmação.
- **Correções do motor para o V3:**
  - cobrar a taxa do reajuste;
  - modelar deslizamento;
  - usar um benchmark sem rebalanceamento;
  - não encerrar posição em barra ausente.

## 9. Commits
Ver o histórico do branch `claude/fase-21-auditoria` (commit desta auditoria).

## 10. Bloqueios
Nenhum. A operação oficial não foi tocada. Dinheiro real continua desativado. Nada aqui é promessa de rentabilidade.
