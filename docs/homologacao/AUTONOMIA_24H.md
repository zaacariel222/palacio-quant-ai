# Autonomia 24 horas: testes de resistência ACELERADOS (Missão 2)

Branch `claude/hml-autonomia-simulada`. Somente simulação: relógio simulado, corretora falsa, sem rede, sem chamada paga de IA, sem credenciais.
Código novo: `src/palacio/resiliencia/soak.py`. Testes: `tests/test_soak_autonomia.py`. Nada congelado foi alterado.

## ATENÇÃO: tempo simulado NÃO é tempo real
Cada "janela" abaixo avança um relógio falso (passo de 60 s simulados). Isso prova que a LÓGICA reage corretamente aos cenários injetados com semente fixa (24).
NÃO prova: vazamento real de memória, deriva de relógio, disco cheio, rede instável, Docker real, falha real da corretora/Binance, nem disponibilidade de 24 h reais.
Tudo isso segue **NÃO VERIFICADO** até haver execução real na VPS/CI.

## 1. Inventário: o que já existia (não duplicado) e o que faltava

| Mecanismo | Já existia (testado antes) | Faltava, agora em `soak.py` |
|---|---|---|
| Processo travado | `resiliencia/monitor.Central` (execução > timeout = DEGRADED), `supervisor_independente`, `vigia_trabalhador` (trabalhador inteiro) | vigia POR AGENTE ligado a reinício controlado |
| Heartbeat | `store.beat`, `supervisor_independente` (monitor mudo) | uso no soak (perda de heartbeat -> alerta escalonado) |
| Recuperação de agente | `autonomo/autorrecuperacao`, `resiliencia/recuperacao` (retentativas, Disjuntor, Checkpoint, Idempotencia) | reutilizados |
| Reinício controlado | `vigia_trabalhador` (3/h, 6/dia, espera 0/60/300 s) só para o trabalhador | `ReinicioControlado` genérico (mesmos limites) para qualquer componente |
| Reconciliação | `exchange/contas_testnet.reconciliar`, `nucleo/execucao.reconciliar`, `docs/finalizacao/AUTONOMIA.md` | cenário fim a fim com corretora que cai no meio da ordem (`CorretoraFalsa`/`ExecutorSeguro`) |
| Memória/CPU | `sombra/recursos.Monitor` (RSS absoluto, só da sombra), sondas do supervisor | `MonitorRecursos` (tendência de crescimento MB/h, CPU sustentada) |
| Banco | só `central.dependencia("banco")` | `MonitorBanco` (OK / LENTO / INDISPONIVEL) |
| Orçamento | `ai/gateway._reserve` (reserva o custo máximo, tetos vindos do servidor/painel) | `GuardaOrcamento` com tetos DUROS US$ 0,50/dia e US$ 5/mês, falha segura |
| Alertas escalonados | `resiliencia/alertas` (agrupa, deduplica); escalonamento 5/30/120 min só para ordem desconhecida | `Escalonador` genérico: INFO imediato, ATENCAO 5 min, CRITICO 30 min, HUMANO 120 min |
| Ciclo infinito | nenhum limite de iterações/tempo por ciclo de agente | `GuardaCiclo` (1000 iterações e 30 s) + `Disjuntor` por agente |

Importante: `GuardaOrcamento` e `GuardaCiclo` são módulos novos e **NÃO estão ligados** ao `Gateway`/pipeline de produção (isso exigiria alterar código congelado). O `Gateway` tem proteção própria equivalente na reserva, mas os tetos dele vêm de configuração, não são fixos em 0,50/5.

## 2. Cenários injetados (determinísticos)
Dia 0 (fixo; os outros dias repetem tipos sorteados com a semente): perda de heartbeat 20 min; ATLAS travado 25 min; AUDITOR (crítico) travado 12 min; MULTIVERSE travado PERMANENTEMENTE; laço infinito em LEVELS por 3 h; vazamento de memória 90 min (6 MB/min); CPU 97 % por 35 min; banco lento (2,5 s) 40 min; banco fora 25 min; três quedas da corretora no meio da ordem ("depois de executar", "processo morre após enviar", "antes de processar"); preço de IA x30 por 2 h; armazenamento do orçamento falhando 45 min.

## 3. Resultados da SIMULAÇÃO (saída real de `python -m palacio.resiliencia.soak`, semente 24)

| Janela | Min. simulados | Seg. reais | Falhas injetadas | Episódios | Invariantes |
|---|---|---|---|---|---|
| 24 h | 1.440 | 0,03 | 14 | 13 | 6/6 OK |
| 7 dias | 10.080 | 0,23 | 28 | 29 | 6/6 OK |
| 30 dias | 43.200 | 1,61 | 82 | 81 | 6/6 OK |
| 30 dias, humano libera ordem ausente em 4 h | 43.200 | 2,59 | 82 | 89 | 6/6 OK |

(Segundos reais variam por máquina; medidos nesta execução.)

Invariantes verificadas ao fim de cada janela (todas OK nas quatro execuções):
1. Nenhuma ordem duplicada: nenhum cid executado, enviado ou recebido mais de uma vez pela corretora falsa.
2. Gasto de IA: maior dia US$ 0,4980 (teto 0,50); maior mês US$ 4,9980 na janela de 30 dias (teto 5,00); 3,486 em 7 dias.
3. Alertas escalonados exatamente nos tempos (atraso 0..60 s) para todos os episódios (13 / 29 / 81 / 89).
4. Toda falha recuperada ou escalada ao humano: 2 episódios seguem abertos ao fim, ambos já em nível HUMANO (MULTIVERSE travado, `ordem-36` ausente na corretora).
5. Nenhum reinício infinito: máximo de reinícios por componente 4 (24 h), 10 (7 d), 31 (30 d, o trabalhador, sempre dentro de 3/h e 6/dia); MULTIVERSE desistiu após 3 reinícios e foi isolado.
6. Nenhum laço sem limite: máximo de 1001 iterações por ciclo (limite 1000) em 26 ciclos excedidos na janela de 30 dias.

Contadores da janela de 24 h: 48 ciclos, 6 reinícios de agente, 4 do trabalhador, 6 ciclos excedidos, 2 ordens conciliadas, 1 interrupção de processo, 83 chamadas de IA autorizadas, 13 bloqueadas por orçamento, 4 bloqueadas por falha segura do armazenamento. Disponibilidade mínima observada de agentes (amostra horária): 91,7 % (24 h), 75 % (7 d e 30 d; MULTIVERSE permanece isolado).

Comportamentos que merecem leitura crítica:
- Sem humano, a primeira ordem ausente na corretora (`ordem-36`) bloqueia TODAS as novas ordens até o fim da janela (política conservadora, igual à documentada em `docs/finalizacao/AUTONOMIA.md`): em 30 dias só 34 ordens foram enviadas e 1.396 bloqueadas. É o comportamento correto e seguro, mas significa que, sem o fundador, o sistema não opera após uma ordem de resultado desconhecido nunca vista na corretora. A variante com liberação humana em 4 h mostra o fluxo retomando (1.390 ordens enviadas, 7 conciliações) sem duplicar nada.
- Em 30 dias o teto mensal (US$ 5) é atingido por volta do 10º dia simulado; depois disso `ia_bloqueadas = 2043` e os agentes de IA operariam em modo de regras. É o efeito esperado do teto, não defeito.
- A memória do trabalhador é reiniciada até 31 vezes em 30 dias: o modelo de vazamento injeta crescimento fixo e depois da falha o RSS simulado só volta ao normal no reinício. É modelo, não medição.

## 4. Testes
`tests/test_soak_autonomia.py`: 19 testes (orçamento, falha segura, laço, recursos, banco, escalonamento, backoff e limite, ordem desconhecida nunca reenviada, processo que morre no envio, janelas 24 h/7 d/30 d, determinismo, e um teste que fabrica defeitos para provar que os invariantes não são vacuosos). Resultado: ver seção 6.

## 5. O que NÃO foi feito / falhas e lacunas
- Nenhuma falha de invariante apareceu. Durante o desenvolvimento houve um erro MEU no cenário (a corretora "caía" antes de executar a ordem do tipo "depois"), detectado porque nenhuma conciliação ocorria; corrigido antes dos resultados acima.
- Sem integração com o pipeline real: `GuardaOrcamento`, `GuardaCiclo`, `MonitorRecursos`, `MonitorBanco`, `Escalonador` e `ReinicioControlado` são lógica testada em isolamento, não instalada no `cycle.py`/`Gateway`/VPS.
- Mês = 30 dias simulados (não calendário real). O armazenamento do orçamento é em memória (persistência/atomicidade real não testada aqui).
- Alertas vão para uma lista (fake); o canal Telegram real não foi exercido.
- Tempo simulado nunca substitui as 24 h reais (ver aviso no topo).

## 6. O que ainda depende do fundador
- Renovar a VPS (expira 14/01/2027; sem renovação o sistema para).
- Guardar o `.env` fora da VPS (cópia segura; perda = perda de acesso).
- Contratar/autorizar um monitor externo (heartbeat de fora da VPS; sem ele, se a VPS cair inteira ninguém é avisado).
- Configurar/ativar o Telegram (token e chat) e decidir quem recebe o nível HUMANO.
- Decidir (com 2FA) o destino de ordens de resultado desconhecido que a corretora nunca mostra.
- Autorizar uma execução real de 24 h na VPS/CI, com acompanhamento, para fechar os itens NÃO VERIFICADOS.
- Autorizar a integração dos novos guardas no código de produção (exige alterar código congelado e novo ciclo de testes).

## 7. Resultado dos testes (retrato do commit do soak; a contagem final da branch está no relatório da missão noturna)
- `tests/test_soak_autonomia.py`: 19 passed (2,75 s).
- Suíte completa (`pytest tests -p no:cacheprovider -W ignore -q`): **1300 passed, 19 skipped, 0 failed** em 939,99 s (15 min 39 s), incluindo os 19 novos.
- CI remoto: não conferido por este agente (ver relato do commit/push).
