# Devolução de ganhos nas 429 operações
ChatGPT, 22/12/2026. Nova implementação sobre as mesmas fontes do CSV preparado pelo ChatGPT. Não constitui replicação por terceiro nem execução dos programas do Grok.

## Reprodução
Na raiz do repositório, com Python 3.11, execute

```sh
git show f8b14c6ae5809836bef831b7a78bef635746f5de:research/fase24/auditoria_24k/OPERACOES_24K.json > ops.json
python knowledge/grok/auditorias/mae_mfe_chatgpt/verificar_429.py ops.json /pasta/zips Palacio_MAE_MFE_429.csv
```

O último argumento é opcional para gerar recalculado_429.csv. Sua presença ativa a comparação dos 16 campos. SHA256 do CSV conferido b2dc9fc47c88703f3708de4421d90f934f365858c6b0ab13fa9f093bec4edb45. Tolerância de 0,00000051 ponto percentual nos três percentuais arredondados.

Use 76 ZIPs em uma pasta, de https://data.binance.vision/data/spot/{periodo}/klines/{ativo}/1h/{ativo}-1h-{data}.zip para BTCUSDT e ETHUSDT. Use monthly de 2025-01 a 2026-11 e daily de 2026-12-01 a 2026-12-15. Confira cada arquivo contra o respectivo .CHECKSUM antes de rodar. O programa testa integridade ZIP e continuidade das 34.272 velas.

## Resultado executado
429 chaves únicas por ativo e horas Unix UTC de entrada e saída. Os 858 preços de referência coincidem com o fechamento anterior. Líquido reconstruído por quantidade × diferença de preços menos quatro custos, tolerância US$ 0,000051. Nenhuma divergência além das tolerâncias.

Janela [entrada, saída). MAE e MFE são a menor e maior variação percentual bruta desde a entrada, incluindo zero. Horas dos extremos contam a partir de 1, com 0 para entrada. Fechamento positivo exige preço × 0,9995 × 0,999 > entrada × 1,0005 × 1,001.

|Resultado final|N|MAE mediana|MFE mediana|Fechamento líquido positivo|Primeira hora positiva mediana entre os que atingiram|
|---|---:|---:|---:|---:|---:|
|Ganho|131|−0,504%|4,267%|131|2|
|Perda|298|−1,712%|0,806%|168|3|

297 perdedoras tiveram máxima acima da entrada. Em 69 a máxima não cobriu custos, 61 superaram o equilíbrio apenas intrahora e 168 (56,38%) fecharam alguma hora acima dele. Dessas, 149 terminaram por TREND e 19 por stop. 129 vencedoras sofreram excursão adversa.

## Diagnóstico retrospectivo em US$
Mantendo entradas e quantidades, simulamos saída ao preço do primeiro fechamento líquido positivo, conservando a saída original se ausente.

|Grupo definido pelo desfecho original|Original|Cenário|
|---|---:|---:|
|131 vencedoras|+1.629,57|+320,80|
|168 perdas com sinal|−1.127,76|+302,66|
|130 perdas sem sinal|−1.245,32|−1.245,32|
|Total|−743,51|−621,86|

Escolher apenas as 168 exige conhecer a perda futura. A regra aplicada a todas sacrifica US$ 1.308,77 das vencedoras. Os extremos dependem do tempo em posição e da própria saída. Velas não revelam sequência intrahora ou liquidez. Observar e executar no mesmo fechamento é idealizado. Não modelamos latência, novas entradas, capital liberado nem dependência entre operações sobrepostas. Não há inferência causal, validação prospectiva ou justificativa para alterar stops. Uma avaliação futura deve congelar a regra antes da amostra e usar o primeiro preço executável posterior ao sinal em simulação integral da carteira.
