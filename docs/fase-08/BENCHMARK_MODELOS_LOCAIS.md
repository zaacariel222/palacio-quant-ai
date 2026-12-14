# Benchmark de modelos locais gratuitos na VPS — Fase 08 (14/12/2026)

**Objetivo.** Avaliar se um modelo aberto, rodando na própria VPS (2 vCPU, 8 GB), pode substituir a IA paga nos 4 agentes desconectados: SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS.

**Isolamento**
- Contêiner temporário do Ollama 0.13.5, limitado a 1,5 vCPU e 4 GB, em rede própria.
- Banco em memória: nada foi gravado em produção e nenhuma ordem foi criada.
- **No fim, foram removidos:** contêiner, volume com os modelos, rede e imagem. Nada ficou instalado (`docker ps -a | grep bench` → 0).

**Método.** `research/fase08/benchmark_local.py` reproduz as 4 etapas do conselho com:
- os prompts oficiais;
- o mesmo Gateway e o mesmo formato JSON;
- a mesma checagem de "números sem origem nos dados".

Entrada: as 2 reuniões reais das 15:00 UTC (BTC e ETH, 20 relatórios de analistas cada). São 8 chamadas por modelo. Resultados em `evidencia/benchmark/`.

## Resultados

| Modelo | RAM usada | Respostas válidas | Tempo médio / máximo por chamada | Números inventados | Sinais e coerência |
|---|---|---|---|---|---|
| qwen2.5 1.5B | 1,1 GB | 5/8 | 54 s / 82 s | 0 | **Incoerente.** O mesmo campo gerou BUY, CANCEL, CLOSE e SELL. Há textos sem sentido ("Ações na plataforma…"). Inutilizável |
| qwen2.5 3B | 2,1 GB | 7/8 | 127 s / 200 s | 0 | Coerente, mas **só repete o consenso** dos analistas (WAIT em todas as respostas). Não acrescenta análise nova |
| llama3.2 3B | 2,5 GB | **0/8** | 91 s / 149 s | — | Nenhuma resposta no formato exigido. Inutilizável |

## Impacto nos demais serviços

Medido a cada 15 s, em 2 rodadas e 271 amostras, incluindo o ciclo oficial das 17:00 UTC.

| Métrica | Resultado |
|---|---|
| API `/health` | 271/271 com HTTP 200; latência máxima de 19 ms (média de cerca de 4 ms) |
| Memória disponível | Mínima de 4,0 GB (de 7,9 GB) |
| Carga | Máxima de 2,08 (2 vCPU) |
| Duração do ciclo das 17:00 | 183 ms (BTC) e 152 ms (ETH). Nos ciclos sem benchmark: 135–203 ms |
| Ciclos perdidos ou repetidos | Nenhum (8 reuniões, 0 repetidas) |

## Conclusão (sem promessa de qualidade)

1. **Só o qwen2.5 3B é tecnicamente viável.** Mas um conselho custa cerca de 8,5 min por ativo: 4 chamadas de ~2 min. Seriam ~17 min de CPU por hora para BTC e ETH; disparando só nos eventos relevantes (~37% das horas), ~6 min por hora em média.
2. **Ele não demonstrou inteligência adicional.** Nas 2 reuniões, repetiu o consenso. Com amostra de 2 reuniões, não há base para dizer que melhora as decisões.
3. **Recomendação:** não instalar de forma permanente agora. Se você quiser, o próximo passo seguro é um **teste em sombra** por 7 dias com o qwen2.5 3B, nas seguintes condições:
   - só nas horas com evento relevante;
   - limite de 1,5 vCPU e prazo por chamada de 240 s;
   - **sem influenciar a decisão oficial**;
   - comparação contra WAIT com `research/fase07/avaliacao_decisoes.py`.

   Requer sua aprovação.
4. **Qualidade real de decisão** continuaria exigindo um modelo grande. Pela estimativa da Fase 07, o Sonnet/Haiku por evento e com contexto resumido custaria cerca de US$ 16/mês. Nada foi contratado.
