# Missão 3 — Validação definitiva dos detectores de dados

Dados: **candles reais** (6 ativos, 1 h, anteriores a 16/12/2026 00:00 UTC; o período reservado não é lido). **Nada foi ajustado com o conjunto reservado.** Script: `research/fase24/excelencia_24s/validar_detectores_s.py`; resultados em `RESULTADO_DETECTORES_S.json`.

## (a) Os "10,3% de lacunas não detectadas": a causa é o CORRUPTOR do teste, não o detector
De 600 janelas em que o teste "injetou lacuna", o corruptor criou uma lacuna real em **563** e apenas **encurtou a ponta da janela** em **37 (6,2%; na rodada anterior 10,3%)** — nesses casos não existe buraco para detectar.
Sobre as 563 lacunas reais: **recall de v1, v3 e v4 = 100% (563/563)**; **0 sinais do v4 em janelas sem lacuna real**. Conclusão: os "não detectados" eram janelas sem defeito; o detector não falhou. (Limite: o 6,2% vs 10,3% vem de sementes diferentes; ambas as taxas são do corruptor.)

## (b) Ampliação com dados reais
| Cenário | Resultado |
|---|---|
| Regimes limpos (alta 522, queda 510, lateral 891, vol. baixa 642, média 641, alta 640 janelas) | falso positivo **0** em v1, v3 e v4 |
| 280 janelas em torno das 25 maiores variações horárias por ativo (eventos extremos reais) | **0 bloqueadas** por qualquer versão: o mercado real extremo não é confundido com dado corrompido |
| Dados atrasados | atraso de 0–1 h: ninguém sinaliza (por desenho); **≥ 2 h (2, 3, 6, 24): v3 e v4 100%, v1 0%** |
| Inconsistências temporais (taxa de detecção) | trecho invertido: todos 100%; unidade em segundos, último repetido, trecho voltando 3 h, janela do futuro (+5 d): v3 e v4 100%, v1 0%; **desalinhado em 30 min: v1 0%, v3 0%, v4 0% (ANTES do conserto)** |
| Histórico real | 25–28 lacunas reais por ativo grande; 0 duplicatas; 0 candles desalinhados |

## Fraqueza real encontrada e corrigida
Candles com `open_time` fora da grade do intervalo (ex.: 30 min deslocados ou segundos) passavam em **todas** as versões. Correção em `agentes_q.validar_candles_q`: checa `open_time % passo == 0` (`GRADE_MS`), mensagem "candles fora da grade do intervalo". Depois: v4 detecta 100% (desalinhado), falso positivo continua **0** nos regimes reais e **0 candles desalinhados** no histórico real (a regra não rejeita dado real). Regressão: 228 testes anteriores dos agentes seguem verdes; novos em `tests/test_fase24s_detectores.py`.
## Limites
* Janelas de 1 h; outros intervalos usam a mesma regra mas não foram medidos com dados reais.
* "Evento extremo" = maiores movimentos do histórico real, não crises sintéticas.
* O detector v4 não detecta dado *plausível mas falso* (preço adulterado dentro da faixa): fora do escopo e não medido.
