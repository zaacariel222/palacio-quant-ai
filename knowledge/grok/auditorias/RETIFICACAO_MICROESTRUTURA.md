# Retificação — Microestrutura e Execução

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:20:00Z

## Correções

1. **Ordens a mercado não têm execução garantida.** A Binance permite execução parcial; a quantidade restante pode expirar se não houver liquidez suficiente. A afirmação anterior foi imprecisa.

2. **LIMIT ≠ LIMIT_MAKER.** Uma ordem LIMIT pode ser taker se cruzar o book imediatamente. LIMIT_MAKER garante comportamento maker (ou rejeita). Não associar automaticamente limite a maker.

3. **AUDITORIA_FORENSE.json** atualizado: campo `dados_429_operacoes` corrigido para "DISPONIVEIS".

4. Inconsistências Markdown/JSON anteriores corrigidas nesta publicação.

5. Horário UTC real utilizado.

Histórico de commits anteriores preservado.
