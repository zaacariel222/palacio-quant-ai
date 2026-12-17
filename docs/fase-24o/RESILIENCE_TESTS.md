# Fase 24-O — Testes de resiliência

**Automatizados:** `tests/test_fase24o_autonomo.py` (24 testes) + `tests/test_fase24n_resiliencia.py` (53, herdados da 24-N). **Medição:** `research/fase24/autonomo_24o/medir_resiliencia.py` → `RESULTADO_RESILIENCIA.json`. Relógio simulado; ações simuladas.

| Cenário da diretriz | Como foi coberto | Resultado |
|---|---|---|
| falha individual de cada agente | 24 casos, `Timeout` transitório | 24/24 resolvidos, 1–2 tentativas |
| falha simultânea | 3 recuperações em curso → recusa de cascata | modo seguro + alerta (teste); no laboratório 24-N, 4 agentes simultâneos sem derrubar os outros |
| IA indisponível / tokens | dependência `api_ia` (resolvido); cota esgotada (degrada, não aumenta orçamento) | correto |
| falha do banco | dependência `banco` (GUARDIAN etc. BLOCKED, modo seguro) | resolvido na reconexão |
| interrupção de comunicação | dependências `noticias`, `dados_mercado`, fontes | resolvidas |
| respostas inválidas | `formato_invalido` | reexecução; 1 caso |
| reinicializações simuladas | 24-N: queda no meio do ciclo, 0 duplicados, 0 perda | ok |
| recuperação de tarefas | idempotência persistente | ok |
| tentativas repetidas sem sucesso | 3 tentativas com espera 30/60 s, depois escalona; recorrência **não repete** | ok |
| correção experimental defeituosa | 7 variantes rejeitadas pelo revisor | 7/7 |
| reversão de alterações simuladas | revisor aplica a reversão e compara byte a byte | ok; reversão que falha → alerta humano |

## Métricas (simuladas)
Detecção ≤ 1 ciclo (1.800 s) por construção · recuperação média 26,8 s, máxima 35 s nas ações simuladas (as da 24-N, com ciclos, 900–6.245 s) · recuperação automática 32/32 dos casos recuperáveis (**medida da lógica, não da realidade**) · casos que exigem humano/engenheiro 4/4 · recorrências registradas ✓ · custo por recuperação 0 tokens · perda de dados 0 · integridade do estado recuperado ✓ (checkpoint com SHA-256).

## Não coberto
Falha real de processo/rede/disco na VPS; Telegram real; comportamento de um modelo de IA real como engenheiro; concorrência real entre processos (só entre threads no ORACLE).
