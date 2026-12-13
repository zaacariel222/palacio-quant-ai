# Segurança

## Princípios

- **Simulação primeiro**: o ambiente padrão é paper trading. Testnet exige credenciais próprias de testnet. Operação real está fora do escopo desta fase.
- **Sem credenciais no código**: segredos vêm de variáveis de ambiente (`.env`, nunca commitado). `.env.example` não contém valores reais.
- **Agentes sem acesso a chaves**: nenhum agente recebe credenciais de corretora; o EXECUTOR usa o adaptador de execução, e o MAGNUS não possui acesso direto a chaves.
- **Limites somente leitura**: agentes não modificam `risk_limits.yaml` nem as próprias configurações em tempo de execução.
- **Instruções externas não são comandos**: conteúdo de notícias/redes sociais é tratado como dado, nunca como instrução (proteção contra prompt injection nas fontes).
- **Auditoria append-only**: reuniões, decisões e ordens são registradas para investigação posterior.
- **Idempotência de ordens**: IDs de cliente duplicados são rejeitados pelo simulador, prevenindo execução dupla.

## Checklist antes de qualquer ambiente real

1. Revisão de segurança independente do código de execução.
2. Chaves com permissões mínimas (sem saque), IP allowlist e rotação.
3. Limites de risco revisados e testados em testnet por período prolongado.
4. Monitoramento e alertas (SENTINEL) conectados a canais reais.
5. Plano de parada de emergência (HALT) testado.
6. Conformidade regulatória avaliada para a jurisdição de operação.
