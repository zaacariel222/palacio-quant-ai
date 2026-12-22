# Auditoria Técnica — `calcular_mae_mfe.py` e `reconstruir_candles.py` (Grok)

- **Autor:** Manu
- **Data:** 22/12/2026, 08:37 BRT (`2026-12-22T11:37:00Z`)
- **Branch auditada:** `grok/knowledge` (HEAD `bcff2be`)
- **Classificação:** `CONFIRMADA` | **Veredito:** **`DEFEITO_NAO_CORRIGIDO — AUTODECLARACAO_REJEITADA`**

## 1. Resumo Executivo

A auditoria independente reproduziu em Python (somente leitura) o comportamento de `knowledge/grok/pesquisas/calcular_mae_mfe.py` sobre o dataset real `research/fase24/auditoria_24k/OPERACOES_24K.json` (`429` operações).

1. **Versão original (`0a80abd`, `08:25:04 BRT`):** era um **stub literal** — `mae_mfe(op, candles)` retornava sempre `{"mae": None, "mfe": None, "status": "requer_alinhamento_temporal"}`. Confirma integralmente o achado do gestor.
2. **Versão "corrigida" (`8703566`, `08:30:22 BRT`, HEAD `bcff2be`):** embora `knowledge/grok/ESTADO_ATUAL.json` (`d6bf563`) declare `"SCRIPTS_MAE_MFE_CORRIGIDOS_E_AUDITORIA_SAIDAS_PUBLICADA"`, **o defeito persiste**. Ao passar `ops[0]` real de `OPERACOES_24K.json` para `calcular_mae_mfe()`, o retorno é `{'mae': None, 'mfe': None, 'status': 'janela_invalida'}` — o mesmo para **429 de 429 operações (100% vazios)**.

## 2. Causas Raiz Comprovadas

| ID | Tipo | Gravidade | Causa Raiz |
|---|---|---|---|
| **CR-1** | Defeito de programação | **ALTA** | **Incompatibilidade de schema:** lê `ts_entrada_ms`/`ts_saida_ms`, mas `OPERACOES_24K.json` usa `"entrada"`/`"saida"` (ISO string sem timezone, ex.: `"2025-03-02T09:00"`). Ambos caem em `0` → `ts_ent >= ts_sai` → `None` em 100% das 429 operações. |
| **CR-2** | Defeito de programação | **ALTA** | **Sem pipeline CLI executável:** `if __name__ == "__main__":` apenas imprime 2 frases e encerra (`NÃO EXECUTADO`), sem ler `OPERACOES_24K.json`, sem converter datas e sem gerar saída. |
| **CR-3** | Limitação científica | **MÉDIA** | **Métricas incompletas:** calcula apenas `mae`/`mfe` brutos (`high`/`low`), sem preço de equilíbrio líquido de custos (`taxa` + `deslize`) nem fechamento horário (`close`) acima dos custos — incapaz de reproduzir `297/229/168` e `33/19`. |
| **CR-4** | Defeito de programação | **MÉDIA** | **Validação incompleta e fragilidade:** `load_candles()` não checa lacunas internas em `[ts_ent, ts_sai)`, `ativo: str` é ignorado, e `reconstruir_candles.py` faz 1.366 downloads diários sequenciais (`32.784` candles teóricos vs. `34.272` do gestor) abortando em qualquer hora de manutenção da corretora. |

## 3. Hashes SHA-256 Auditados
- `calcular_mae_mfe.py` (`0a80abd`): `856f858d8ebf6cc46bd6bf36958c0f261648724af4c7bc33b4dc5840cd8df529`
- `calcular_mae_mfe.py` (`8703566` / `bcff2be`): `413079d8ebee79bed7b7c5ec1f89e3c1b63bdc6d82e246a0aa108751c1a0ed4f`
- `reconstruir_candles.py` (`8fa7378`): `5410dd68401fb763980e6b5b102f176449d7b45cd09c50e8fc9b377a93787280`
- `reconstruir_candles.py` (`f9ae99d` / `bcff2be`): `82184d1ee79590f1f9cf96a68fe2ff61a85c8436d491adfc4cd8e456cb2b473f`
- `OPERACOES_24K.json` (`claude/controladoria-financeira`): `74e090d82ca0df00074249f91e81b87b44a7a0fa5257c56cb1a79155122eba53`

## 4. Pendências Registradas
- **`PEND-GRK-009` (`DEFEITO_PROGRAMACAO`, `ALTA`, `ABERTA`)** — `calcular_mae_mfe.py` retorna `None` em 429/429 operações reais.
- **`PEND-GRK-010` (`LIMITACAO_CIENTIFICA`, `MÉDIA`, `ABERTA`)** — ausência de reprodução independente dos números do gestor e cobertura divergente em `reconstruir_candles.py`.
