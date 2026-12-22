# Reprodução independente da análise MAE/MFE do gestor (429 operações)

Simulação apenas. Sem rede, sem chamadas pagas, sem dado reservado (corte duro em 2026-12-16), sem otimização de parâmetros.
Código: `research/homologacao/mae_mfe/` (`mm_core.py`, `mm_operacoes.py`, `mm_analise.py`, `mm_comparar.py`). Testes: `tests/test_mm_mae_mfe.py`.
Saídas: `mm_operacoes.csv` (429 linhas) e `mm_resultado.json`. Reprodução: `PALACIO_DADOS_REAIS=<pasta com BTCUSDT_1h.csv e ETHUSDT_1h.csv> python mm_analise.py`.

## CSV DO GESTOR NÃO ENCONTRADO
O CSV do gestor (o auditor Grok o chama `Palacio_MAE_MFE_429.csv`) não está no repositório nem no disco. Por isso **nenhum número aqui foi conferido contra ele**.
Quando for entregue: `python research/homologacao/mae_mfe/mm_comparar.py --csv <arquivo> [--map '{"col_gestor":"col_aqui"}']`. O comparador junta por `id` ou (ativo, entrada), reconhece apelidos de colunas e compara com tolerâncias declaradas (pct 0,0051 p.p.; USD e preço 0,011; datas e flags exatos), aceita MAE com sinal invertido (marca `sinal_diferente`) e devolve AUSENTE para coluna que o CSV não tem (nunca assume OK).

## Dados e limite de resolução
- Operações: `research/fase24/auditoria_24k/OPERACOES_24K.json` (simulação 24-J/24-K; todas **long**; BTC 211, ETH 218).
- Candles: **1h** locais (BTC e ETH, 2021-12-11 a 2026-12-11; uma lacuna em mar/2023, fora das operações). Não existe resolução menor. A ordem de high/low dentro da hora é desconhecida: MAE/MFE são extremos das velas, não preços executáveis.
- 2 operações (428 e 429, saídas em 2026-12-14) **não têm candles locais** (a base termina em 12-11): ficam fora de MAE/MFE e do replay (427 completas).

## Definições (testadas contra os dados, não assumidas)
Posição = velas com início em [entrada, saída) (inclui a vela de entrada, exclui a que começa na saída). Confirmado nos dados: preço de entrada = fechamento da vela anterior em 427/427 conferíveis; preço de saída TREND = fechamento da última vela em 347/347; alvo tocado pela máxima da janela em 34/34; stop tocado pela mínima em 46/46; líquido recomputado difere do registrado em no máximo 0,00005.
MAE = min(low)/entrada − 1, MFE = max(high)/entrada − 1 (long; short simétrico, testado), em % do preço de entrada; USD = % × nocional. Como a última vela de saídas por alvo/stop contém movimento posterior à saída, o CSV traz também `mae/mfe_pct_sem_ult_vela` (limite inferior). Preço de equilíbrio = entrada × (1+0,05%)(1+0,10%) / ((1−0,05%)(1−0,10%)) (custos oficiais do simulador: taxa 0,10% e deslizamento 0,05% por lado), o mesmo que a Grok cita.

## Reconciliação das contagens
| líquido > 0 | líquido < 0 | líquido = 0 | bruto > 0 |
|---|---|---|---|
| 131 | **298** | 0 | 152 |

131 + 168 = 299 não fecha porque **168 não é o total de perdedoras**: há 298 perdedoras (líquido < 0). Os 168 do gestor são, com alta probabilidade, as perdedoras **com algum fechamento horário acima do equilíbrio**; as outras 130 (298 − 168) são as que nunca fecharam acima. Aqui: dentre as 297 perdedoras com candles, **167** tiveram ao menos um fechamento horário ≥ equilíbrio (148 de 251 saídas TREND; 19 de 46 stops) e 130 não. 167 + a op 429 (perdedora sem candles) = 168 só se a 429 também tiver um fechamento acima: **plausível, não verificável** aqui. A coincidência 130 (perdedoras sem) e 130 (vencedoras completas) é numérica, sem relação.
(A Grok cita "297/298 perdedoras com movimento favorável": 297 é exatamente o nº de perdedoras completas aqui; ele próprio declarou não ter verificado.)

## Perdedoras x vencedoras
- Todas as 130 vencedoras completas têm fechamento acima do equilíbrio (por construção do líquido > 0). Perdedoras: 167/297 (56%).
- MAE <= −1%: vencedoras 27/130 (21%), perdedoras 242/297 (81%). Quantis do MAE (5/25/50/75): vencedoras −1,56/−0,90/−0,50/−0,24%; perdedoras −3,95/−2,79/−1,72/−1,13%.
- As 10 maiores vencedoras: só uma teve MAE pior que −2% (−2,15%); mediana ≈ −0,35%. Ou seja, ganho grande costuma vir sem grande MAE, mas com MFE alto (mediana MFE das vencedoras 4,3%; das perdedoras 0,8%).
- Perdedoras com MFE >= 0,3% (custo aproximado de ida e volta): 228/297. "Houve movimento favorável" é a regra, não o sinal; distingue pouco.

## Replay causal de proteção antecipada (3 regras fixas, hash `539f9aeeb5a6…6e89`)
Decisão só com fechamentos até a vela t; saída na **abertura de t+1**; custos oficiais aplicados na saída antecipada; nunca usa a última vela (sem abertura seguinte dentro da posição); a saída original continua valendo se a proteção não disparar. Regras declaradas antes de olhar resultado, sem varredura: R1 arma no 1º fechamento ≥ equilíbrio e sai se um fechamento posterior < equilíbrio; R2 arma em +1,0% e sai se fechar < equilíbrio; R3 sai ao primeiro fechamento que cobre custos. Base: 427 ops, líquido original −740,81.

| Regra | Acionada | Efeito total (IC95% bootstrap por operação, 10 000, seed 20261222) | Perdedoras melhoradas / pioradas | Vencedoras cortadas, ganho eliminado | 10 maiores ganhos: antes → depois (cortadas) |
|---|---|---|---|---|---|
| R1 | 231 | +11,4 (−324 a +334) | 141 / 20 (+814) | 70 de 130, US$ 802,6 | 346,4 → 234,0 (3) |
| R2 | 117 | +124,5 (−77 a +317); P(soma ≤ 0) = 0,11 | 70 / 16 (+394) | 31 de 130, US$ 269,5 | 346,4 → 311,0 (1) |
| R3 | 295 | +118,6 (−328 a +551) | 167 / 0 (+1427) | 112 de 130, US$ 1357,8 | 346,4 → 59,2 (10) |

Leitura: a proteção recupera perdas (R3 leva todas as 167 perdedoras com fechamento acima a ≈ zero), mas **elimina quase todo o ganho grande** (R3 corta todas as 10 maiores). O ganho líquido é pequeno e todos os ICs incluem zero: **não é conclusivo** (nem a favor nem contra); R2 é a menos ruim e ainda tem 11% de chance de efeito ≤ 0 sob o bootstrap, que por operação ignora a dependência serial entre trades. Nada disso autoriza adotar regra; é diagnóstico em 427 operações de um único histórico.

## O que NÃO foi verificado
Execução intrabarra e stops reais (só fechamentos/aberturas 1h); slippage da saída antecipada (usa 0,05% sobre a abertura); ordem high/low na hora; as ops 428 e 429; qualquer número do CSV do gestor; generalização fora deste histórico. Lookahead evitado: decisão em t só vê fechamentos ≤ t (teste altera o futuro e confirma a mesma saída).
