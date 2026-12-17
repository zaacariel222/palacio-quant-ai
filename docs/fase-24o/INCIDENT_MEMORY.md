# Fase 24-O — Memória de incidentes

`incidentes.py`: SQLite com gatilhos que **bloqueiam UPDATE e DELETE** (testado). Incidente nasce uma vez; cada tentativa de recuperação é uma linha nova (`ok`, `falhou`, `revertido`, `recusado`) — incidentes malsucedidos ficam preservados.

Campos: id, data/hora, agente afetado, sintomas, causa, severidade, assinatura (agente+causa), versão do código, teste de regressão associado; por tentativa: procedimento, resultado, duração, detalhe.
Consultas: `falhou_antes(assinatura, procedimento, versão)` (evita repetir o que falhou nas mesmas condições; nova versão libera), `recorrencia`, `resolvido`, `resumo` (resolvidos, recorrentes, tempo médio).
Limite: a memória é local ao processo/arquivo; em produção exigiria volume persistente e backup (não implantado). Não há ainda ligação automática entre incidente e teste de regressão (campo existe, preenchimento é manual).
