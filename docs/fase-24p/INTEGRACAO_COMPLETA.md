# Integração experimental completa (24-M + 24-N + 24-O) — Fase 24-P (Missões 2 e 5)

**Onde:** pacote `src/palacio/homologacao/` (experimental; nada em `src/palacio` oficial o importa — teste de isolamento). **Como roda:** pasta temporária descartável, relógio injetado, provedor de IA **simulado**, Telegram **simulado** (uma lista em memória), corretora **simulada**. Não conecta a produção, à VPS nem à rede.
Testes: `tests/test_fase24p_integracao.py` (+ `test_fase24p_recuperacao.py`, `test_fase24p_agentes.py`).

## O que está de fato ligado num único ciclo (`Ambiente.ciclo`)
| Peça | Ligação real no ciclo | Evidência |
|---|---|---|
| Orquestrador oficial (`Pipeline`, 8 etapas, 24 agentes) | executa o código oficial com `PipelineHomologacao` (só troca como cada agente é chamado) | ciclo gera 24 relatórios, compra preenchida, auditoria íntegra |
| Agentes v3 (v1 + robustos 24-M + SENTINEL blindado 24-N + `flow_v2`) | despachados no lugar dos de produção | SENTINEL bloqueia o ciclo completo em 13 cenários de dado ruim (a produção compra em 2) |
| ORACLE otimizado + blindado (24-M/24-N) | lote por notícia nova alimenta o relatório que o SUPERVISOR lê | payload do SUPERVISOR validado; 1 chamada atende 2 ativos |
| Monitor central e saúde (24-N) | `Central.fim` por agente, estados, alertas | painel SAUDAVEL no ciclo normal |
| Alertas (24-N) | emitir + liberar por ciclo; deduplicação; Telegram **simulado** | 3 ciclos que não iniciam → 3 alertas, 0 ordens |
| Idempotência + marca-d'água + conciliação pelo banco | `ciclo()` | `RECUPERACAO.md` |
| Checkpoint atômico | `estado.json` (+ `.bak`) | perda/truncamento tolerados |
| Memória experimental (Mega Brain) | ata do conselho em **sombra** + previsão, cadeia de hashes | memória íntegra após quedas |
| Memória de incidentes | alimentada pela autorrecuperação | bancos íntegros após kill |
| Autorrecuperação (24-O) | `tratar` por sintoma, sonda gratuita, escalonamento | `sondas_gratuitas`, 0 chamadas pagas extras |
| Fila do engenheiro (24-O) | causa desconhecida → fila **sanitizada**; nada é alterado | teste `fila_do_engenheiro` |
| Orçamento (diário/mensal) | OracleBlindado e `OrcamentoMensal`; mensal sobrevive a reinício | testes de virada de dia e reinício |
| Supervisor independente (24-N) | `supervisor_independente()` lê monitor, batimento e ciclos | detecta ciclos perdidos e monitor mudo |
| Parada de emergência | arquivo `PARAR` | ciclo `parado`, nenhuma ordem |

## Isolados (não ligados ao ciclo; só código + testes próprios)
- **Contêiner** (`autonomo/conteiner.py`): só gera o comando; **não executado** (sem Docker aqui).
- **Engenheiro com IA**: gerador **simulado**; nunca houve chamada paga.
- **Supervisor independente em processo separado e monitor externo à VPS**: lógica pronta; implantação depende de autorização.
- **Integração em produção**: **nenhuma**.

## ORACLE e SENTINEL (Missão 5)
- **Lote × por ativo:** o lote devolve um registro por notícia com a lista de ativos; é convertido para o mesmo `AgentReport` do modo individual (teste de esquema idêntico). Uma chamada atende vários ativos; com 2 ativos e as mesmas notícias o gasto é contado **uma** vez.
- **Casos medidos:** virada de dia (orçamento distribuído por hora), reinício (gasto preservado), orçamento esgotado (cai para regras, estado DEGRADADO, **sem** apresentar regras como IA), notícia repetida (sem nova chamada) × nova (chamada), lista vazia, notícia malformada (recusada), 3 formas de resposta inválida (nunca gravadas como análise de IA).
- **Concorrência — defeito real encontrado e corrigido:** com 8 threads e as mesmas notícias, o gasto era contado várias vezes (medido: 3.500 a 5.600 em vez de 700, `verificar_corrida_oracle.py`). Corrigido com trava; agora 700 em 15/15 rodadas.
- **SENTINEL:** `SENTINEL v1` declarava normalidade com dado ruim em 7 de 17 cenários; o SENTINEL blindado, em 0. No ciclo completo, dado inválido → WAIT com `bloqueio_protecao`/`falha_tecnica`, alerta e nenhuma ordem. Notícias, livro, on-chain e macro com defeito são **consultivos por desenho** (não bloqueiam) — decisão de produto, não escondida.

## Estabilidade medida (500 ciclos seguidos, um processo; `RESULTADO_ESTABILIDADE.json`)
Mercado **sintético** (cada ciclo = 1 hora), 176 ciclos com dado ruim injetado em rodízio, falha de API de IA a cada 7ª chamada, queda de `refresh` periódica.
- 471 processados + 29 ignorados (evento antigo); **0 reuniões duplicadas**; auditoria íntegra; **0 compras em ciclo com dado ruim**.
- Tempo por ciclo: média ≈ 0,72 s, p95 ≈ 0,90 s, máx ≈ 1,2 s (CPU desta máquina, sem rede). Memória Python: pico ≈ 17 MB; estado estável (≈ 2 MB) entre o ciclo 100 e o 500.
- Janela de idempotência fixa em 100 chaves; banco de 500 ciclos ≈ 33 MB (≈ 66 KB/ciclo) — **crescimento linear**, precisa de rotina de arquivamento em operação real (não implementada, **não verificado** a longo prazo).
- **Isto não prova 99,9 % de disponibilidade** nem estabilidade em semanas: prova que o código não vaza memória nem duplica em 500 ciclos simulados.

## Recursos computacionais
Ambiente de homologação: 1 processo Python, ~20 MB de RAM, 1 núcleo, ~70 KB de disco por ciclo. Sandbox de teste do engenheiro: limites 768 MB / 120 s de CPU / 16 processos (Job Object no Windows, `rlimit` no Linux — **o caminho Linux não foi executado aqui**). Contêiner (se autorizado): 0,5 CPU, 256 MB, sem rede.
