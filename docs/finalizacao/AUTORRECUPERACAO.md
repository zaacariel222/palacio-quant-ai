# Autorrecuperação: o que funciona de verdade (19/12/2026, somente simulação)

Base: commit instalado `82f58e3` e leitura da VPS (contêineres, timers, cron, imagem, banco), sem alterar nada.
Linhas citadas como `82f58e3:arquivo:linha` são do código instalado.

**Resumo:** os pacotes das fases 24-M/N/O (`resiliencia`, `autonomo`, `homologacao`, `mega_brain`) **não estão na
imagem instalada** (listagem de `palacio/` no contêiner do trabalhador). A "autorrecuperação" desenvolvida naquelas
fases não age em produção. O que recupera a produção hoje é Docker, a concessão no banco e tratamento de erro simples.

## 1. Implementado e em produção

"Em produção" = instalado e ativo. A coluna "prova" diz se o caminho de recuperação já foi exercitado.

| Capacidade | Evidência (`82f58e3`) | Prova |
|---|---|---|
| Reinício do contêiner cujo processo termina; Docker sobe no boot | `docker-compose.yml:7` (`unless-stopped`); 15 contêineres com essa política; `docker.service` habilitado | configurado; contagem de reinícios 0. Só o trabalhador de pesquisa tem ensaio de queda (CI, `teste_compose.sh`) |
| Escritor único com concessão de 30 s que expira sozinha | `src/palacio/db.py:126-129`, `service.py:145-175` | teste local com processo morto (§5) |
| Recarga da carteira e limpeza de agente "travado em trabalho" ao assumir | `service.py:151-152`, `events.py:196` | idem |
| Ordem simulada não se repete após queda | `simulation/broker.py:157`, `store.py:145` | idem |
| Transação inteira ou nada; reconexão ao banco (só leitura é repetida) | `db.py:40`, `db.py:67` | idem |
| Falha de um ativo não derruba o ciclo; espera dobra até 900 s | `service.py:355`, `service.py:450` | testes `test_resilience.py` |
| Agente lento é abandonado no prazo | `orchestrator/pipeline.py:126-132` | testes |
| IA paga pausa 6 h após 3 falhas seguidas; tetos de gasto bloqueiam | `ai/gateway.py:191-205`, `:311` | testes |
| Websocket reconecta; Redis volta a ser escutado | `data/stream.py:93`, `events.py:290` | Redis: §5 |
| Reconciliação periódica da Testnet e consulta da ordem pelo identificador | `exchange/contas_testnet.py:536`, `:475-483` | ativa (batimento `testnet` atual). O bloqueio/alerta novo (`protecao_falhando`) **não** está instalado |
| Cópias diárias com repetição em 5 min se falhar; restauração semanal do dump | `infra/backup.sh`; `palacio-teste-restauracao.timer` | última execução 17/12, cadeia de auditoria íntegra |
| Detecção e aviso (não corrige): healthchecks, `alertas.sh`, supervisão por Telegram (só na VPS, fora do commit) | `service.py` batimentos, `__main__.py:34`, `infra/alertas.sh` | timers ativos; teste de Telegram em 17/12 |

**Três lacunas reais em produção:**

1. **Trabalhador travado: coberto só em parte** (correção de 20/12; a versão anterior deste texto estava errada). O
   próprio processo se encerra após 900 s sem avanço do ciclo principal (`__main__.py`, `HUNG_AFTER`) e o Docker o
   recria. Faltam: vigiar a thread do stop-loss e limitar a quantidade de reinícios (feito na branch, §7).
2. **Vigia da pesquisa não avisa ninguém:** `PALACIO_ALERTA_WEBHOOK` está vazio em `deploy-vigia-1`; só grava
   `alertas.jsonl`. Da mesma forma, falta `/root/palacio-alertas.env` para o `alertas.sh` (a supervisão repassa).
3. **Nada vigia de fora** (ver `MONITORAMENTO.md`).

Também: com o banco fora, o trabalhador que ainda espera a concessão (ou que perde o banco fora do laço) **encerra**
com erro e depende do reinício do Docker. Funciona, mas é reinício por queda, sem espera progressiva própria.

## 2. Só em laboratório (código real e testado, não instalado)

| Capacidade | Onde |
|---|---|
| Central de saúde dos 24 agentes (8 estados) | `resiliencia/monitor.py` (a produção tem o estado mais simples de `events.py`) |
| Retentativa limitada, disjuntor, checkpoint com SHA-256, idempotência por chave | `resiliencia/recuperacao.py`; só `sombra/motor.py` usa o `Checkpoint` |
| Contratos de entrada/saída e SENTINEL blindado | `resiliencia/contratos.py` (7 defeitos corrigidos só aqui, segundo `fase-24n/RESILIENCIA.md`) |
| ORACLE/PULSE degradados sem fabricar análise | `resiliencia/oracle_blindado.py` |
| Supervisor independente (travado, mudo, disco, memória, backup) | `resiliencia/supervisor_independente.py`: sondas injetadas; nenhum processo o executa |
| Memória de incidentes, níveis de autorização, parada com assinatura humana | `autonomo/incidentes.py`, `niveis.py`, `parada.py` |
| Sandbox de processo, revisor por regras, contêiner restrito | `autonomo/sandbox.py`, `revisor.py`, `conteiner.py` (contêiner exercitado no CI da 24-R) |

## 3. Simulado (a lógica decide, mas a ação ou o mundo são fictícios)

| Capacidade | Por quê |
|---|---|
| Central de autorrecuperação (`autonomo/autorrecuperacao.py:79`) | os procedimentos `reconectar_dependencia`, `reexecutar_ciclo`, `restaurar_checkpoint` são funções injetadas. Em `homologacao/ambiente.py:191-192` a "reconexão" é uma função vazia. **Não existe procedimento ligado a serviço real** |
| "32 de 32 recuperados, 100%" (24-O) | mede a decisão com ações escritas para funcionar; o próprio `SELF_HEALING.md` avisa |
| 24 h / 7 d / 30 d com falhas e recuperação (24-N) | `laboratorio_falhas.py`, relógio e falhas sintéticos |
| Alertas e relatório diário da 24-N | transporte simulado; nada é enviado |
| Engenheiro que escreve a correção (`autonomo/engenheiro.py:33`) | gerador é uma interface; não há IA ligada |

## 4. Inexistente

* Reinício automático de contêiner `unhealthy` (travado).
* Ação corretiva automática em produção (a supervisão declara que não executa nenhuma).
* Vigia externo instalado; backup externo instalado.
* Segundo servidor ou troca automática; reconstrução automática após perder a VPS.
* Restauração automática do banco em caso de corrupção.
* Aplicação automática de correção de código (exigida aprovação humana por desenho).
* Sonda ativa para os agentes sob demanda.

## 5. Testes em ambiente descartável: `tests/test_recuperacao_ambiente.py`

| Cenário | Resultado |
|---|---|
| Processo do trabalhador morto com reunião em andamento, e recriado (SQLite e PostgreSQL) | ninguém escreve enquanto ele vive; a concessão expira; ATLAS deixa de "trabalhando"; o candle não é refeito; auditoria íntegra |
| Morto logo após executar uma ordem simulada | 1 execução; reenvio recusado como duplicado; caixa confere |
| Morto dentro de uma transação | nada pela metade; o banco continua gravável |
| PostgreSQL inacessível e de volta (repassador TCP) | operações falham; `run_forever` sai; escrita recusada não reaparece; volta sem recriar o serviço |
| Redis inacessível e de volta | publicar não quebra; o ouvinte reassina sozinho |
| Batimento parado | trabalhador marcado `down` |

Não cobrem: Docker/systemd reais, reinício da VPS, disco cheio, corrupção de arquivo do banco, Testnet. Os testes com
PostgreSQL e Redis usam `PALACIO_TEST_DATABASE_URL`/`PALACIO_TEST_REDIS_URL`, definidos no CI.

## 6. O que a branch experimental acrescenta (não instalado)

* **Vigia do trabalhador** (`vigia_trabalhador.py`): ciclo principal (900 s) e thread do stop-loss (300 s); no máximo 3
  reinícios por hora (esperas 0, 60 e 300 s) e 6 por dia; depois disso não reinicia, bloqueia compras e pede uma pessoa.
  Ao assumir, concilia antes de operar. Nenhuma ordem é reenviada pelo vigia.
* **Central de autorrecuperação** (`autonomo/operacional.py`): continua experimental e **fora do trabalhador oficial**.
  Só age se ele for iniciado por `python -m palacio.autonomo.operacional`; o serviço oficial não a importa.

## 7. Classificação das falhas (branch experimental)

"Testado" = há teste automatizado com mundo falso ou descartável. Nada disto foi provado em produção.

| Falha | Resolve sozinho | Precisa de uma pessoa | Testado |
|---|---|---|---|
| Processo morre | Docker recria; concessão expira; ordem em voo é conciliada | resultado que a corretora não mostra | sim |
| Processo vivo sem progresso | reinício com limite | acima de 3/hora ou 6/dia | sim (sem Docker real) |
| Banco fora | reconecta; escrita nunca é repetida às cegas | se não voltar; corrupção | sim; corrupção **não** |
| Rede / fluxo de preços | websocket reconecta; fluxo recriado | queda longa | sim |
| Redis | ouvinte reassina | — | sim |
| API da corretora fora ou atrasada | consulta de novo; compra e venda esperam o histórico | liberar ordem desconhecida (2FA e risco declarado) | sim |
| API de IA | pausa após 3 falhas; regras seguem | saldo ou chave | sim |
| Memória ≥ 90% | nada (vira incidente); o contêiner morto é recriado | investigar | só a detecção |
| Disco ≥ 90% | nada (vira incidente) | liberar espaço | só a detecção; disco cheio real **não** |
| Agente com erro | um ciclo novo é pedido (não refaz decisão do candle) | erro que persiste | sim |
| Orçamento de IA esgotado | nada: bloqueia a IA paga até o período virar | aumentar cota (só o dono) | sim |
| Backup atrasado ou VPS fora | nada | tudo; depende do vigia externo, **não instalado** | não |
