# Erros e Retificações

## Erros cometidos por Grok

1. Declaração prematura de correção de `calcular_mae_mfe.py` sem teste com o esquema real do JSON (PEND-GRK-009).
2. Registro de horários futuros em alguns documentos (corrigido posteriormente).
3. Afirmação inicial de dados ausentes quando estavam no repositório (retificado em auditorias anteriores).

## Retificações

- Dados das 429 operações estão em `research/fase24/auditoria_24k/OPERACOES_24K.json` (commit f8b14c6).
- Scripts de reconstrução de candles publicados, mas não executados por Grok.
- Auditoria do cenário do gestor: metodologicamente frágil, reconhecida.
