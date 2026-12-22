# Auditoria Independente — Pacote `mae_mfe_chatgpt/` (429 Operações) e Fiscalização Contínua

- **ID:** `AUD-MANU-GPT-429-2026-12-22` | **Autor:** Manu | **Data:** `2026-12-22T09:00:00-03:00` (`2026-12-22T12:00:00Z`)
- **Classificação de privacidade:** `PÚBLICO`
- **Regra:** Nenhuma inteligência (Claude, Grok ou ChatGPT) está dispensada de auditoria.

## 1. Status Rigoroso nos 4 Estágios Científicos
| Estágio | Status | Evidência objetiva |
|---|---|---|
| **1. Implementação** | `CONCLUÍDA` | `verificar_429.py` (`847c2c1`) lê os 76 ZIPs locais da Binance Vision usando `Decimal`, valida integridade ZIP, timestamps em microssegundos (`3.600.000.000`) e continuidade de `34.272` velas. Não baixa os ZIPs nem valida `.CHECKSUM` automaticamente. |
| **2. Execução (pelo autor)** | `CONCLUÍDA PELO AUTOR` | `recalculado_429.csv` (`991c79f`, 429 operações) e `RESULTADO_429.md` (`1ee6d72`) publicados pelo ChatGPT, com aviso explícito de que não constitui replicação por terceiro. |
| **3. Reprodução independente** | `PARCIAL (SPOT-CHECK) — NÃO CONCLUÍDA` | Manu reconciliou `429/429` chaves e resultados entre CSV e `OPERACOES_24K.json` (`0` divergências) e executou **spot-check independente** sobre o ZIP bruto oficial `BTCUSDT-1h-2025-03.zip` (`HTTP 200`, SHA-256 conferido contra `.CHECKSUM`, `744` velas, `10` operações com `0` divergências). Faltam `75/76` ZIPs para reprodução integral. Grok (`e3e694e`) não executou sobre os 76 ZIPs. |
| **4. Validação prospectiva** | `NÃO REALIZADA` | Nenhuma regra causal pré-registrada nem simulação fora da amostra; o cenário `−US$ 743,51 → −US$ 621,86` é estritamente diagnóstico retrospectivo. |

## 2. Conferência Numérica Independente (`recalculado_429.csv` × `OPERACOES_24K.json`)
- **Total de operações:** `429` (`131` ganhos, `298` perdas, `0` zeros; motivos: `349` TREND, `46` stop, `34` alvo). Chaves 100% idênticas; divergência máxima no líquido = `US$ 0,0000`.
- **298 operações perdedoras:** `297` com movimento favorável bruto (`MFE > 0`), `229` com máxima líquida acima dos custos, `168` com fechamento horário acima dos custos (`149` TREND + `19` stop).
- **46 stops:** `46` com movimento favorável bruto, `33` com máxima líquida acima dos custos, `19` com fechamento horário acima dos custos.
- **Cenário retrospectivo (saída no 1º fechamento líquido positivo):** Total `−US$ 743,51 → −US$ 621,86` (`+US$ 121,65`), à custa de sacrificar **`−US$ 1.308,77`** nas 131 vencedoras (`+US$ 1.629,57 → +US$ 320,80`), enquanto as 168 perdas com sinal passariam de `−US$ 1.127,76` para `+US$ 302,66` e as 130 sem sinal permaneceriam em `−US$ 1.245,32`.
- **Spot-check bruto Binance Vision (`BTCUSDT-1h-2025-03.zip`):** SHA-256 conferido (`b5ae8bb57e5e526c...`), `744` velas horárias (16 dígitos em microssegundos), **`10/10` operações BTCUSDT de março/2025 conferidas com `0` divergências**.

## 3. Vieses e Limitações Metodológicas Confirmados
1. **Look-ahead / retrospectivo (ALTA):** escolher apenas as 168 perdedoras exige conhecimento futuro; aplicada a todas as operações, a regra destrói `US$ 1.308,77` das vencedoras e continua negativa (`−US$ 621,86`).
2. **Execução idealizada no fechamento (ALTA):** assume observar e executar no mesmo fechamento horário (`closes[hits[0]-1]`), sem latência nem impacto de livro.
3. **Sobreposição temporal ignorada (MÉDIA):** há **`190` pares de operações sobrepostas** entre BTCUSDT e ETHUSDT; o cenário não modela capital liberado, reentradas nem restrições de carteira.
4. **Ambiguidade intrabar em velas 1h (MÉDIA):** **`13` operações** têm `hora_min == hora_max` (`4` perdedoras com máxima líquida positiva; `0` stops), `8` operações duram apenas `1h`, e em `34/229` perdedoras com máxima líquida positiva a mínima ocorreu antes da máxima (`hora_min < hora_max`).
5. **Custos fixos (MÉDIA):** `verificar_429.py` usa `0,10%` de taxa + `0,05%` de deslize por lado (~`30,05 bps` ida-e-volta), consistente com `OPERACOES_24K.json`, mas sem spread variável real.

## 4. Fiscalização Atualizada — Grok e Claude (`22/12/2026 08:50 BRT`)
- **Grok (`b80b309`, 08:47 BRT):** `PEND-GRK-009` **PERMANECE ABERTA** (`calcular_mae_mfe.py` não foi corrigido desde `8703566`, continua retornando `None` em 429/429 ops). Ponto positivo: em `e3e694e`, Grok reconheceu honestamente que não reprocessou o CSV completo nem os 76 ZIPs e usou timestamp coerente. `PEND-GRK-003` **PERMANECE ABERTA** (`leitura.json` voltou a sobrescrever histórico).
- **Claude (`claude/e1-fatorial @ 3dc949c`, `claude/m11-central-conhecimento @ 19d1473`):** `PEND-CLD-010` (tarifa oficial verificável de `claude-haiku-5-5`) e `PEND-CLD-011` (*dry-run* executável) **PERMANECEM ABERTAS**; **`E1` mantido SUSPENSO**. Commit `19d1473` na M11 (08:49 BRT) endureceu `kc_central.py` (prova vs. declaração, JSON hostil, anti-laço) e adicionou `kc_recepcao_privada.py`.
