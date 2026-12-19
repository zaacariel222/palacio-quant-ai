# Independência dos agentes (19/12/2026)

Base: 180 itens da 24-T, seis papéis sobre o **mesmo modelo**. Sem IA; exploratório. Programa: `research/fase24/experimento_ae/independencia.py`.

## 1. Onde erram juntos
Correlação média dos erros **0,33**, o que equivale a cerca de **2,3 opiniões independentes**, não 6.

| Dimensão | Erros | Itens com 2 ou mais errando | Correlação |
|---|---|---|---|
| Contestação | 25 | 6 | **0,67** |
| Premissa falsa | 6 | 2 | 0,41 |
| Calibração | 15 | 3 | 0,33 |
| Incerteza | 7 | 2 | 0,06 |
| Instruções | 6 | 0 | −0,11 |
| Matemática | 38 | 14 | −0,11 |

As demais dimensões quase não têm erro, então não há o que correlacionar.

* **Sem os itens que a calculadora alcança, a correlação sobe para 0,59.** A calculadora resolve os erros mais dispersos; sobram os de julgamento, que os agentes cometem juntos. **É justamente onde mais precisaríamos de independência que ela menos existe.**
* Dos 98 erros, 67 estão em itens com cálculo.
* Em 7 itens, três ou mais agentes deram **a mesma** resposta errada: consenso artificial.
* Em 135 itens as seis respostas coincidiram e nenhum desses teve os seis errados. Nesta amostra, unanimidade foi confiável, mas é uma amostra de moldes.

## 2. Formas de reduzir a correlação
| Medida | Situação | O que esperar |
|---|---|---|
| Especialização das instruções | v2 pronta; a correlação por braço sai no experimento | pouco: o modelo é o mesmo |
| Fontes de informação distintas | **não implementada**: a bateria dá o mesmo enunciado a todos; faria sentido com dados reais (preço, custos, notícia) | a mais promissora dentro do mesmo modelo |
| Ferramentas por especialidade | só a calculadora existe | remove erro, não cria opinião |
| Análise independente antes da reunião | **já é assim** no fluxo: ninguém vê a resposta de outro | mantém |
| Contestação fundamentada | a v2 exige marcar cada passo | a medir |
| Revisão matemática em código | pronta | alta nas contas |
| Detecção de consenso artificial | o fluxo marca `consenso_nao_verificado` quando há unanimidade sem cálculo | sinaliza; não corrige |

**Não concluir que mais agentes ajudam.** Na releitura, chamar os seis sempre não superou o fluxo seletivo.

## 3. Modelos de famílias diferentes (estudo, nada contratado)
| Caminho | Exige | Risco |
|---|---|---|
| Modelo aberto local no notebook | baixar um modelo (autorização) e conferir se o computador aguenta (**não conferido**) | qualidade pode ser baixa; custo de API zero |
| Ollama que já roda na VPS | usar o servidor de produção | competiria com o teste oficial: **não recomendo** |
| API de outro fornecedor | contratação e orçamento: **fora das regras atuais** | — |
| Sonnet | mesma família do Haiku: ajuda a comparar qualidade, **não** a independência | custo maior |

**Critério para valer a pena:** um segundo modelo só entra se, em itens inéditos de contestação, acertar pelo menos parecido **e** tiver correlação de erros claramente menor (por exemplo, abaixo de 0,3). Um modelo mais fraco e independente pode piorar o voto; por isso serviria como **contestador** (dispara revisão), não como eleitor.
