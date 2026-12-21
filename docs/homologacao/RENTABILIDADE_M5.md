# Rentabilidade M5: resultados (exploratórios) das hipóteses novas e comparação com tudo o que já foi testado

Branch `claude/m5-rentabilidade`. SIMULAÇÃO. Pré-registro: `PRE_REGISTRO_M5.md` (commit anterior a qualquer execução). Matriz de reaproveitamento: `MATRIZ_HIPOTESES_GROK.md`. Resultados brutos agregados: `docs/homologacao/dados/m5_resultados.json` e `m5_dados.json` (duas execuções seguidas: SHA-256 idêntico; sem candles nem funding bruto). Reprodução: `research/homologacao/rentabilidade_m5/m5_executar.py` (usa o motor e a estatística de `baixa_frequencia`, importados).

## Veredito

**NENHUMA ESTRATÉGIA APROVADA.** M5-2, M5-3 e M5-4 foram **REPROVADAS** pelo mesmo critério que reprovou H-LF1/2/3: o critério 2 (o limite inferior do IC95% da diferença de retorno diário contra o comprar-e-manter de **mesma exposição** é negativo nas três). Os outros cinco critérios passaram nas três. Em linguagem simples: todas ganham do caixa de forma significativa (efeito dominado por 2020-2021 e pelo prêmio de risco de estar comprado em BTC/ETH), nenhuma demonstra que o *timing* acrescenta algo além de estar comprado na mesma proporção do tempo.

* Tudo é **exploratório**: todo o histórico (2019 → 2026-12-14) já havia sido consultado; não existe resultado "fora da amostra". Só dados prospectivos (≥ 2026-12-16, `PROTOCOLO_PROSPECTIVO_CONGELADO.md`) podem confirmar.
* **M5-1 (TSMOM 30d + redução de exposição em crises) não foi rodada:** coberta por H-LF2 (reutilizado; ver matriz).
* Contagem para Holm e Sharpe deflacionado: família fixa de 6 testes; N = 154 (sensibilidade 300), contando todas as hipóteses anteriores.

## 1. Dados e cobertura
* Candles diários BTCUSDT/ETHUSDT: os mesmos arquivos de `GROK_RESEARCH_HANDOFF.md`. O executor aborta se o SHA-256 das linhas ≤ corte diferir do pré-registrado; conferiu. Janela M5-2/M5-3: 2019-01-31 → 2026-12-14 (2.875 dias, 7,87 anos).
* **Funding (M5-4): ACESSÍVEL e executado.** GET público somente leitura, sem credencial, host `fapi.binance.com`, rota `/fapi/v1/fundingRate`, 1 sequência de requisições por ativo (2 no total, ≤ 1/s, `endTime` ≤ 2026-12-14 23:59:59.999 UTC), salvo fora do git. BTC: 7.958 liquidações de 8 h (desde 2019-09-10); ETH: 7.724 (desde 2019-11-27); cobertura de 100% desde o início de cada série; nenhum registro ≥ 2026-12-15. SHA-256 dos arquivos locais em `m5_dados.json`. Janela M5-4: 2019-12-03 (primeiro dia com funding de 7 dias para os dois ativos) → 2026-12-14 (7,04 anos). A resposta foi lida da API como veio; **não verifiquei o funding contra outra fonte** (NÃO VERIFICADO além da coerência de cobertura).

## 2. Resultados principais (cenário oficial: taxa 0,10% observada + slippage 0,05% estimado, por lado)
| Estratégia | Retorno líq. % | Anualiz. % | Queda máx. % | Sharpe | Ops | Custos US$ (taxa obs. / slippage est.) | Expo. média % |
|---|---|---|---|---|---|---|---|
| M5-2 momentum ponderado por volume | 6 787,4 | 71,2 | −55,5 | 1,42 | 185 | 64 963 (43 309 / 21 654) | 55,0 |
| B&H exposição equiv. a M5-2 | 667,6 | 29,5 | −75,2 | 0,73 | 2 | — | 90,1 |
| M5-3 tendência + reversão | 941,0 | 34,7 | −47,3 | 0,94 | 344 | 41 044 (27 363 / 13 681) | 51,6 |
| B&H exposição equiv. a M5-3 | 626,1 | 28,6 | −74,9 | 0,72 | 2 | — | 89,0 |
| M5-4 TSMOM + filtro de funding (janela 2019-12-03→) | 1 402,5 | 47,0 | −40,6 | 1,19 | 213 | 23 477 (15 651 / 7 826) | 45,8 |
| B&H exposição equiv. a M5-4 (mesma janela) | 312,6 | 22,3 | −73,5 | 0,64 | 2 | — | 85,1 |
| H-LF1 na janela de M5-2/3 (referência, resultado reutilizado) | 4 629,9 | 63,2 | −49,1 | 1,26 | 219 | 70 180 | 55,4 |
| H-LF1 na janela de M5-4 (referência descritiva) | 3 621,1 | — | −42,9 | 1,28 | — | — | — |
| B&H 50/50 (janela de M5-2/3) | 1 212,3 | 38,7 | −77,1 | 0,83 | 2 | 212 | 100 |
| B&H 50/50 (janela de M5-4) | 681,6 | 33,9 | −77,7 | 0,77 | 2 | — | 100 |
| Caixa | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

A exposição média do B&H equivalente (fração constante comprada no 1º dia) sobe para ≈ 85-90% porque a parte comprada valoriza e o caixa não (medida pelo motor, igual ao pré-registro anterior). Os retornos de 4 dígitos vêm de 7,9 anos compostos com US$ 10.000 simulados, em sua maior parte dos ciclos 2020-2021; não são projeção. Os custos totais de M5-2 equivalem a 6,5 vezes o capital inicial: o resultado líquido é grande só porque o bruto foi maior ainda; isso não muda o julgamento do critério 2.

### Sensibilidade de custos (retorno líquido %)
| | baixo | oficial | elevado | estresse |
|---|---|---|---|---|
| M5-2 | 7 525,6 | 6 787,4 | 6 178,5 | 4 656,2 |
| M5-3 | 1 180,8 | 941,0 | 762,2 | 389,9 |
| M5-4 | 1 585,6 | 1 402,5 | 1 253,5 | 889,7 |

## 3. Inferência (bootstrap estacionário, bloco 20, 5.000, semente 20261222; Holm sobre 6 testes, α = 0,05 unilateral)
| Hipótese | Dif. média diária vs B&H equiv. (IC95%, pb) | p / p Holm | Dif. vs caixa (IC95%, pb) | p / p Holm | ΔSharpe vs B&H equiv. (IC95%; descritivo) | DSR N=154 / 300 |
|---|---|---|---|---|---|---|
| M5-2 | [−1,62; +12,79] | 0,0734 / 0,2202 | [+8,31; +27,69] | 0,0004 / 0,0024 | [0,20; 1,19] | 0,901 / 0,858 |
| M5-3 | [−7,43; +4,50] | 0,7023 / 0,7023 | [+3,05; +18,14] | 0,0032 / 0,0128 | [−0,10; 0,53] | 0,482 / 0,399 |
| M5-4 | [−5,98; +10,94] | 0,3059 / 0,6119 | [+4,13; +21,17] | 0,0018 / 0,0090 | [−0,02; 1,14] | 0,683 / 0,601 |
pb = pontos-base por dia (1 pb = 0,01%). DSR < 0,95 não rejeita "Sharpe nulo" após deflação (limite: a premissa de retornos independentes é uma limitação declarada).

## 4. Os 6 critérios do pré-registro
| Hipótese | 1 retorno>0 | 2 IC>0 vs B&H equiv. e Holm<0,05 vs caixa | 3 queda ≤ B&H 50/50 | 4 retorno>0 (elevado) | 5 regimes e folds | 6 percentil ≥ 95 | Veredito |
|---|---|---|---|---|---|---|---|
| M5-2 | passa | **FALHA** | passa | passa | passa (folds 8/8) | passa (99,9%) | REPROVADA |
| M5-3 | passa | **FALHA** | passa | passa | passa (folds 6/8) | passa (98,9%) | REPROVADA |
| M5-4 | passa | **FALHA** | passa | passa | passa (folds 6/8) | passa (99,7%) | REPROVADA |
Controle aleatório de giro equivalente (1.000 trajetórias): média de 436,7% (p5–p95 17,3 a 1 415,2) para M5-2; 388,4% (153,7 a 746,1) para M5-3; 191,5% (−25,6 a 600,9) para M5-4. Bater o controle mostra que o *momento* das posições importa mais que sorteio com o mesmo giro; é compatível com o prêmio de tendência e **não** prova superioridade sobre o B&H de mesma exposição.

### Estabilidade (retorno composto %, oficial)
| | R1 acima SMA200 | R1 abaixo | R2 vol. baixa | R2 vol. média | R2 vol. alta |
|---|---|---|---|---|---|
| M5-2 | 1 410 | 140 | 300 | 770 | 80 |
| M5-3 | 410 | 30 | 90 | 130 | 110 |
| M5-4 | 820 | 60 | 270 | 250 | 20 |
Folds anuais, M5-2: +65, +400, +94, +26, +39, +38, +36, +32 (todas positivas). M5-3: +38, +242, +47, −4, +28, +27, +9, −12. M5-4: +147, +153, −25, +59, +49, +34, +2, 0. O retorno de todas depende muito da fold 2 (2020-2021).

## 5. Leitura honesta de cada hipótese
* **M5-2 (volume):** a mais próxima de passar. Com exposição média igual à de H-LF1 (55,0% contra 55,4%) e menos operações (185 contra 219), fica com p bruto 0,073 contra o B&H equivalente, mas Holm sobre 6 testes leva a 0,22, e o IC95% inclui zero. A comparação direta M5-2 × H-LF1 **não é um teste pré-registrado**; a diferença de retorno (6 787% contra 4 630%) é descritiva. A família `volume` da Fase 06 já havia sido rejeitada com formulação diferente. Resultado: candidata a nada; interessante para observar nos dados prospectivos (já congelada no protocolo).
* **M5-3 (tendência + reversão):** pior risco-retorno que H-LF1 (Sharpe 0,94 contra 1,26; 344 operações, giro alto). Os sinais ficaram correlacionados negativamente (ρ ≈ −0,28 em BTC e ETH, portanto dentro do limite de 0,30 de descorrelação declarado), mas a combinação **não** gerou vantagem sobre exposição equivalente (p Holm 0,70). Coerente com a evidência anterior contra reversão em BTC/ETH.
* **M5-4 (funding como filtro de crowding):** o limiar fixo de 0,03% por 8 h bloqueou 10,6% dos dias. Contra H-LF1 **na mesma janela**, o filtro reduziu muito o retorno (1 402% contra 3 621%) e melhorou pouco a queda máxima (−40,6% contra −42,9%): o funding alto ocorreu sobretudo em fases de alta forte, que o filtro deixou de capturar. Reprovada como as demais; nenhuma melhora sobre a base H-LF1.

## 6. Comparação com todas as experiências anteriores
| Experiência | Resultado reutilizado / novo | Aprovada? |
|---|---|---|
| Sistema original (429 operações, 2025-03→2026-12) | −US$ 743,51 (−7,44% se capital US$ 10.000); custos US$ 607,93; bruto médio −0,068% por operação | não |
| Fase 06 (145 configurações, 9 famílias) | 0/145 após Holm; menor p bruto 0,0011 | não |
| Campeonato, `nao_operar`, 8 filtros | sem vencedor; "caixa" é a melhor referência de 2026 | não |
| H-LF1 / H-LF2 / H-LF3 (`baixa_frequencia.json`) | +4 630% / +1 569% / +5 222%; reprovadas no critério 2 | não |
| **M5-2 / M5-3 / M5-4 (esta rodada)** | +6 787% / +941% / +1 403% (janelas citadas); reprovadas no critério 2 | **não** |
Janela comum curta (2025-03→2026-12), para contexto, só H-LF: H-LF1 +65,2%, H-LF2 +36,1%, H-LF3 +61,6% contra −7,44% do original e −48,6% do B&H 50/50 (22 meses; não generaliza). Os resultados M5 nessa janela curta não foram calculados (não pré-registrado).

## 7. O que falta para validar
1. **Dados prospectivos** (≥ 2026-12-16): coletar com o coletor manual e avaliar com o protocolo congelado. Em 30/60/90 dias o poder é de 1,8% a 2,9% para Sharpe verdadeiro 1 (teto): só se consegue reprovar cedo. Aprovar exige ≥ 365 dias e, para Sharpe 1 com 80% de poder, ≈ 10,5 anos.
2. **Medir o slippage real** (HF-3 / `CUSTOS_REAIS_EXECUCAO.md`): o slippage de 0,05% por lado continua premissa estimada; a taxa de 0,10% é observada em tabela pública.
3. Critério 2 em dados novos: o que nenhuma hipótese demonstrou é que o timing supera o B&H de mesma exposição.
4. Nada aqui autoriza dinheiro real, promoção ou ligação à produção.

## 8. Limitações
* Retornos assumidos independentes no Sharpe deflacionado e no cálculo de poder; cripto tem caudas pesadas e clusters de volatilidade.
* Viés de sobrevivência (BTC e ETH) e um ciclo dominante (2020-2021).
* Slippage estimado, não medido; spread não somado (embutido).
* O funding foi lido de uma única fonte e não foi reconferido.
* Os testes automáticos (`tests/test_m5.py`, `tests/test_prospectivo.py`) usam só dados sintéticos e rede mockada; a primeira coleta prospectiva real nunca foi executada.
* O cálculo confirmatório prospectivo (≥ 365 dias) não está automatizado.
