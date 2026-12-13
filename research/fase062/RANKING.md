# Ranking consolidado — Fases 06 e 06.2

Capital inicial de 10.000 em todas as linhas. Cada bloco tem um período e um benchmark próprios e só é comparável dentro do bloco.
Benchmark: comprar e manter 100% (blocos A e C) e comprar e manter 10% (bloco B, mesma escala de posição).

**Aprovadas: 0.**


## A. Fase 06 — 145 configurações, 2018-07 → 2021-12 (holdout de uso único), ordenadas por Sharpe

| # | Modelo | Estratégia | Ativo | Capital final | Bruto % | Líquido % | Custos % | DD % | Sharpe | Sortino | Calmar | Expect. %/op | Oper. | Exposição % | vs benchmark (pp) | p Holm | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | regra determinística | volume 20 1d | SOL | 87.989 | 805,6 | 779,9 | 2,9 | 45,4 | 2,94 | 5,34 | 26,78 | 52,55 | 10 | 54,5 | -369,4 | 1,000 | rejeitada |
| 2 | regra determinística | rompimento 100 1d | SOL | 123.016 | 1.132,0 | 1.130,2 | 0,2 | 58,0 | 2,76 | 4,66 | 32,00 | 1.131,89 | 1 | 93,2 | -19,1 | 0,559 | rejeitada |
| 3 | regra determinística | regime 200 1d | SOL | 124.931 | 1.151,3 | 1.149,3 | 0,2 | 58,0 | 2,76 | 4,63 | 32,62 | 1.149,31 | 1 | 100,0 | 0,0 | 0,477 | rejeitada |
| 4 | regra determinística | tendencia (10, 30) 1d | SOL | 84.722 | 759,0 | 747,2 | 1,4 | 64,8 | 2,66 | 4,53 | 17,87 | 83,85 | 5 | 64,6 | -402,1 | 1,000 | rejeitada |
| 5 | regra determinística | tendencia (50, 200) 1h | SOL | 73.954 | 687,7 | 639,5 | 6,3 | 43,0 | 2,65 | 4,61 | 22,60 | 14,94 | 21 | 57,1 | -475,6 | 1,000 | rejeitada |
| 6 | regra determinística | combinacao 3 1d | SOL | 78.718 | 690,8 | 687,2 | 0,5 | 57,0 | 2,58 | 4,44 | 18,47 | 208,79 | 2 | 64,9 | -462,1 | 1,000 | rejeitada |
| 7 | regra determinística | tendencia (50, 200) 4h | SOL | 62.582 | 532,6 | 525,8 | 1,1 | 74,2 | 2,33 | 3,81 | 10,50 | 92,55 | 4 | 65,9 | -566,6 | 1,000 | rejeitada |
| 8 | regra determinística | momentum 120 4h | SOL | 44.958 | 407,6 | 349,6 | 12,1 | 66,6 | 2,08 | 3,67 | 7,41 | 10,86 | 40 | 65,1 | -742,8 | 1,000 | rejeitada |
| 9 | regra determinística | regime 200 4h | SOL | 42.094 | 369,2 | 320,9 | 10,8 | 57,8 | 2,06 | 3,72 | 7,77 | 11,01 | 36 | 65,4 | -771,5 | 1,000 | rejeitada |
| 10 | regra determinística | momentum 20 1d | SOL | 39.874 | 319,1 | 298,7 | 4,9 | 70,7 | 1,96 | 3,25 | 5,87 | 24,70 | 17 | 65,6 | -850,6 | 1,000 | rejeitada |
| 11 | regra determinística | reversao 35 1d | SOL | 15.498 | 55,9 | 55,0 | 0,6 | 10,2 | 1,92 | 4,33 | 6,67 | 24,72 | 2 | 8,8 | -1.094,3 | 1,000 | rejeitada |
| 12 | regra determinística | volatilidade 0.7 1d | SOL | 35.446 | 256,0 | 254,5 | 0,5 | 62,2 | 1,91 | 2,98 | 5,60 | 159,65 | 2 | 69,2 | -894,9 | 1,000 | rejeitada |
| 13 | regra determinística | regime 200 4h | BNB | 922.231 | 11.849,7 | 9.122,3 | 25,9 | 39,1 | 1,91 | 3,69 | 6,73 | 11,99 | 82 | 58,2 | 5.756,4 | 0,308 | rejeitada |
| 14 | regra determinística | regime 300 1h | SOL | 34.046 | 370,6 | 240,5 | 32,3 | 64,7 | 1,85 | 3,25 | 5,05 | 2,43 | 106 | 61,3 | -874,7 | 1,000 | rejeitada |
| 15 | regra determinística | tendencia (10, 30) 1d | ADA | 552.486 | 5.787,5 | 5.424,9 | 6,3 | 54,6 | 1,85 | 3,24 | 4,68 | 63,11 | 20 | 53,9 | 3.738,8 | 0,256 | rejeitada |
| 16 | regra determinística | combinacao 2 4h | ADA | 436.490 | 5.747,3 | 4.264,9 | 29,2 | 54,3 | 1,84 | 3,33 | 4,23 | 6,73 | 91 | 49,2 | 2.563,3 | 0,315 | rejeitada |
| 17 | regra determinística | combinacao 2 1d | BNB | 730.737 | 7.642,7 | 7.207,4 | 5,8 | 61,4 | 1,78 | 3,25 | 3,91 | 81,53 | 19 | 55,9 | 3.841,5 | 0,436 | rejeitada |
| 18 | regra determinística | regime 100 1d | ADA | 473.066 | 4.785,4 | 4.630,7 | 3,2 | 43,2 | 1,78 | 3,14 | 5,52 | 137,94 | 10 | 53,2 | 2.944,6 | 0,202 | rejeitada |
| 19 | regra determinística | volume 100 1h | SOL | 31.247 | 368,6 | 212,5 | 40,5 | 62,8 | 1,77 | 3,14 | 4,55 | 1,50 | 132 | 53,7 | -902,7 | 1,000 | rejeitada |
| 20 | regra determinística | tendencia (20, 50) 1d | BNB | 730.744 | 7.454,0 | 7.207,4 | 3,3 | 61,4 | 1,77 | 3,19 | 3,91 | 136,96 | 11 | 59,4 | 3.841,6 | 0,391 | rejeitada |
| 21 | regra determinística | volume 20 4h | SOL | 29.277 | 270,7 | 192,8 | 23,6 | 44,8 | 1,76 | 3,12 | 5,73 | 2,14 | 77 | 47,7 | -899,6 | 1,000 | rejeitada |
| 22 | regra determinística | combinacao 2 1h | SOL | 28.732 | 294,0 | 187,3 | 31,6 | 45,0 | 1,74 | 3,10 | 5,55 | 1,56 | 103 | 48,5 | -927,8 | 1,000 | rejeitada |
| 23 | regra determinística | combinacao 2 1d | ADA | 365.403 | 3.750,0 | 3.554,0 | 5,2 | 49,0 | 1,72 | 3,07 | 4,32 | 73,65 | 16 | 48,9 | 1.868,0 | 0,308 | rejeitada |
| 24 | regra determinística | rompimento 55 1d | ADA | 306.841 | 3.017,3 | 2.968,4 | 1,6 | 49,0 | 1,69 | 3,06 | 3,98 | 207,61 | 5 | 41,0 | 1.282,4 | 0,391 | rejeitada |
| 25 | regra determinística | forca_relativa 3 1d | carteira | 352.417 | 3.661,3 | 3.424,2 | 6,5 | 67,3 | 1,69 | 2,46 | 2,62 | 159,35 | 12 | 65,3 | 2.802,1 | 0,159 | rejeitada |
| 26 | regra determinística | volume 50 1d | BTC | 125.850 | 1.254,1 | 1.158,5 | 7,3 | 45,9 | 1,66 | 2,71 | 2,30 | 23,55 | 24 | 53,0 | 536,5 | 0,256 | rejeitada |
| 27 | regra determinística | reversao 25 4h | SOL | 17.825 | 79,9 | 78,2 | 0,9 | 25,1 | 1,65 | 4,60 | 3,92 | 23,51 | 3 | 4,3 | -1.014,1 | 1,000 | rejeitada |
| 28 | regra determinística | rompimento 55 1d | BNB | 405.624 | 4.032,1 | 3.956,2 | 1,9 | 53,5 | 1,64 | 2,98 | 3,50 | 196,83 | 7 | 48,4 | 590,4 | 0,838 | rejeitada |
| 29 | regra determinística | rompimento 100 4h | ETH | 197.902 | 2.004,6 | 1.879,0 | 6,2 | 35,8 | 1,64 | 2,64 | 3,75 | 20,62 | 20 | 44,2 | 1.170,9 | 0,243 | rejeitada |
| 30 | regra determinística | volume 50 1d | ADA | 285.848 | 2.982,7 | 2.758,5 | 7,5 | 48,5 | 1,64 | 2,89 | 3,89 | 40,94 | 23 | 51,3 | 1.072,5 | 0,455 | rejeitada |
| 31 | regra determinística | volume 100 1d | BNB | 423.351 | 4.387,5 | 4.133,5 | 5,8 | 59,9 | 1,62 | 2,90 | 3,19 | 68,52 | 19 | 55,9 | 767,7 | 0,847 | rejeitada |
| 32 | regra determinística | momentum 120 4h | ADA | 278.476 | 4.272,3 | 2.684,8 | 45,0 | 51,9 | 1,62 | 2,84 | 3,58 | 4,36 | 141 | 53,5 | 983,2 | 0,486 | rejeitada |
| 33 | regra determinística | reversao 35 1h | SOL | 21.391 | 168,1 | 113,9 | 22,5 | 44,5 | 1,60 | 2,23 | 3,29 | 1,20 | 74 | 28,3 | -1.001,2 | 1,000 | rejeitada |
| 34 | regra determinística | momentum 60 4h | BNB | 358.989 | 6.910,5 | 3.489,9 | 66,8 | 46,4 | 1,59 | 2,98 | 3,82 | 3,44 | 213 | 57,5 | 124,0 | 0,833 | rejeitada |
| 35 | regra determinística | momentum 120 1d | ADA | 282.532 | 2.825,4 | 2.725,3 | 3,5 | 53,6 | 1,57 | 2,67 | 3,50 | 85,96 | 11 | 63,9 | 1.039,3 | 0,445 | rejeitada |
| 36 | regra determinística | volume 100 4h | ETH | 185.558 | 2.447,6 | 1.755,6 | 31,7 | 47,5 | 1,56 | 2,55 | 2,73 | 4,09 | 103 | 53,7 | 1.047,5 | 0,340 | rejeitada |
| 37 | regra determinística | regime 100 4h | ADA | 215.969 | 3.419,6 | 2.059,7 | 48,8 | 56,7 | 1,55 | 2,77 | 2,89 | 3,64 | 153 | 53,8 | 358,1 | 0,885 | rejeitada |
| 38 | regra determinística | rompimento 55 4h | ADA | 186.724 | 2.009,9 | 1.767,2 | 12,2 | 54,7 | 1,55 | 2,77 | 2,78 | 12,09 | 38 | 45,1 | 65,6 | 0,838 | rejeitada |
| 39 | regra determinística | momentum 60 1d | BNB | 381.395 | 4.124,1 | 3.713,9 | 10,2 | 72,3 | 1,55 | 2,61 | 2,52 | 36,51 | 33 | 59,8 | 348,1 | 0,786 | rejeitada |
| 40 | regra determinística | regime 100 1d | BNB | 336.730 | 3.537,1 | 3.267,3 | 7,7 | 66,0 | 1,55 | 2,74 | 2,62 | 52,66 | 25 | 57,2 | -98,6 | 1,000 | rejeitada |
| 41 | regra determinística | combinacao 2 1d | BTC | 107.693 | 1.034,2 | 976,9 | 5,2 | 30,5 | 1,54 | 2,44 | 3,18 | 29,62 | 17 | 57,5 | 354,9 | 0,308 | rejeitada |
| 42 | regra determinística | volume 100 4h | ADA | 202.240 | 2.857,6 | 1.922,4 | 37,9 | 51,3 | 1,54 | 2,75 | 3,09 | 4,50 | 119 | 51,3 | 220,8 | 0,915 | rejeitada |
| 43 | regra determinística | momentum 120 4h | BTC | 103.924 | 1.535,6 | 939,2 | 45,3 | 44,5 | 1,52 | 2,47 | 2,13 | 2,07 | 149 | 58,5 | 317,2 | 0,580 | rejeitada |
| 44 | regra determinística | volatilidade 0.7 4h | SOL | 24.250 | 160,7 | 142,5 | 7,2 | 51,6 | 1,50 | 2,41 | 3,60 | 6,20 | 24 | 74,8 | -949,9 | 1,000 | rejeitada |
| 45 | regra determinística | momentum 60 4h | ETH | 169.508 | 2.988,4 | 1.595,1 | 60,0 | 48,6 | 1,49 | 2,43 | 2,55 | 2,01 | 195 | 57,1 | 887,0 | 0,426 | rejeitada |
| 46 | regra determinística | rompimento 100 1h | BNB | 214.599 | 2.840,0 | 2.046,0 | 31,4 | 43,6 | 1,46 | 2,87 | 3,20 | 5,76 | 100 | 43,4 | -1.319,9 | 1,000 | rejeitada |
| 47 | regra determinística | tendencia (50, 200) 4h | ETH | 154.211 | 1.540,4 | 1.442,1 | 6,2 | 50,5 | 1,45 | 2,20 | 2,34 | 23,55 | 20 | 56,0 | 734,0 | 0,694 | rejeitada |
| 48 | regra determinística | tendencia (50, 200) 1h | BNB | 211.994 | 2.765,8 | 2.019,9 | 30,1 | 50,0 | 1,42 | 2,59 | 2,78 | 7,19 | 96 | 56,3 | -1.346,0 | 1,000 | rejeitada |
| 49 | regra determinística | tendencia (50, 200) 1h | ADA | 144.716 | 1.836,1 | 1.347,2 | 29,1 | 70,2 | 1,40 | 2,42 | 1,89 | 5,40 | 90 | 53,9 | -354,4 | 1,000 | rejeitada |
| 50 | regra determinística | volume 100 1h | ETH | 116.058 | 5.181,5 | 1.060,6 | 151,4 | 45,2 | 1,40 | 2,52 | 2,24 | 0,69 | 492 | 50,6 | 352,5 | 0,732 | rejeitada |
| 51 | regra determinística | volume 50 4h | BNB | 193.905 | 3.544,0 | 1.839,1 | 63,0 | 61,9 | 1,40 | 2,62 | 2,15 | 3,03 | 201 | 52,5 | -1.526,8 | 1,000 | rejeitada |
| 52 | regra determinística | combinacao 3 1d | ETH | 116.373 | 1.089,2 | 1.063,7 | 2,1 | 49,8 | 1,39 | 2,14 | 2,04 | 79,65 | 7 | 41,0 | 355,6 | 0,901 | rejeitada |
| 53 | regra determinística | volume 50 1d | ETH | 120.877 | 1.209,7 | 1.108,8 | 8,0 | 45,6 | 1,38 | 2,09 | 2,27 | 17,81 | 26 | 53,5 | 400,7 | 0,941 | rejeitada |
| 54 | regra determinística | combinacao 3 4h | XRP | 112.258 | 1.231,9 | 1.022,6 | 17,1 | 52,0 | 1,36 | 2,70 | 2,25 | 6,79 | 55 | 29,5 | 940,4 | 1,000 | rejeitada |
| 55 | regra determinística | tendencia (10, 30) 1d | BTC | 77.112 | 727,2 | 671,1 | 7,0 | 45,3 | 1,36 | 2,14 | 1,75 | 15,50 | 23 | 58,0 | 49,1 | 0,687 | rejeitada |
| 56 | regra determinística | tendencia (20, 50) 1d | ETH | 130.407 | 1.244,5 | 1.204,1 | 3,1 | 63,7 | 1,34 | 1,96 | 1,69 | 67,90 | 10 | 56,5 | 496,0 | 0,694 | rejeitada |
| 57 | regra determinística | momentum 60 1d | ETH | 125.871 | 1.234,6 | 1.158,7 | 5,8 | 66,7 | 1,34 | 1,94 | 1,59 | 32,00 | 19 | 58,8 | 450,6 | 0,828 | rejeitada |
| 58 | regra determinística | combinacao 3 4h | SOL | 20.023 | 114,6 | 100,2 | 6,9 | 66,1 | 1,34 | 2,11 | 1,93 | 6,73 | 23 | 42,3 | -992,2 | 1,000 | rejeitada |
| 59 | regra determinística | rompimento 100 4h | BTC | 59.523 | 536,4 | 495,2 | 6,7 | 48,7 | 1,32 | 2,17 | 1,36 | 12,05 | 22 | 42,5 | -126,8 | 1,000 | rejeitada |
| 60 | regra determinística | regime 300 4h | ETH | 102.673 | 1.210,1 | 926,7 | 24,3 | 50,3 | 1,30 | 1,98 | 1,87 | 6,05 | 79 | 56,7 | 218,6 | 1,000 | rejeitada |
| 61 | regra determinística | momentum 120 1h | SOL | 19.637 | 221,3 | 96,4 | 49,2 | 69,6 | 1,30 | 2,00 | 1,76 | 1,21 | 161 | 57,2 | -1.018,8 | 1,000 | rejeitada |
| 62 | regra determinística | rompimento 55 1h | SOL | 19.608 | 125,8 | 96,1 | 14,1 | 55,3 | 1,29 | 2,29 | 2,21 | 3,11 | 46 | 43,6 | -1.019,1 | 1,000 | rejeitada |
| 63 | regra determinística | volume 100 4h | BTC | 65.686 | 855,1 | 556,9 | 37,4 | 51,9 | 1,28 | 2,05 | 1,37 | 2,13 | 123 | 54,5 | -65,2 | 1,000 | rejeitada |
| 64 | regra determinística | rompimento 20 4h | BNB | 125.991 | 1.668,6 | 1.159,9 | 33,9 | 49,8 | 1,27 | 2,42 | 2,13 | 4,97 | 108 | 43,7 | -2.206,0 | 1,000 | rejeitada |
| 65 | regra determinística | tendencia (10, 30) 4h | ADA | 95.104 | 1.391,2 | 851,0 | 44,9 | 72,4 | 1,26 | 2,24 | 1,43 | 2,58 | 140 | 51,4 | -850,6 | 1,000 | rejeitada |
| 66 | regra determinística | regime 300 1h | ETH | 92.576 | 2.593,4 | 825,8 | 106,7 | 42,4 | 1,26 | 2,04 | 2,09 | 0,93 | 347 | 55,4 | 117,6 | 1,000 | rejeitada |
| 67 | regra determinística | rompimento 100 1d | BTC | 57.586 | 482,9 | 475,9 | 1,2 | 53,2 | 1,23 | 1,88 | 1,22 | 94,26 | 4 | 50,5 | -146,2 | 1,000 | rejeitada |
| 68 | regra determinística | regime 200 4h | BTC | 60.357 | 748,9 | 503,6 | 34,1 | 52,2 | 1,23 | 1,96 | 1,28 | 2,49 | 112 | 56,4 | -118,5 | 1,000 | rejeitada |
| 69 | regra determinística | volatilidade 0.5 1d | ETH | 71.410 | 696,7 | 614,1 | 10,9 | 71,3 | 1,23 | 1,89 | 1,05 | 8,53 | 36 | 53,0 | -94,0 | 1,000 | rejeitada |
| 70 | regra determinística | regime 200 1d | ETH | 90.158 | 828,5 | 801,6 | 2,9 | 73,9 | 1,21 | 1,73 | 1,18 | 91,14 | 10 | 62,0 | 93,5 | 1,000 | rejeitada |
| 71 | regra determinística | rompimento 100 1h | ETH | 67.615 | 805,1 | 576,1 | 29,2 | 48,5 | 1,20 | 2,03 | 1,50 | 2,84 | 95 | 41,7 | -132,0 | 1,000 | rejeitada |
| 72 | regra determinística | volume 100 1h | BNB | 108.546 | 5.586,9 | 985,5 | 165,5 | 60,4 | 1,19 | 2,32 | 1,61 | 0,82 | 528 | 52,0 | -2.380,4 | 1,000 | rejeitada |
| 73 | regra determinística | tendencia (50, 200) 1h | ETH | 76.910 | 946,1 | 669,1 | 30,8 | 46,2 | 1,19 | 1,87 | 1,71 | 3,11 | 100 | 55,3 | -39,0 | 1,000 | rejeitada |
| 74 | regra determinística | regime 300 1h | ADA | 79.873 | 2.488,6 | 698,7 | 117,5 | 66,3 | 1,18 | 2,05 | 1,40 | 1,13 | 367 | 52,7 | -1.002,9 | 1,000 | rejeitada |
| 75 | regra determinística | rompimento 55 1d | ETH | 73.609 | 648,8 | 636,1 | 1,7 | 57,2 | 1,18 | 1,78 | 1,34 | 63,44 | 6 | 45,2 | -72,0 | 1,000 | rejeitada |
| 76 | regra determinística | tendencia (20, 50) 4h | BNB | 101.129 | 1.233,5 | 911,3 | 27,6 | 56,4 | 1,17 | 2,12 | 1,66 | 7,19 | 88 | 56,5 | -2.454,6 | 1,000 | rejeitada |
| 77 | regra determinística | rompimento 55 4h | SOL | 17.317 | 80,5 | 73,2 | 4,1 | 71,1 | 1,15 | 1,75 | 1,29 | 11,65 | 14 | 49,2 | -1.019,2 | 1,000 | rejeitada |
| 78 | regra determinística | volume 100 4h | XRP | 74.451 | 927,9 | 644,5 | 32,2 | 69,5 | 1,13 | 2,28 | 1,30 | 3,62 | 103 | 43,7 | 562,4 | 1,000 | rejeitada |
| 79 | regra determinística | tendencia (50, 200) 1h | BTC | 47.764 | 537,9 | 377,6 | 28,9 | 42,8 | 1,12 | 1,78 | 1,31 | 2,43 | 95 | 54,8 | -244,4 | 1,000 | rejeitada |
| 80 | regra determinística | volume 20 1d | XRP | 70.417 | 696,3 | 604,2 | 12,3 | 63,1 | 1,12 | 2,09 | 1,38 | 9,20 | 39 | 40,0 | 532,4 | 1,000 | rejeitada |
| 81 | regra determinística | volatilidade 0.7 4h | BTC | 50.640 | 669,3 | 406,4 | 41,8 | 58,3 | 1,10 | 1,68 | 1,01 | 1,64 | 138 | 71,4 | -215,6 | 1,000 | rejeitada |
| 82 | regra determinística | combinacao 2 4h | BTC | 45.200 | 543,4 | 352,0 | 35,3 | 54,5 | 1,10 | 1,76 | 0,99 | 1,87 | 116 | 50,7 | -270,0 | 1,000 | rejeitada |
| 83 | regra determinística | combinacao 3 4h | ETH | 52.963 | 581,3 | 429,6 | 25,2 | 42,1 | 1,10 | 1,77 | 1,45 | 2,79 | 82 | 37,1 | -278,5 | 1,000 | rejeitada |
| 84 | regra determinística | combinacao 2 1h | ETH | 57.846 | 2.315,1 | 478,5 | 142,8 | 54,7 | 1,10 | 1,96 | 1,19 | 0,56 | 464 | 48,0 | -229,7 | 1,000 | rejeitada |
| 85 | regra determinística | tendencia (20, 50) 4h | XRP | 64.790 | 706,7 | 547,9 | 21,9 | 55,7 | 1,10 | 1,90 | 1,47 | 5,45 | 70 | 47,3 | 465,8 | 1,000 | rejeitada |
| 86 | regra determinística | regime 200 4h | XRP | 64.833 | 751,2 | 548,3 | 27,2 | 44,8 | 1,07 | 2,06 | 1,83 | 3,97 | 86 | 46,2 | 466,2 | 1,000 | rejeitada |
| 87 | regra determinística | regime 200 1h | BNB | 71.732 | 3.655,0 | 617,3 | 165,4 | 56,7 | 1,05 | 1,94 | 1,33 | 0,95 | 527 | 55,8 | -2.748,6 | 1,000 | rejeitada |
| 88 | regra determinística | volatilidade 0.7 1d | ADA | 51.813 | 455,0 | 418,1 | 6,9 | 72,0 | 1,05 | 1,69 | 0,95 | 11,84 | 22 | 64,6 | -1.267,9 | 1,000 | rejeitada |
| 89 | regra determinística | combinacao 2 4h | BNB | 65.458 | 886,1 | 554,6 | 40,9 | 50,6 | 1,03 | 1,88 | 1,40 | 3,43 | 130 | 48,8 | -2.811,3 | 1,000 | rejeitada |
| 90 | regra determinística | volume 100 1h | ADA | 50.866 | 2.285,6 | 408,7 | 154,4 | 62,2 | 1,02 | 1,87 | 1,08 | 0,65 | 481 | 48,3 | -1.292,9 | 1,000 | rejeitada |
| 91 | regra determinística | volatilidade 0.7 4h | ETH | 45.952 | 579,1 | 359,5 | 39,1 | 64,2 | 0,97 | 1,46 | 0,85 | 1,78 | 128 | 70,8 | -348,6 | 1,000 | rejeitada |
| 92 | regra determinística | tendencia (50, 200) 1h | XRP | 45.597 | 488,7 | 356,0 | 25,5 | 72,4 | 0,95 | 1,75 | 0,87 | 3,82 | 82 | 47,7 | 273,8 | 1,000 | rejeitada |
| 93 | regra determinística | momentum 120 1d | BTC | 37.134 | 301,0 | 271,3 | 7,6 | 52,0 | 0,95 | 1,44 | 0,87 | 12,57 | 25 | 58,0 | -350,7 | 1,000 | rejeitada |
| 94 | regra determinística | tendencia (10, 30) 4h | BTC | 34.752 | 438,0 | 247,5 | 43,7 | 44,8 | 0,94 | 1,50 | 0,95 | 1,34 | 144 | 55,2 | -374,5 | 1,000 | rejeitada |
| 95 | regra determinística | momentum 120 4h | XRP | 40.403 | 505,9 | 304,0 | 40,5 | 51,5 | 0,92 | 1,67 | 1,10 | 2,68 | 130 | 47,6 | 221,9 | 1,000 | rejeitada |
| 96 | regra determinística | volatilidade 0.7 4h | BNB | 40.836 | 507,5 | 308,4 | 39,7 | 69,7 | 0,92 | 1,37 | 0,71 | 1,69 | 128 | 70,0 | -3.057,5 | 1,000 | rejeitada |
| 97 | regra determinística | regime 200 1d | BTC | 33.560 | 250,2 | 235,6 | 4,2 | 64,4 | 0,91 | 1,35 | 0,64 | 22,35 | 14 | 57,2 | -386,4 | 1,000 | rejeitada |
| 98 | regra determinística | momentum 120 1h | BNB | 46.458 | 3.119,3 | 364,6 | 193,5 | 61,8 | 0,91 | 1,67 | 0,89 | 0,58 | 616 | 55,3 | -3.001,3 | 1,000 | rejeitada |
| 99 | regra determinística | rompimento 100 1h | BTC | 28.940 | 290,6 | 189,4 | 30,0 | 50,8 | 0,88 | 1,44 | 0,70 | 1,59 | 99 | 41,7 | -432,6 | 1,000 | rejeitada |
| 100 | regra determinística | volume 100 1h | BTC | 29.948 | 1.137,0 | 199,5 | 141,8 | 47,9 | 0,86 | 1,44 | 0,77 | 0,34 | 466 | 52,0 | -422,6 | 1,000 | rejeitada |
| 101 | regra determinística | volatilidade 0.7 1d | BTC | 30.142 | 222,3 | 201,4 | 6,7 | 64,0 | 0,86 | 1,20 | 0,58 | 7,81 | 23 | 69,2 | -420,6 | 1,000 | rejeitada |
| 102 | regra determinística | momentum 120 1h | ETH | 33.765 | 2.079,2 | 237,6 | 186,3 | 53,5 | 0,85 | 1,37 | 0,78 | 0,38 | 606 | 55,0 | -470,5 | 1,000 | rejeitada |
| 103 | regra determinística | tendencia (10, 30) 1d | XRP | 31.818 | 239,7 | 218,2 | 6,6 | 58,3 | 0,84 | 1,43 | 0,77 | 9,81 | 22 | 47,5 | 146,4 | 1,000 | rejeitada |
| 104 | regra determinística | rompimento 55 1h | ADA | 29.292 | 392,5 | 192,9 | 51,9 | 68,9 | 0,81 | 1,46 | 0,59 | 1,31 | 162 | 39,2 | -1.508,7 | 1,000 | rejeitada |
| 105 | regra determinística | reversao 35 1d | XRP | 23.403 | 143,5 | 134,0 | 4,1 | 49,4 | 0,72 | 1,27 | 0,63 | 8,45 | 13 | 34,4 | 62,3 | 1,000 | rejeitada |
| 106 | regra determinística | volatilidade 0.5 1d | XRP | 21.740 | 127,5 | 117,4 | 4,5 | 56,0 | 0,71 | 1,11 | 0,51 | 7,90 | 15 | 55,9 | 45,7 | 1,000 | rejeitada |
| 107 | regra determinística | combinacao 3 1h | BNB | 22.373 | 595,4 | 123,7 | 113,3 | 64,8 | 0,64 | 1,24 | 0,40 | 0,44 | 362 | 34,8 | -3.242,2 | 1,000 | rejeitada |
| 108 | regra determinística | regime 300 1d | XRP | 16.177 | 66,7 | 61,8 | 3,1 | 72,2 | 0,64 | 1,07 | 0,23 | 8,65 | 10 | 46,5 | -10,0 | 1,000 | rejeitada |
| 109 | regra determinística | momentum 120 1h | BTC | 20.057 | 1.107,8 | 100,6 | 179,5 | 49,1 | 0,64 | 1,04 | 0,45 | 0,22 | 590 | 55,0 | -521,5 | 1,000 | rejeitada |
| 110 | regra determinística | reversao 30 1d | ADA | 17.287 | 77,6 | 72,9 | 2,8 | 56,2 | 0,60 | 0,93 | 0,34 | 9,52 | 9 | 21,2 | -1.613,2 | 1,000 | rejeitada |
| 111 | regra determinística | regime 200 1h | XRP | 15.008 | 541,7 | 50,1 | 145,1 | 74,7 | 0,56 | 1,09 | 0,19 | 0,48 | 463 | 47,7 | -32,1 | 1,000 | rejeitada |
| 112 | regra determinística | rompimento 100 4h | XRP | 14.407 | 53,8 | 44,1 | 6,6 | 71,6 | 0,54 | 0,90 | 0,17 | 7,35 | 21 | 40,9 | -38,1 | 1,000 | rejeitada |
| 113 | regra determinística | volatilidade 0.7 1h | BNB | 13.927 | 649,1 | 39,3 | 168,1 | 72,1 | 0,49 | 0,74 | 0,14 | 0,24 | 537 | 69,4 | -3.326,6 | 1,000 | rejeitada |
| 114 | regra determinística | regime 300 1h | BTC | 15.308 | 427,8 | 53,1 | 123,7 | 60,4 | 0,49 | 0,76 | 0,21 | 0,31 | 407 | 56,1 | -569,0 | 1,000 | rejeitada |
| 115 | regra determinística | momentum 120 1h | ADA | 11.360 | 842,1 | 13,6 | 211,4 | 78,3 | 0,46 | 0,76 | 0,05 | 0,26 | 656 | 52,6 | -1.688,0 | 1,000 | rejeitada |
| 116 | regra determinística | rompimento 55 1h | XRP | 10.824 | 71,0 | 8,2 | 45,6 | 67,5 | 0,43 | 0,84 | 0,04 | 0,99 | 146 | 38,3 | -73,9 | 1,000 | rejeitada |
| 117 | regra determinística | volume 100 1h | XRP | 10.870 | 365,3 | 8,7 | 145,2 | 77,9 | 0,43 | 0,90 | 0,03 | 0,38 | 464 | 44,7 | -73,5 | 1,000 | rejeitada |
| 118 | regra determinística | momentum 120 1h | XRP | 9.128 | 524,9 | -8,7 | 192,2 | 71,8 | 0,38 | 0,75 | -0,04 | 0,25 | 614 | 48,5 | -90,9 | 1,000 | rejeitada |
| 119 | regra determinística | momentum 60 1d | XRP | 7.523 | -17,0 | -24,8 | 9,9 | 80,6 | 0,37 | 0,60 | -0,11 | -0,09 | 32 | 48,7 | -96,5 | 1,000 | rejeitada |
| 120 | regra determinística | reversao 30 1h | XRP | 10.380 | 70,8 | 3,8 | 49,8 | 64,1 | 0,34 | 0,43 | 0,02 | 0,26 | 160 | 20,6 | -78,4 | 1,000 | rejeitada |
| 121 | regra determinística | volatilidade 0.7 1h | SOL | 7.966 | 20,3 | -20,3 | 41,1 | 67,5 | 0,33 | 0,49 | -0,35 | 0,28 | 134 | 72,4 | -1.135,5 | 1,000 | rejeitada |
| 122 | regra determinística | reversao 30 4h | BNB | 10.023 | 16,2 | 0,2 | 14,8 | 68,1 | 0,31 | 0,42 | 0,00 | 0,99 | 47 | 18,4 | -3.365,7 | 1,000 | rejeitada |
| 123 | regra determinística | rompimento 100 1d | XRP | 5.590 | -43,2 | -44,1 | 1,6 | 79,3 | 0,29 | 0,49 | -0,21 | -3,22 | 5 | 38,0 | -115,8 | 1,000 | rejeitada |
| 124 | regra determinística | combinacao 3 1h | ADA | 8.338 | 144,9 | -16,6 | 107,6 | 69,4 | 0,26 | 0,45 | -0,08 | 0,16 | 336 | 32,4 | -1.718,2 | 1,000 | rejeitada |
| 125 | regra determinística | volatilidade 0.5 4h | ADA | 8.863 | 45,4 | -11,4 | 49,5 | 63,5 | 0,25 | 0,39 | -0,06 | 0,30 | 154 | 48,7 | -1.713,0 | 1,000 | rejeitada |
| 126 | regra determinística | combinacao 3 1h | XRP | 7.112 | 113,0 | -28,9 | 109,6 | 77,0 | 0,23 | 0,48 | -0,13 | 0,17 | 351 | 30,1 | -111,0 | 1,000 | rejeitada |
| 127 | regra determinística | reversao 35 1d | BNB | 8.216 | -15,2 | -17,8 | 3,2 | 69,9 | 0,22 | 0,31 | -0,08 | -0,32 | 10 | 27,0 | -3.383,7 | 1,000 | rejeitada |
| 128 | regra determinística | reversao 25 1h | BNB | 8.942 | 23,2 | -10,6 | 32,0 | 67,0 | 0,19 | 0,23 | -0,05 | 0,09 | 102 | 10,9 | -3.376,5 | 1,000 | rejeitada |
| 129 | regra determinística | combinacao 3 1h | BTC | 9.510 | 192,2 | -4,9 | 112,1 | 45,3 | 0,18 | 0,29 | -0,03 | 0,07 | 369 | 35,4 | -626,9 | 1,000 | rejeitada |
| 130 | regra determinística | reversao 35 1h | ADA | 7.167 | 59,8 | -28,3 | 80,1 | 83,2 | 0,17 | 0,22 | -0,12 | 0,03 | 250 | 28,9 | -1.729,9 | 1,000 | rejeitada |
| 131 | regra determinística | reversao 25 1d | ETH | 9.212 | -6,7 | -7,9 | 1,3 | 63,2 | 0,14 | 0,22 | -0,04 | 3,24 | 4 | 14,8 | -716,0 | 1,000 | rejeitada |
| 132 | regra determinística | volatilidade 0.7 4h | XRP | 4.254 | -39,8 | -57,5 | 34,7 | 75,2 | 0,07 | 0,11 | -0,32 | 0,17 | 111 | 69,2 | -139,6 | 1,000 | rejeitada |
| 133 | regra determinística | volatilidade 0.7 1h | BTC | 6.780 | 287,5 | -32,2 | 174,2 | 66,2 | 0,06 | 0,09 | -0,16 | 0,02 | 573 | 70,3 | -654,2 | 1,000 | rejeitada |
| 134 | regra determinística | reversao 30 1d | BTC | 8.228 | -16,3 | -17,7 | 1,7 | 46,6 | 0,04 | 0,07 | -0,12 | 0,49 | 6 | 21,3 | -639,8 | 1,000 | rejeitada |
| 135 | regra determinística | reversao 25 4h | ADA | 7.349 | -20,8 | -26,5 | 7,5 | 64,3 | 0,02 | 0,03 | -0,14 | -0,26 | 23 | 11,7 | -1.728,1 | 1,000 | rejeitada |
| 136 | regra determinística | combinacao 3 1d | XRP | 3.777 | -61,0 | -62,2 | 3,3 | 79,6 | -0,02 | -0,03 | -0,34 | -8,23 | 11 | 24,3 | -134,0 | 1,000 | rejeitada |
| 137 | regra determinística | reversao 25 4h | ETH | 6.599 | -27,5 | -34,0 | 9,4 | 71,5 | -0,05 | -0,07 | -0,16 | -0,61 | 31 | 14,6 | -742,1 | 1,000 | rejeitada |
| 138 | regra determinística | volatilidade 0.7 1h | XRP | 2.938 | 8,7 | -70,6 | 130,7 | 84,7 | -0,09 | -0,13 | -0,38 | -0,06 | 418 | 71,2 | -152,8 | 1,000 | rejeitada |
| 139 | regra determinística | reversao 30 4h | XRP | 4.346 | -50,7 | -56,5 | 12,7 | 73,0 | -0,12 | -0,16 | -0,32 | -1,18 | 41 | 23,2 | -138,7 | 1,000 | rejeitada |
| 140 | regra determinística | volatilidade 0.7 1h | ETH | 2.890 | 67,1 | -71,1 | 175,4 | 75,3 | -0,15 | -0,21 | -0,40 | -0,07 | 570 | 70,6 | -779,2 | 1,000 | rejeitada |
| 141 | regra determinística | volatilidade 0.3 1d | BNB | 4.334 | -52,0 | -56,7 | 10,2 | 85,8 | -0,26 | -0,35 | -0,25 | -0,41 | 33 | 38,3 | -3.422,5 | 1,000 | rejeitada |
| 142 | regra determinística | reversao 35 1h | ETH | 2.354 | -44,5 | -76,5 | 85,7 | 89,5 | -0,35 | -0,43 | -0,38 | -0,35 | 279 | 29,6 | -784,6 | 1,000 | rejeitada |
| 143 | regra determinística | reversao 25 4h | BTC | 4.292 | -53,5 | -57,1 | 7,9 | 70,2 | -0,42 | -0,52 | -0,31 | -2,40 | 26 | 14,3 | -679,1 | 1,000 | rejeitada |
| 144 | regra determinística | reversao 25 1h | BTC | 4.700 | -35,3 | -53,0 | 32,0 | 61,0 | -0,54 | -0,67 | -0,32 | -0,63 | 105 | 13,6 | -675,0 | 1,000 | rejeitada |
| 145 | regra determinística | volatilidade 0.7 1h | ADA | 801 | -61,8 | -92,0 | 156,1 | 93,2 | -0,57 | -0,80 | -0,59 | -0,32 | 484 | 69,4 | -1.793,6 | 1,000 | rejeitada |

## B. Sistema de agentes do site, 2018-07 → 2021-12

| # | Modelo | Estratégia | Ativo | Capital final | Bruto % | Líquido % | Custos % | DD % | Sharpe | Sortino | Calmar | Expect. %/op | Oper. | Exposição % | vs benchmark (pp) | p Holm | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 24 agentes (site) | sistema completo, posição ≤ 10% | ETH | 9.800 | 14,2 | -2,0 | 16,2 | 8,2 | -0,15 | -0,24 | -0,07 | -0,03 | 532 | 18,0 | -72,7 | — | rejeitado (prejuízo; IC95 do retorno inclui zero) |
| 2 | 24 agentes (site) | sistema completo, posição ≤ 10% | BTC | 9.525 | 5,2 | -4,7 | 10,0 | 6,0 | -0,50 | -0,77 | -0,23 | -0,14 | 338 | 18,0 | -66,8 | — | rejeitado (prejuízo; IC95 do retorno inclui zero) |

## C. Fase 06.2 — ML e controles, walk-forward 2024-01 → 2026-12 (exploratório), ordenados por retorno líquido

| # | Modelo | Estratégia | Ativo | Capital final | Bruto % | Líquido % | Custos % | DD % | Sharpe | Sortino | Calmar | Expect. %/op | Oper. | Exposição % | vs benchmark (pp) | p Holm | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | controle | regra_simples_20_50 | ETH | 17.568 | 80,8 | 75,7 | 2,9 | 47,2 | 0,66 | 1,05 | 0,45 | 8,18 | 10 | 48,5 | 112,3 | — | controle |
| 2 | controle | regra_simples_20_50 | BTC | 16.249 | 68,7 | 62,5 | 3,8 | 38,7 | 0,66 | 1,02 | 0,46 | 5,48 | 13 | 55,7 | 51,7 | — | controle |
| 3 | controle | sempre_comprado | BTC | 11.081 | 11,0 | 10,8 | 0,2 | 65,4 | 0,31 | 0,46 | 0,05 | 10,81 | 1 | 100,0 | 0,0 | — | controle |
| 4 | controle | caixa | BTC | 10.000 | 0,0 | 0,0 | — | — | — | — | — | — | 0 | 0,0 | -10,8 | — | controle |
| 5 | controle | caixa | ETH | 10.000 | 0,0 | 0,0 | — | — | — | — | — | — | 0 | 0,0 | 36,6 | — | controle |
| 6 | empilhamento | P(alta) > 0,5 → comprado; diário | BTC | 9.860 | 41,5 | -1,4 | 36,1 | 45,4 | 0,17 | 0,26 | -0,01 | 0,12 | 120 | 64,8 | -12,2 | 1,000 | rejeitado |
| 7 | controle | aleatório, mesma exposição dos modelos (mediana de 200) | BTC | 8.867 | — | -11,3 | — | — | — | — | — | — | — | — | -22,1 | — | controle |
| 8 | catboost | P(alta) > 0,5 → comprado; diário | ETH | 8.442 | 36,5 | -15,6 | 48,0 | 66,4 | 0,16 | 0,25 | -0,08 | 0,15 | 159 | 49,7 | 21,0 | 1,000 | rejeitado |
| 9 | lightgbm_optuna | P(alta) > 0,5 → comprado; diário | BTC | 8.293 | 34,9 | -17,1 | 48,5 | 50,7 | -0,02 | -0,02 | -0,12 | -0,04 | 161 | 47,0 | -27,9 | 1,000 | rejeitado |
| 10 | xgboost | P(alta) > 0,5 → comprado; diário | ETH | 8.055 | 32,4 | -19,5 | 49,7 | 72,8 | 0,10 | 0,16 | -0,10 | 0,03 | 164 | 46,3 | 17,1 | 1,000 | rejeitado |
| 11 | empilhamento | P(alta) > 0,5 → comprado; diário | ETH | 7.869 | 1,5 | -21,3 | 25,4 | 63,2 | 0,11 | 0,17 | -0,12 | 0,16 | 84 | 59,9 | 15,3 | 1,000 | rejeitado |
| 12 | logistica | P(alta) > 0,5 → comprado; diário | ETH | 7.741 | 6,8 | -22,6 | 32,1 | 61,5 | 0,08 | 0,12 | -0,14 | 0,19 | 106 | 51,4 | 14,0 | 1,000 | rejeitado |
| 13 | logistica | P(alta) > 0,5 → comprado; diário | BTC | 7.480 | 15,7 | -25,2 | 43,5 | 58,6 | -0,11 | -0,16 | -0,16 | -0,10 | 144 | 48,5 | -36,0 | 1,000 | rejeitado |
| 14 | hmm | P(alta) > 0,5 → comprado; diário | ETH | 7.237 | -24,2 | -27,6 | 4,7 | 63,6 | -0,04 | -0,05 | -0,16 | 0,56 | 16 | 39,0 | 8,9 | 1,000 | rejeitado |
| 15 | floresta_aleatoria | P(alta) > 0,5 → comprado; diário | ETH | 6.648 | 1,8 | -33,5 | 42,6 | 70,2 | 0,00 | 0,00 | -0,18 | 0,04 | 141 | 47,1 | 3,1 | 1,000 | rejeitado |
| 16 | extra_trees | P(alta) > 0,5 → comprado; diário | BTC | 6.550 | -5,0 | -34,5 | 37,2 | 48,8 | -0,24 | -0,34 | -0,27 | -0,25 | 123 | 46,5 | -45,3 | 1,000 | rejeitado |
| 17 | controle | sempre_comprado | ETH | 6.342 | -36,5 | -36,6 | 0,2 | 72,5 | 0,11 | 0,16 | -0,20 | -36,58 | 1 | 100,0 | 0,0 | — | controle |
| 18 | controle | aleatório, mesma exposição dos modelos (mediana de 200) | ETH | 6.151 | — | -38,5 | — | — | — | — | — | — | — | — | -1,9 | — | controle |
| 19 | ensemble_media | P(alta) > 0,5 → comprado; diário | ETH | 6.107 | -4,9 | -38,9 | 44,2 | 72,8 | -0,07 | -0,10 | -0,21 | -0,10 | 146 | 47,4 | -2,4 | 1,000 | rejeitado |
| 20 | lightgbm | P(alta) > 0,5 → comprado; diário | ETH | 6.058 | -0,3 | -39,4 | 49,7 | 69,2 | -0,10 | -0,14 | -0,23 | -0,13 | 164 | 47,0 | -2,8 | 1,000 | rejeitado |
| 21 | floresta_aleatoria | P(alta) > 0,5 → comprado; diário | BTC | 5.961 | -7,2 | -40,4 | 44,1 | 56,5 | -0,29 | -0,42 | -0,28 | -0,25 | 146 | 48,7 | -51,2 | 1,000 | rejeitado |
| 22 | ensemble_media | P(alta) > 0,5 → comprado; diário | BTC | 5.673 | -8,8 | -43,3 | 47,5 | 62,1 | -0,34 | -0,48 | -0,28 | -0,25 | 157 | 50,4 | -54,1 | 1,000 | rejeitado |
| 23 | lightgbm | P(alta) > 0,5 → comprado; diário | BTC | 5.588 | -1,9 | -44,1 | 56,2 | 51,7 | -0,38 | -0,53 | -0,35 | -0,21 | 186 | 51,5 | -54,9 | 1,000 | rejeitado |
| 24 | hmm | P(alta) > 0,5 → comprado; diário | BTC | 5.499 | -44,6 | -45,0 | 0,8 | 61,6 | -0,44 | -0,59 | -0,30 | -16,69 | 3 | 51,6 | -55,8 | 1,000 | rejeitado |
| 25 | catboost | P(alta) > 0,5 → comprado; diário | BTC | 4.503 | -25,3 | -55,0 | 50,5 | 64,7 | -0,57 | -0,77 | -0,37 | -0,37 | 167 | 49,0 | -65,8 | 1,000 | rejeitado |
| 26 | extra_trees | P(alta) > 0,5 → comprado; diário | ETH | 4.494 | -37,0 | -55,1 | 33,8 | 64,7 | -0,29 | -0,42 | -0,37 | -0,46 | 112 | 48,6 | -18,5 | 1,000 | rejeitado |
| 27 | xgboost | P(alta) > 0,5 → comprado; diário | BTC | 3.924 | -38,0 | -60,8 | 45,6 | 70,4 | -0,67 | -0,93 | -0,39 | -0,51 | 151 | 49,7 | -71,6 | 1,000 | rejeitado |
| 28 | lightgbm_optuna | P(alta) > 0,5 → comprado; diário | ETH | 3.566 | -43,4 | -64,3 | 46,0 | 74,8 | -0,37 | -0,55 | -0,39 | -0,44 | 152 | 51,8 | -27,8 | 1,000 | rejeitado |
