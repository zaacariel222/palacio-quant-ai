# Mapa de Conhecimento

## Arquivos-chave

- `research/fase24/auditoria_24k/OPERACOES_24K.json` (f8b14c6): 429 operações.
- `knowledge/grok/auditorias/mae_mfe_chatgpt/` (1ee6d72): recálculo e resultado do gestor.
- `knowledge/grok/pesquisas/calcular_mae_mfe.py` e `reconstruir_candles.py`: scripts (corrigir parser).
- Auditorias forenses e de microestrutura em `knowledge/grok/auditorias/`.

## Fórmulas relevantes

- Preço de equilíbrio: entrada × (1,0005 × 1,001) / (0,9995 × 0,999).
- MAE/MFE: min/max de (high/low / entrada - 1) na janela [entrada, saída).

## Fontes

- Binance Vision (klines públicos, microsegundos pós-2025-01).
- Sweeney (1997) sobre MAE/MFE.
- Documentação oficial Binance para taxas e execução.

## Limitações

- Histórico das 429 é exclusivamente diagnóstico.
- Sem sinais completos por agente.
- Sem reprodução independente de MAE/MFE sobre candles brutos por Grok.
