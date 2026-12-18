# Capacidade da VPS — Fase 24-R, Missão 5

**Método.** Somente leitura, uma sessão SSH com `nice -n 19`, comandos de consulta (`free`, `df`, `ps`, `docker ps/stats --no-stream/system df/logs --since`, `vmstat 3`).
Nada foi iniciado, parado, reiniciado, instalado ou alterado. Medição em 18/12/2026 ~03:15 UTC. Identificadores da máquina (IP) não constam deste documento.

## Medido

| Recurso | Valor | Observação |
|---|---|---|
| SO / kernel | Ubuntu 24.04.5 LTS, 6.8.0-155 | uptime 3 dias e 13 h |
| vCPU | 2 | carga 1,85 / 1,43 / 0,99 (1, 5, 15 min); `vmstat`: ~50% usuário, 47% ocioso, 0% espera de E/S |
| RAM | 7.940 MB total, 4.275 MB usados, **3.665 MB disponíveis** (3.798 MB em cache) | |
| Swap | 2 GB, 176 MB usados | pequeno uso: sinal de leve pressão, não de saturação |
| Disco | 17 GB usados de 96 GB (17%), 80 GB livres | em 24-N a leitura foi 26 GB usados; a diferença **não foi investigada** |
| Docker | 9 imagens (8,2 GB), 11 volumes (2,1 GB), cache de build 1,3 GB (295 MB recuperável) | |
| Contêineres | 15 no ar; os 9 com verificação de saúde estão `healthy` | os outros 6 (`backup-contas`, `laboratorio`, `ollama`, `proxy`, `prometheus`, `backup`) não têm health check declarado |

**Consumo por contêiner (instantâneo):**

| Contêiner | CPU | Memória / limite |
|---|---|---|
| ollama | **100%** (≈1 núcleo; limite 1,2 CPU) | **2,34 GiB / 3 GiB (78%)** |
| worker | 0,2% | 193 MiB / 1 GiB |
| api | 0,2% | 109 MiB / 1 GiB |
| telegram | 0% | 107 MiB / 384 MiB (28%) |
| postgres | 0,1% | 96 MiB / 1,5 GiB |
| deploy-trabalhador | 0% | 26 MiB / 1 GiB |
| frontend, prometheus, laboratório, proxy, demais | ≤ 0,01% | ≤ 45 MiB cada |

**Ollama:** o runner (processo do modelo) tinha 15 min de vida e 2,2 GB de RSS, a ~100% de um núcleo. Os logs mostram requisições `/v1/chat/completions` de 1,5 a 4 min cada,
uma a cada 2–4 min (as cinco mais recentes: 4m05s, 3m22s, 1m34s, 1m59s, 3m10s) e um carregamento de modelo de 36 s. **Ollama é o maior consumidor da máquina**, sozinho usa ~metade da CPU
e ~30% da RAM. Quem o está chamando não foi investigado (somente leitura de processos/logs).

**Erros nas últimas 24 h (contagem por contêiner; classificados por tipo):**

| Contêiner | Ocorrências | Tipo |
|---|---|---|
| postgres | 5.435 | **5.424 = `duplicate key value violates unique constraint "oportunidades_meeting_id_horizonte_h_key"`**; 11 outros (coluna/relação inexistente em consultas isoladas) |
| telegram | 25 | `Connection reset by peer` / timeout de leitura, com nova tentativa automática |
| worker | 19 | fonte blockchain indisponível (timeout) ×15; stream da Binance caiu ×2; RSS CoinDesk HTTP 429 ×2 |
| demais 12 | 0 | |

Os erros de rede são tolerados (nova tentativa). **O de chave duplicada é um achado de produção**: ~3,8 inserções duplicadas por minuto na tabela `oportunidades`, que o banco
rejeita. Não é perda de dados, mas é ruído constante (e escrita desperdiçada). Não foi alterado — produção está fora do escopo; fica como recomendação ao fundador/engenheiro.

## NÃO VERIFICADO

* Tamanho do banco PostgreSQL e crescimento por dia: a consulta `psql` dentro do contêiner não retornou saída, e nenhuma nova tentativa foi feita para não tocar no banco de produção. O que se sabe: volumes Docker somam 2,1 GB.
* Pico de RAM/CPU do Ollama ao carregar modelos maiores (o limite é 3 GiB e está em 78%).
* Comportamento da VPS em horários de pico de mercado; uma única amostra de 3 s de `vmstat`.

## Cabe produção + sombra v4 nas 8 GB?

Estimativa (a sombra **não** foi iniciada; os números vêm do teste de estabilidade de 500 ciclos em 24-Q e das medições de hoje):

| Item | Valor |
|---|---|
| CPU por ciclo | ~0,8 s de um núcleo (775 ms médio, p95 901 ms); 1 ciclo/hora/ativo ⇒ < 0,1% de um núcleo |
| Memória | pico de heap Python 18 MB; processo completo estimado em 120–150 MB (como os contêineres api/worker, 109–193 MiB) — **estimado, não medido** |
| Disco | ~70 KB por ciclo; 14 dias × 24 ciclos × 2 ativos ≈ 47 MB (+ WAL); desprezível frente a 80 GB livres |
| Rede e API paga | zero (modo sombra sem IA e sem chamada de mercado própria; usaria os dados já coletados) |

**Conclusão:** em recursos brutos cabe com folga (≈150 MB de 3,6 GB disponíveis, ~4% da RAM livre). O risco **não é capacidade**, é **contenção de CPU**:
a máquina já opera a ~1,85 de carga em 2 vCPU por causa do Ollama; um ciclo de sombra adiciona rajadas de 0,8 s e poderia atrasar tarefas sensíveis a latência. Mitigação
no plano (`PLANO_SOMBRA.md`): `nice 19`, `--cpus 0.25`, `--memory 256m`, agendamento fora dos minutos de coleta e **parada automática** se a carga 5-min > 1,9 ou a RAM disponível < 1,5 GB.

Observação de prazo: a VPS expira em 14/01/2027 13:24 UTC sem renovação automática; um piloto de 14 dias iniciado depois de 31/12/2026 cruzaria essa data. Renovar é decisão do fundador (não será feita por mim).
