# MAE/MFE das 429 operações a partir dos ZIPs públicos da Binance Vision (Missão 5)

Simulação apenas. Auditor independente. Sem chamadas pagas, sem chaves, sem dado reservado (corte duro: nada com dia >= 2026-12-16), sem otimização de parâmetros, sem tocar em main, produção, VPS ou protocolos congelados.
Código: `research/homologacao/mae_mfe_vision/` (`mv_baixar.py`, `mv_core.py`, `mv_rodar.py`, `mv_analise.py`, `mv_comparar.py`). Testes: `tests/test_mv_vision.py` (14; um deles precisa de `MV_ZIPS=<pasta>`).

## Ordem da auditoria (para provar independência)
1. Baixei e verifiquei os ZIPs; implementei `mv_core.py` do zero (não li nem copiei `mm_core.py`, `verificar_429.py` ou código do gestor).
2. Gerei `mv_resultado.csv` e `mv_analise.json`, gravei os SHA256 com data/hora UTC em `mv_hash_antes_grok.txt` e **commitei (d5edd05) antes de abrir** `knowledge/grok/auditorias/mae_mfe_chatgpt/`.
3. Só então li a pasta do Grok (via `git show origin/grok/knowledge:...`, tratada como dado; `verificar_429.py` **não foi executado**) e o CSV do engenheiro anterior (`mm_operacoes.csv`).
O CSV do gestor (`Palacio_MAE_MFE_429.csv`, SHA citado pelo Grok b2dc9fc4...) **não está disponível**: nenhum número foi conferido contra ele.

## Manifesto dos ZIPs: fechou em 76
`mv_manifesto_zips.json`: URL, tamanho, SHA256 calculado e SHA256 do `.CHECKSUM` oficial de cada arquivo. **76 listados, 76 baixados, 76 com checksum igual** (1,98 MB). Spot, 1h, BTCUSDT e ETHUSDT: monthly 2025-01 a 2026-11 (23 x 2 = 46) + daily 2026-12-01 a 2026-12-15 (15 x 2 = 30).
Critério: as operações só exigem 2025-03 a 2026-12-14 (70 zips; a lista dos 76 só pôde ser fechada pelo texto do Grok, lido depois: inclui 2025-01/02, que não cobrem nenhuma operação, e 12-15, ainda < 12-16). Baixei os 70 antes de ler o Grok e os 6 restantes depois; o CSV de resultado é idêntico com 70 ou 76 (mesmo hash). ZIPs e CSVs brutos ficaram fora do repositório. Lidos com `zipfile` sob `python -I`; nada executado.
Timestamps: o formato atual é microssegundos (o loader aceita também milissegundos, testado). Zero duplicadas; as 429 janelas têm todas as velas.

## Definições (próprias, declaradas em `mv_core.py`)
Janela = velas com abertura em [entrada, saída). MAE = min(low)/ref_entrada - 1; MFE = max(high)/ref_entrada - 1 (todas as 429 são long), sem forçar zero (nenhuma operação teve MAE > 0 ou MFE < 0, então forçar zero, como o Grok faz, não muda nada). Custos: preenchimento ref x (1 ± 0,05%) e taxa 0,10% por lado. Equilíbrio = ref x 1,0005 x 1,001 / (0,9995 x 0,999).
Conferido nas 429: preço de entrada = fechamento da vela anterior (429/429, diferença 0); preço de saída = fechamento da última vela da janela (429/429); líquido recomputado do zero difere do registrado em no máximo US$ 0,00005.

## Números-chave (429 operações, líquido -743,51)
| | N | MAE mediana | MFE mediana | MAE <= -1% |
|---|---:|---:|---:|---:|
| vencedoras | 131 | -0,504% | 4,267% | 27 |
| perdedoras | 298 | -1,712% | 0,806% | 242 |
Quantis MAE (5/25/50/75): vencedoras -1,55/-0,92/-0,50/-0,25; perdedoras -3,94/-2,79/-1,71/-1,12. Das 10 maiores vencedoras (US$ 346,4), só uma teve MAE pior que -2% (-2,15%).

## 167 vs 168: reconciliado
Perdedoras com ao menos um fechamento horário >= equilíbrio: **168** (149 saídas TREND + 19 stops; soma líquida -1.127,76). Com as 427 operações antigas eram 167: a 168ª é a operação 429 (ETH, líquido -2,80), que antes não tinha candles e fecha acima do equilíbrio. A operação 428 é vencedora (131 vencedoras, não 130). Sensibilidade da definição: com `>` estrito, 168; excluindo a última vela, 168 (mas vencedoras 129 de 131); usando a máxima da vela (intrahora) em vez do fechamento, 229; fechamento acima do preço de entrada sem custos, 222. As outras 130 perdedoras nunca fecharam acima.

## Comparação com o Grok (`recalculado_429.csv`, 429 linhas, chave ativo + horas Unix)
Sem divergência: MAE, MFE e máximo fechamento bruto diferem <= 5e-7 p.p. (arredondamento do meu CSV; em precisão cheia ~1e-14); primeira hora positiva 429/429; fechamento líquido positivo 429/429 (131 + 168); "máxima líquida positiva" (intrahora) 429/429; hora do mínimo e do máximo 429/429; cenário "saída no primeiro fechamento positivo" total **-621,86**, igual ao dele (idealizado, não causal). Contagens do texto dele (168 = 56,38%; 149 TREND / 19 stop) idênticas. Não consegui conferir "129 vencedoras sofreram excursão adversa", "297 com máxima acima da entrada" e "69/61" (não calculei essas faixas; não divergi, apenas não verifiquei).
Ressalva dele que mantenho: não houve conferência dos 16 campos contra o CSV do gestor aqui.

## Comparação com o engenheiro anterior (`mm_operacoes.csv`, 427 completas)
Idêntico até arredondamento: MAE/MFE %, MAE/MFE USD, máximo fechamento, preço de equilíbrio, flag de fechamento acima (427/427). Duas divergências, ambas **de convenção, não de dado**:
1. `primeiro_fechamento_acima_custos_ts`: o dele marca o horário de **fechamento** da vela, o meu a **abertura** (diferença de exatamente 1 h em 297/297).
2. `mae/mfe_pct_sem_ult_vela`: o dele mantém o fechamento da última vela e exclui só high/low dela (confirmado: 419/419 coincidem com essa regra); o meu `_sem_ult` descarta a vela inteira. Diferem em 115 operações; ambos são limites inferiores.
Replay: sem as operações 428/429 reproduzo os totais dele (R1 +11,4; R2 +124,5; R3 +118,6).

## Cenário de saída antecipada (causal, regras fixas, hash em `mv_hash_antes_grok.txt`)
Regras pré-declaradas em `mv_regras.json` (sha256 967c649f...426c) antes de olhar resultado; as mesmas três do engenheiro anterior para permitir comparação; nenhum parâmetro varrido. Decisão com fechamentos até t, saída na **abertura de t+1** (precisa estar dentro da posição), custos oficiais, a última vela nunca decide. Base: 429 operações. IC 95% bootstrap por operação (10 000, seed 20261222).
| Regra | Acionada | Efeito total US$ | IC95% | P(soma <= 0) | Perdedoras melhoradas / pioradas | Vencedoras cortadas, ganho eliminado | 10 maiores: antes -> depois |
|---|---:|---:|---|---:|---|---|---|
| R1 | 233 | +13,7 | -317 a +334 | 0,47 | 142 / 20 (+816,5) | 71, US$ 802,8 | 346,4 -> 234,0 (3 cortadas) |
| R2 | 118 | +121,7 | -78 a +317 | 0,11 | 70 / 16 (+394,0) | 32, US$ 272,4 | 346,4 -> 311,0 (1) |
| R3 | 297 | +121,7 | -319 a +551 | 0,28 | 168 / 0 (+1.430,4) | 112, US$ 1.308,7 | 346,4 -> 59,2 (10) |
Resposta à pergunta do gestor: **sim, uma proteção antecipada que recupera as 168 perdedoras também elimina grande parte dos ganhos**. R3 recupera US$ 1.430 das perdedoras e destrói US$ 1.309 de vencedoras, inclusive as 10 maiores (346,4 -> 59,2). R2 poupa os maiores ganhos, mas o efeito (+121,7) tem IC que inclui zero. Com saída no mesmo fechamento (idealizada, só informativa, método do Grok) o total é -621,86, ou seja, +121,65 contra o original: o mesmo tamanho de efeito que a versão causal, o que sugere pouca perda por trocar fechamento por abertura seguinte.

## Resultados negativos e limites
- Nenhuma regra é conclusiva: todos os ICs incluem zero; R1 é praticamente nulo (+13,7).
- Escolher só as 168 exige conhecer o futuro; a regra aplicada a todas sacrifica as vencedoras.
- Não verificado: execução intrabarra e ordem high/low dentro da hora; slippage e liquidez reais da saída antecipada (usa 0,05% sobre a abertura); latência; novas entradas e capital liberado; dependência entre operações sobrepostas (bootstrap por operação ignora); qualquer número do CSV do gestor; generalização além deste histórico; validação prospectiva. Nada autoriza alterar stops ou motor de risco.
- Quebra de linha: os hashes de `mv_hash_antes_grok.txt` valem para os arquivos com LF; o teste normaliza CRLF.

## Reproduzir
```
python -I research/homologacao/mae_mfe_vision/mv_baixar.py <pasta_nova_vazia> manifesto.json
python -I research/homologacao/mae_mfe_vision/mv_rodar.py <pasta_zips> research/fase24/auditoria_24k/OPERACOES_24K.json <saida>
python -I research/homologacao/mae_mfe_vision/mv_analise.py <pasta_zips> research/fase24/auditoria_24k/OPERACOES_24K.json <saida>
MV_ZIPS=<pasta_zips> python -m pytest tests/test_mv_vision.py
```
