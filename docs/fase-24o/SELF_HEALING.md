# Fase 24-O — Autorrecuperação

Fluxo (`autorrecuperacao.py`): sintoma → **diagnóstico determinístico** (causa, gravidade, dependentes) → memória de incidentes (já falhou aqui?) → autorização por nível → procedimento **limitado** (máx. tentativas, espera exponencial) → **validação posterior** → se falhar, **reversão** → registro → escalonamento.

## Procedimentos conhecidos (todos nível VERDE)
| Causa | Procedimento | Limite |
|---|---|---|
| dependência indisponível (banco, API, notícias, dados) | `reconectar_dependencia` | 3 tentativas, espera 30 s dobrando |
| falha transitória / resposta malformada | `reexecutar_ciclo_idempotente` | 2 tentativas |
| estado corrompido | `restaurar_checkpoint` | 3 tentativas |
| dados inválidos | bloquear decisões (modo seguro) | — |
| cota esgotada | **nenhum**: aumentar orçamento é VERMELHO; degrada, alerta e espera a virada do dia | — |
| causa desconhecida | escalona para o engenheiro (AMARELO) | — |
Cada procedimento tem condição, limite, registro e reversão (campos obrigatórios de `Procedimento`).

## Proteções
- Isola o componente defeituoso; **dependentes são identificados e NÃO reiniciados** (sem cascata); mais de 3 recuperações simultâneas → modo seguro e alerta (possível causa comum).
- Procedimento que já falhou 2× nas mesmas condições e na mesma versão do código **não é repetido** (`falhou_antes`); nova versão do código permite nova tentativa.
- Parada de emergência acionada → nenhuma ação autônoma além de modo seguro e alerta.
- Procedimento cuja operação não seja VERDE é recusado.

## O que o sistema resolve sozinho / não resolve
Resolve (em simulação): falha transitória, dependência que volta, resposta malformada, arquivo de estado truncado. **Não resolve**: causa desconhecida, cota esgotada, procedimento que falhou repetidamente, reversão que falha, dados inválidos na origem, qualquer coisa VERMELHA.
**Evidência:** `research/fase24/autonomo_24o/RESULTADO_RESILIENCIA.json` — 32 casos recuperáveis (24 falhas individuais de agente, 6 dependências, resposta malformada, estado corrompido), 32 resolvidos (100 %), tempo médio 26,8 s e máximo 35 s (relógio simulado). **Cuidado:** os 100 % medem a lógica de decisão/validação/reversão com ações *simuladas que escrevi para funcionar*; não medem a capacidade de recuperar uma queda real. Casos que exigem humano/engenheiro: 4 de 4 escalonados corretamente (tentativas esgotadas, recorrência, causa desconhecida, cota esgotada).
