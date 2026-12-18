# Missão 2 — Integridade e capacidade da VPS (somente leitura)

Método: SSH com chave dedicada, somente consultas de leitura, `nice 19`, `timeout`, `statement_timeout` de 5 s no PostgreSQL. Nenhum serviço reiniciado, nada instalado, nenhuma escrita. Amostras de 18/12/2026 ~03:15–04:30 UTC. **MEDIDO** = observado; **ESTIMADO** = derivado por aritmética; **NÃO VERIFICADO** = não observado.
Hostname/IP e identificadores da conta não constam por regra.

## Medido
| Área | Observação |
|---|---|
| CPU/RAM | 2 vCPU; 7.940 MB de RAM (≈ 3,6 GB disponíveis); swap 2 GB com 176 MB em uso; carga 0,13 (mas 1,85 numa amostra anterior, durante a Ollama) |
| Pressão (PSI) | CPU some avg300 ≈ 1,8%; memória 0; E/S 0. Sem OOM; nenhum contêiner reiniciado |
| Disco | 17 de 96 GB usados; 1% dos inodes; maior volume 1,8 GB (provavelmente o modelo da Ollama) |
| Contêineres | 15 no ar, 9 com healthcheck saudável |
| PostgreSQL | banco 21 MB; cache hit 100%; 0 deadlocks; 0 esperas de lock; 4 conexões (3 ociosas + 1 ativa) de 50; shared_buffers 480 MB, work_mem 4 MB, `fsync` e `synchronous_commit` ligados |
| Tabelas | `events` 11.786 linhas / 8,5 MB (≈ 3.250 linhas e ≈ 2,3 MB por dia); `audit` 500 linhas; `memory` 3.642 |
| Índices | `events_event_id_key` (928 kB) e `source_checks_at` sem uso medido; varreduras sequenciais em `state` (1,27 M, 20 linhas: baratas) |
| Erros | 5.435 em 24 h, **5.424 (99,8%) da duplicata de `oportunidades`** (Missão 1); restante: 3× coluna inexistente e 2 relações ausentes em consultas isoladas |
| Redis | 7.4.12; 1,12 MB de 64 MB; 8 clientes; 0 evicções; latência ≈ 0,2 ms; sem AOF |
| Ollama (qwen2.5:3b) | 108 requisições em 24 h; 4,34 h de serviço = **18% de ocupação**; mediana 130 s, máx. 245 s; em rajadas (10–21 min/h em 17 horas); chamador é um contêiner interno (não investigado). Em amostra anterior: 100% de 1 núcleo e 2,3/3 GiB (limite 1,2 CPU / 3 GiB) |
| Serviços | telegram 25 erros (conexão reiniciada/timeouts, com retentativa); worker 19 (fontes de blockchain ×15, stream Binance ×2, CoinDesk 429 ×2) |

## Estimado (aritmética, não medição)
* Crescimento de `events` ≈ 2,3 MB/dia ⇒ ≈ 70 MB/mês: irrelevante frente a 79 GB livres. Sem crescimento relevante do banco total (21 MB) até o fim do teste de 30 dias (≈ +70 MB).
* Folga de CPU: o gargalo medido é a **Ollama** (1,2 CPU de 2). Com ocupação de 18% em média e rajadas de até 21 min/h, um agente local adicional rodando em paralelo dobraria a fila, não a média — **mas isso não foi testado** (proibido carregar a VPS).

## Capacidade para operação contínua e agentes simultâneos
* **Operação contínua do pipeline v4 + sombra (sem IA):** o laboratório mediu ≈ 0,4 s por ciclo e ≈ 255 MB de RSS por processo Python; com 2 vCPU e 3,6 GB disponíveis há folga de ordem de grandeza **para o processo sombra** (ESTIMADO; não executado na VPS).
* **Agentes de IA simultâneos:** a capacidade real é limitada pela **Ollama local (um modelo 3B, ≈ 130 s por resposta mediana)**: ≈ 28 respostas/hora no limite teórico de uma fila serial; o conselho de 4 agentes em série (ver M4) levaria ≈ 9 min por reunião ⇒ cabe 1 reunião por hora com folga, **48 reuniões/dia só seriam possíveis com IA paga ou paralelismo que a CPU não comporta** (ESTIMADO, não testado). Não confundir: o número de 108 requisições/24 h é MEDIDO; o limite de 28/h é derivado.
* **NÃO VERIFICADO:** latência de rede até a Binance, IOPS do disco sob carga, comportamento sob falha real de disco, desempenho com a sombra e a Ollama ao mesmo tempo.

## Riscos identificados
1. Erro de duplicata consumindo a sequência (Missão 1) — inofensivo no horizonte do teste.
2. A Ollama usa 1,2 CPU em rajadas; qualquer carga extra concorrente (sombra, benchmarks) deve ser barrada pelo monitor (`carga_max` 1,9 do modo sombra).
3. VPS expira em 14/01/2027 sem renovação automática — antes da avaliação de 15/01/2027. **Decisão do fundador** (não renovar/contratar por mim).
