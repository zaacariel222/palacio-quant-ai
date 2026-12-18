# Plano de validação em modo sombra da v4 — Fase 24-R, Missão 6

**Status: PLANO. Nada foi instalado na VPS. A execução exige nova autorização expressa do fundador.**

## Objetivo
Rodar a v4 (agentes endurecidos 24-Q + otimização 24-R) por **no mínimo 14 dias corridos** com dados reais correntes, *ao lado* da produção, apenas **observando**: comparar o que a v4 decidiria
com o que a produção decidiu, medir recusas por dado ruim, tempo por ciclo e estabilidade. A sombra não decide nada.

> **Honestidade sobre o estado:** a tabela abaixo descreve o que **será** imposto. Os mecanismos novos (modo `sombra` que recusa partir com variável de corretora,
> parada automática por carga/RAM/disco, relatório diário) **ainda não existem em código** e precisam ser implementados e testados antes do dia 1. Já existem e foram
> provados: contêiner restrito (Linux, 16 sondas), arquivo `PARAR`, supervisor independente, broker simulado, guarda de reserva.

## Garantias e como cada uma é imposta (por construção, não por promessa)

| Garantia | Mecanismo | Verificação |
|---|---|---|
| Isolamento integral | contêiner próprio, rede própria **sem rota** para api/worker/postgres/redis; só leitura dos dados de mercado por arquivo exportado (volume `:ro`) | `docker network inspect` sem pares; teste de conexão a postgres deve falhar |
| Nenhuma ordem financeira | a imagem **não contém** o adaptador da corretora nem chaves; broker = `SimulatedBroker` em memória própria; `PALACIO_MODO=sombra` falha na partida se encontrar variável de corretora | teste: variável de chave presente ⇒ recusa iniciar |
| Carteiras oficiais intactas | nenhum volume de contas montado; banco da sombra em volume novo | `docker inspect` lista só 2 montagens: dados `:ro` e saída própria |
| Sem interferir nos testes congelados | sem escrita em `/opt/palacio-*`; parâmetros V3 não são lidos nem escritos | `sha256` dos arquivos de configuração antes/depois (idênticos) |
| Sem consumo adicional de API | sem chaves de IA no ambiente, `Gateway` com rede desligada; **rede `none`** em tempo de execução | zero linhas novas em `ai_calls` do banco oficial |
| Limites de recursos | `--cpus 0.25 --memory 256m --memory-swap 256m --pids-limit 64`, `nice 19`, `--read-only`, `--cap-drop ALL` (as mesmas travas provadas no Linux, `VALIDACAO_LINUX.md` §3) | `docker stats` coletado a cada hora |
| Procedimento de desligamento | (1) arquivo `PARAR` na pasta de saída (a v4 já respeita; ciclo encerra limpo); (2) `docker stop` do único contêiner; (3) `docker rm` + remoção do volume de saída | testado em 24-P/24-Q com `Parada`; ensaio de 3 etapas antes do dia 1 |
| Parada automática | o próprio supervisor da sombra para se carga 5-min > 1,9, RAM disponível < 1,5 GB, disco livre < 10 GB ou 3 ciclos seguidos > 5 s | testes de `supervisor_independente` (24-Q) |
| Reversibilidade | a sombra é um contêiner + um volume: remover ambos devolve a VPS ao estado anterior; nenhum arquivo do host alterado | `docker ps -a` e `df` antes/depois |
| Preservação dos dados reservados | a sombra **só observa dados correntes** e grava em volume próprio; análise estatística só depois do encerramento (15/01/2027), com `GuardaReserva` e pré-registro (`protocolo.py`) | hash dos critérios registrado antes do dia 1 |

## Cronograma (14 dias)

| Dia | Atividade |
|---|---|
| −2 a 0 | autorização do fundador; ensaio de desligamento em local descartável; registro de hashes (config oficial, critérios) |
| 1 | partida; verificação de que `docker network`, montagens e `ai_calls` correspondem à tabela acima |
| 1–14 | 1 ciclo/hora/ativo; relatório automático diário (somente leitura): ciclos, recusas, divergências da produção, p95 de tempo, RAM/CPU |
| 7 | revisão intermediária; critério de aborto verificado (abaixo) |
| 14 | parada limpa; exportação do volume; remoção; relatório final |

## Critérios de aborto (qualquer um encerra imediatamente)
* qualquer escrita fora do volume da sombra ou qualquer conexão de rede detectada;
* carga 5-min da VPS > 1,9 por 10 min seguidos atribuída à sombra, ou RAM disponível < 1,5 GB;
* qualquer divergência nos hashes de configuração oficial;
* qualquer ordem registrada pela sombra em qualquer corretora (deveria ser impossível).

## O que o piloto **pode** provar e o que **não** pode
* Pode: estabilidade operacional da v4 em dados reais correntes, taxa de recusas indevidas, tempo por ciclo, ausência de impacto na produção.
* **Não pode**: lucratividade. Em 14 dias a produção faz ~20 operações; é amostra pequena demais (ver `RELATORIO_24R.md`, Missão 7).

## Pendências para autorizar (decisão do fundador)
1. Data de início (a VPS expira em 14/01/2027; 14 dias a partir de 17/12 terminam em 31/12/2026).
2. Aprovar a exportação somente-leitura de candles recentes para o volume da sombra (ou mandar a sombra consumir o mesmo feed, o que exige acesso de rede — **não recomendado**).
3. Quem executa a parada e o relatório diário.
