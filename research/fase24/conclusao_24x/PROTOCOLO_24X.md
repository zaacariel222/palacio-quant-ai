# 24-X — protocolo fixado ANTES das versões V3 (19/12/2026)

Experimental. Nenhum dado a partir de 2026-12-16. Sem chamada paga. Sem alterar produção, sombra V3, teste oficial ou o experimento A/E.
Todo o histórico já foi examinado: nada aqui prova rentabilidade.

## Congelados (não modificar)
`cognicao/instrucoes_v2.py`, `verificacao/calculo_v2.py`, `coletivo/{memoria_controlada,conselho_t,memoria}.py`, `cognicao/bateria_t.py`,
`research/fase24/experimento_ae/{experimento.py,experiencias_24t.json,itens_externos.json,protocolo.json}` e o que o protocolo listar.

## Regra comum
Máximo de 3 candidatos por frente, escritos antes de rodar. Escolha SÓ no desenvolvimento. A confirmação roda uma única vez, com o
candidato e o teste estatístico já fixados; é proibido trocar de estatística, limiar ou candidato depois de vê-la. Tudo é relatado.

## NEURAL V3 (`aprimoramento/neural_v3.py`, mesma interface de `neural_v2.analisar`)
Tamanhos: 300, 600, 1000, 2000, 5000 fechamentos. Desenvolvimento: sementes 0–99999. Confirmação: sementes 2000000+, 1000 séries por célula.
* Falsa vantagem: limite superior do IC95 ≤ 5% em CADA tamanho e em cada família nula (gaussiana, caudas pesadas, volatilidade agrupada, deriva).
* Detecção AR(1) φ=0,2: meta ≥ 80%. Relatar φ = 0,05, 0,1, 0,2, 0,3 em todos os tamanhos, o limite teórico aproximado em cada um e o custo por decisão.
* Se 80% com 300 velas não for alcançável, declarar e dizer qual o histórico mínimo que atinge a meta.

## VOLUME V3 (`aprimoramento/volume_v3.py`, `sinais(candles) -> set[str]`, mesmos nomes do V2, velas de 1 h)
Dados BTC/ETH 1 h. Desenvolvimento antes de 2025-03-01; confirmação de 2025-03-01 ao último candle disponível.
* Injeção em série real: numa vela, preço sobe k×σ (σ = desvio dos retornos das 720 velas anteriores) com volume = m × mediana da mesma
  hora do dia nos 30 dias anteriores; devolve ≥ 80% do salto em 1 a 3 velas. Caso principal k=6, m=6: detecção `padrao_suspeito` ≥ 80%.
  Relatar a grade k∈{4,6,10}, m∈{3,6,12}, e o movimento inverso (queda e recompra).
* Alertas `padrao_suspeito` em velas naturais (sem injeção): ≤ 0,5% das velas; em rompimentos legítimos (alta forte que se mantém 24 h): IC95 superior ≤ 5%.
* Volume alto sozinho nunca é `padrao_suspeito`. "Suspeito" é anomalia, nunca manipulação.

## TREND (`aprimoramento/trend_v3.py`; diários, 8 pares; só compra, exposição ≤ 1, sem alavancagem)
Hipóteses (exatamente estas três, sem busca de parâmetros):
* T1 momento de série temporal: exposição 1 se retorno dos últimos 90 dias > 0, senão 0; revisão semanal.
* T2 T1 com alvo de volatilidade: exposição = min(1, 40% a.a. / volatilidade realizada de 30 dias); ajusta só se mudar ≥ 0,10.
* T3 filtro de longo prazo: exposição 1 se fechamento > média de 200 dias, senão 0; revisão semanal.
Comparar com: TREND original (V1), caixa, comprar e manter, cruzamento de médias 20/50, e ≥ 500 controles aleatórios com MESMA exposição média e MESMO número de trocas.
Custo: 0,15% por lado sobre o volume negociado, execução na abertura seguinte. Avaliação: 2025-03-01 a 2026-12-15 (o anterior só aquece indicadores).
**Vantagem demonstrada** só se: líquido > 0 na carteira igualmente ponderada E supera o percentil 95 dos controles em ≥ 6 dos 8 pares. Senão, resultado negativo.
