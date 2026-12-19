# 24-W — TREND V2 (experimental)

## Hipóteses e regra de escolha (escritas ANTES de rodar a avaliação de 01/03/2025 em diante)

Base comum: direção do V1 (SMA10 x SMA30); o V2 só acrescenta abstenção (WAIT). Nenhuma regra usa vela futura.

* **H1 — eficiência (lateralização e persistência):** só age se a razão de eficiência de Kaufman em `n` velas >= `minimo`.
  Grade: n em {30, 40, 60}, mínimo em {0,15; 0,25; 0,35}.
* **H2 — ADX (força da tendência):** só age se ADX(14) >= `minimo`. Grade: {20, 25, 30}.
* **H3 — separação confirmada (falsos rompimentos e reversões; volatilidade via ATR):** só age se |SMA10 − SMA30| >= `k` x ATR(14),
  no mesmo sentido, por `m` velas. Grade: k em {0,5; 1,0; 1,5}, m em {1, 3}.

Regra de escolha (só desenvolvimento): entre as configurações que cumprem direção >= 80% e abstenção >= 50% nos cenários de
desenvolvimento, a de maior pior-líquido (BTC, ETH) em 1 h antes de 01/03/2025; se nenhuma cumprir, maior média dos dois cenários.

Escolhidas no desenvolvimento: H1 n=60, mínimo 0,25 (**versão final**); H2 mínimo 25; H3 k=1,5, m=1 (não cumpre os cenários
no desenvolvimento; segue só para relato).

Ressalva registrada antes da avaliação: o rótulo dos cenários da 24-V é calculado com retorno e eficiência das **últimas 60
velas**. A H1 com n=60 mede quase a mesma coisa que o rótulo; o acerto dela nos cenários é em boa parte **circular** e não
vale como evidência independente. A H2 não usa essa fórmula. Antes de escrever as hipóteses, o autor tinha visto os totais
agregados de `OPERACOES_24K.json` (período de avaliação).

## Como reproduzir

    python research/fase24/excelencia_24w/avaliar_trend.py PASTA_DIARIOS PASTA_1H

Resultados em `RESULTADO_TREND.json`. Os CSVs de 1 h usados terminam em **11/12/2026 23:00 UTC** (o protocolo previa até 12/12).

## Conclusão

**Nenhuma vantagem demonstrada. Não recomendo levar o V2 à produção.** Nenhuma versão teve líquido positivo na avaliação.
O "melhorou contra o V1" vem de operar menos (menos custo), não de sinal melhor.

## Cenários diários (partição validação, desde 2024)

| Versão | Direção em tendência (n=68) | WAIT em lateral (n=60) | Critérios (>= 80% / >= 50%) |
|---|---|---|---|
| V1 | 92,6% [83,9; 96,8] | 0% [0; 6,0] | reprova abstenção |
| H1 eficiência n=60 (final) | 92,6% [83,9; 96,8] | 100% [94,0; 100] | passa, mas **circular** |
| H2 ADX >= 25 | 80,9% [70,0; 88,5] | 73,3% [61,0; 82,9] | passa (direção no limite; IC desce a 70%) |
| H3 separação 1,5 ATR | 47,1% [35,7; 58,8] | 90,0% [79,9; 95,3] | **reprova** direção |

## Financeiro 1 h, 01/03/2025 a 11/12/2026, 0,15% por lado

| Versão | BTC líquido / operações / queda máx. | ETH líquido / operações / queda máx. | Sem custo (BTC; ETH) |
|---|---|---|---|
| V1 | −64,3% / 303 / −70,5% | −63,6% / 312 / −75,5% | −11,4%; −7,2% |
| H1 (final) | −45,8% / 63 / −53,4% | −48,2% / 68 / −64,9% | **−34,6%; −36,5%** |
| H2 | −38,6% / 142 / −50,0% | −33,0% / 150 / −49,1% | −6,0%; +5,1% |
| H3 | −37,3% / 86 / −46,9% | −22,3% / 84 / −45,0% | −18,9%; −0,0% |
| Comprar e manter | −44,2% | −34,8% | |
| Caixa | 0% | 0% | |

* "Melhorou" (líquido maior que o V1 nos dois): H1, H2 e H3, sim.
* "Vantagem demonstrada" (líquido > 0 nos dois e IC95 da média por operação acima de zero): **nenhuma**. Todas as médias
  por operação são negativas.
* A H1, escolhida, perdeu **mais que comprar e manter** nos dois ativos e é a pior das três hipóteses na avaliação. Sem custo,
  é pior que o próprio V1 (hipótese não testada: o filtro atrasa entradas e saídas). H2 e H3 foram melhores, mas **não** foram promovidas depois de
  ver a avaliação.

### Sobreajuste

No desenvolvimento a H1 final rendeu +34,0% (BTC) e +51,0% (ETH); na avaliação, −45,8% e −48,2%. A escolha pelo melhor
pior-líquido entre 18 configurações não se sustentou fora da amostra.

### Mudanças de direção (avaliação)

| Versão | BUY <-> SELL, ignorando WAIT (BTC; ETH) | Mudanças de estado, incluindo WAIT (BTC; ETH) |
|---|---|---|
| V1 | 605; 623 | 605; 623 |
| H1 | 125; 135 | 664; 675 |
| H2 | 283; 299 | 746; 744 |
| H3 | 171; 166 | 679; 652 |

As reversões caem 50% a 79%, mas o sinal passa a oscilar de e para WAIT. No V1, o custo das reversões responde pela maior
parte da perda (de cerca de −10% sem custo para −64% com custo).

## Grade completa do desenvolvimento

As 18 configurações estão em `RESULTADO_TREND.json` (`desenvolvimento.grade`). V1 no desenvolvimento: −57,5% (BTC) e
−79,2% (ETH). Cumpriram os dois cenários: H1 (30; 0,15), (30; 0,25), (40; 0,15), (40; 0,25), (60; 0,15), (60; 0,25) e
H2 25. Nenhuma H3 cumpriu.

## As 349 saídas por TREND (24-K)

* Total dessas saídas: **−975,76 USDT**. Analisadas 347; 2 sem 24 h de dados posteriores no CSV.
* A lista usada é a gravada em `OPERACOES_24K.json`. A reexecução de `auditar_operacoes.py` foi tentada e **não terminou em
  cerca de 9 minutos** (em paralelo com outras cargas); portanto as operações **não foram reproduzidas** nesta fase.
* "Boa saída" = preço 24 h depois abaixo do preço de execução. É só rótulo de diagnóstico; as variáveis usam apenas velas
  fechadas na decisão. Resultado: 178 boas, 169 ruins; retorno médio 24 h depois de +0,08%.

| Variável no instante da saída | Mediana boas | Mediana ruins | AUC (0,5 = não distingue) |
|---|---|---|---|
| ADX(14) | 20,89 | 20,01 | 0,503 |
| Eficiência (40 h) | 0,077 | 0,074 | 0,509 |
| Separação SMA30−SMA10 em ATR | 0,083 | 0,080 | 0,489 |
| ATR % | 0,625 | 0,649 | 0,506 |
| Retorno nas 24 h anteriores | −0,27% | −0,29% | 0,516 |
| Distância da mínima de 20 h, em ATR | 0,84 | 0,92 | 0,489 |
| Volume relativo (20 h) | 0,80 | 0,93 | 0,469 |

**Nenhuma dessas variáveis separa saídas boas de ruins** (AUC entre 0,47 e 0,52; sem teste de significância). Essas saídas
acontecem logo após o cruzamento, com médias quase coladas e ADX baixo.

O que cada versão faria no mesmo instante:

| Versão | Confirmaria SELL (quantas boas) | Adiaria com WAIT (quantas boas) |
|---|---|---|
| H1 | 7 (3) | 340 (175) |
| H2 | 91 (46) | 256 (132) |
| H3 | 0 | 347 (178) |

A proporção de boas é praticamente a mesma nos dois grupos: os filtros não escolhem melhor quais saídas confirmar. Isto
**não** simula o resultado de adiar as saídas (stop, alvo e entradas seguintes mudariam).

## Limites

* Todo o histórico já foi examinado por fases anteriores; a "avaliação" não é inédita.
* 18 configurações e 3 hipóteses testadas, sem correção para múltiplos testes.
* A escolha de H1 n=60 é em parte circular com o rótulo dos cenários; o acerto dela ali não é evidência independente.
* O intervalo da média por operação usa aproximação normal e supõe operações independentes.
* Simulação só comprada, sem stop/alvo, sem motor de risco, execução na abertura seguinte e custo fixo. Não é comparável
  diretamente com os números em USDT da 24-J/24-K.
* Só BTC e ETH no financeiro.
