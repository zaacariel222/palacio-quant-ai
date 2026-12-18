# Validação em Linux — Fase 24-R, Missão 1

**Como foi medido.** Esta máquina não tem Docker, WSL nem `gh`. Por isso o Linux foi alcançado pelo GitHub Actions do repositório público
(runner `ubuntu-latest`, minutos gratuitos), com um workflow novo, só de testes: `.github/workflows/validacao-24r.yml`
(dispara só em push da branch `claude/fase-24r-validacao`; `permissions: contents: read`; sem segredos, sem deploy, sem publicação).
Os resultados foram lidos pela API pública do GitHub (anotações do run), não de memória.

## 1. Suíte completa em Linux — MEDIDO

| Item | Resultado |
|---|---|
| Plataforma | Linux 7.0 azure x86_64, glibc 2.43, Python 3.12.16 |
| Serviços | **PostgreSQL 17 (alpine) e Redis 7 (alpine)**, os mesmos do CI do projeto |
| Resultado | **748 passed, 0 skipped, 0 failed** em 158,8 s |
| Commit final da 24-R (748 + 6 testes novos) | **754 passed, 0 skipped, 0 failed** em 168 s (run 50217838895; contêiner 16/16 de novo) |
| Windows (24-Q, local) | 748 passed, 0 skipped, 0 failed, ~8 min (PostgreSQL 16.2 e Redis 5.0.14 descartáveis) |
| Critério | inalterado: nenhum teste removido, pulado ou enfraquecido; o workflow falha se aparecer qualquer "skipped" |

A distribuição por módulo (44 módulos) é idêntica à do Windows. A paridade 748 = 748 mostra que não há teste dependente de plataforma que passe
só em um dos sistemas. A versão 17/7 dos serviços é a do CI oficial; a 16.2/5.0 local era só um substituto, e ambas passam.

## 2. O que só o Linux podia provar (código que nunca tinha rodado)

Estes caminhos existiam no código desde 24-O/24-P, mas só o ramo Windows tinha sido executado:

* **Trava de escritor único por `fcntl.flock`** (`homologacao/trava.py`) — executada pela suíte (testes de 24-P/24-Q de dois processos): passou.
* **Limites por `resource.setrlimit`** (`autonomo/limites.py`: AS, CPU, FSIZE, NPROC) — executados pelos testes de sandbox: passaram.
* **Contêiner descartável** — ver §3.

## 3. Contêiner descartável — MEDIDO em Docker real (runner Linux)

Defeito encontrado e corrigido: a imagem padrão anterior (`python:3.12-slim`) **não tem pytest**, então o teste em contêiner nunca teria funcionado.
Agora há `infra/sandbox/Dockerfile` (imagem construída uma única vez, com rede; depois só `--network none --pull never`) e
`conteiner.argv_restrito()` concentra as travas. Cada restrição foi provada por uma sonda que **tenta violá-la**; 16/16 passaram:

| Sonda | Resultado observado no Linux |
|---|---|
| executa Python | ok |
| usuário sem privilégio | `UID 65534` |
| rede bloqueada | `socket.connect` falhou (`OSError`) |
| raiz somente leitura | escrita em `/etc` negada (errno 30) |
| `/tmp` e `/work` graváveis | ok |
| sem capacidades | `CapEff = 0000000000000000` |
| sem novos privilégios | `NoNewPrivs = 1` |
| ambiente do hospedeiro não vaza | variável do runner ausente no contêiner |
| só uma montagem do hospedeiro | `/home/runner` e `docker.sock` invisíveis |
| memória 256 MB | alocação de 600 MB → processo morto (saída 137, OOM-kill) |
| limite de processos | fork parou em 63 filhos (limite 64) |
| limite de CPU 0,5 | razão CPU/relógio = 0,51 |
| pytest dentro do contêiner | teste bom passa (saída 0); teste ruim falha (saída 1) |
| `conteiner.testes()` real | detecta a falha (saída 1) |

## 4. Diferenças Windows × Linux investigadas

* Nenhum teste divergiu. O tempo caiu de ~8 min para 2 min 39 s (disco e SQLite mais rápidos no runner; PostgreSQL local sem o overhead do `pgserver`).
* No Windows o Job Object e o `msvcrt.locking` foram usados; no Linux, `setrlimit` e `flock`. Ambos agora têm execução comprovada.
* O Docker no Windows desta máquina continua **inexistente**; a validação do contêiner depende do runner. Não foi instalado nada no computador do fundador nem na VPS.

## 5. Limites desta validação (NÃO VERIFICADO)

* O runner é uma VM efêmera de 4 vCPU; **não é a VPS** (2 vCPU, 8 GB, Ubuntu 24.04, kernel 6.8). Comportamento sob a mesma carga da VPS não foi medido aqui (ver `CAPACIDADE_VPS.md`).
* cgroup v2 do runner ≠ necessariamente o da VPS; os limites foram provados no runner.
* A suíte roda com SQLite e PostgreSQL de teste; **nada foi executado contra o banco de produção**.
