# Motor de Risco Independente

Código 100% determinístico (`src/risk/`), sem participação de LLM. Tem **prioridade operacional sobre o conselho executivo**: nenhuma decisão BUY/SELL é executada sem aprovação.

## Verificações

| Verificação | Regra padrão |
|---|---|
| Circuit breaker | Bloqueia após 4 perdas consecutivas ou 5% de perda em 24h (cooldown de 240 min) |
| Drawdown máximo | Bloqueia novas entradas com drawdown ≥ 10% |
| Perda diária | Bloqueia com perda do dia ≥ 3% |
| Posições abertas | Máximo de 5 |
| Exposição total | Máximo de 60% do patrimônio |
| Exposição por ativo | Máximo de 15% por ativo |
| Intervalo entre trades | Mínimo de 30 min no mesmo símbolo |
| Volatilidade do ativo | Bloqueia entrada com volatilidade > 8% |
| CLOSE/CANCEL | Sempre liberados (reduzem risco) |

Os limites vivem em `config/risk_limits.yaml`, são validados por Pydantic na carga e **não podem ser alterados pelos agentes**. Mudanças exigem decisão do proprietário e ficam registradas na versão dos limites (`limits_version`) presente em cada `RiskCheckResult`.

## Garantia estrutural

O schema `FinalDecision` rejeita BUY/SELL/CLOSE sem `RiskCheckResult` aprovado. Não é uma convenção: é uma validação que impede a existência de uma decisão executável não aprovada em qualquer caminho do sistema.
