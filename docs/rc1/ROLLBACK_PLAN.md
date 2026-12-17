# Plano de atualização e rollback (RC 1.0)

> **Nada da RC 1.0 foi publicado na produção.** A produção segue no commit 82f58e3, com a imagem `91ac394c`. Qualquer troca só acontece **depois do teste oficial (após 15/01/2027) e com autorização do dono.**

## 1. Pontos de retorno já preservados (17/12/2026)
| Item | Onde | Verificação |
|---|---|---|
| Imagem atual da produção (82f58e3) | `/var/lib/palacio-24k/rollback/imagem-producao-82f58e3-91ac394c.tar.gz` | `SHA256SUMS` na mesma pasta; gzip testado |
| Imagem de reserva anterior | `.../imagem-reserva-53dc40a.tar.gz` | idem |
| Imagem atual do frontend | `.../imagem-frontend-atual.tar.gz` | idem |
| Banco | dumps em `/opt/palacio-quant-ai/backups` | restauração provada em 17/12 (`/var/lib/palacio-24k/backup`) |
| Configuração | `.env` (600) e `.env.bak-fase23` | não versionados (contêm segredos) |
| Código | git: `main` e o commit 82f58e3 | — |

Motivo da cópia em arquivo: um `docker image prune -af` diário no cron pode apagar imagens que nenhum contêiner esteja usando, como a de reserva.

## 2. Procedimento de atualização (quando autorizado)
1. **Antes:** teste oficial encerrado e avaliado; sombra do núcleo com 0 defeitos de `implementacao`; autorização escrita do dono; janela entre reuniões (minuto :20 a :40).
2. **Merge** da branch aprovada na `main`, feito pelo dono, por PR (sem merge automático nem force-push).
3. Suíte completa de testes verde (referência: 243 aprovados e 17 pulados em 17/12).
4. `docker compose exec -T backup sh /backup.sh once` (backup novo e conferido).
5. `docker tag palacio-quant-ai:latest palacio-quant-ai:antes-rc1` e salvar o `.tar.gz` como na seção 1.
6. `git pull` em `/opt/palacio-quant-ai`, depois `docker compose ... build`, depois `docker compose ... up -d api worker telegram`.
7. **Verificar:** `/health` com 200; reunião da hora seguinte gravada; `python -m palacio healthcheck`; reconciliação sem divergência; Central abre; supervisão sem alerta novo em 15 minutos.
8. Acompanhar por 24 h. Registrar o horário da troca no `ACOMPANHAMENTO.md` (o reinício cai entre reuniões).

## 3. Gatilhos de rollback
Volta ao estado anterior se acontecer qualquer um destes:
- falha de integridade;
- divergência contábil;
- ordem duplicada;
- erro de ciclo em 2 horas seguidas;
- API fora do ar por mais de 10 minutos;
- comportamento de risco diferente do esperado.

## 4. Rollback (do mais rápido para o mais completo)
| Nível | Quando | Comandos (na VPS, em `/opt/palacio-quant-ai`) | Tempo estimado |
|---|---|---|---|
| 0. Parar entradas | Qualquer dúvida | `docker compose exec worker python -m palacio halt` | segundos |
| 1. Imagem anterior | O código novo falhou | `docker tag palacio-quant-ai:antes-rc1 palacio-quant-ai:latest`, depois `docker compose up -d api worker telegram` | ~2 min |
| 1b. Imagem do arquivo | A tag sumiu | `gunzip -c /var/lib/palacio-24k/rollback/imagem-producao-82f58e3-91ac394c.tar.gz \| docker load`, depois `docker tag <id> palacio-quant-ai:latest`, depois `up -d` | ~5 min |
| 2. Código | Arquivos de configuração mudaram | `git checkout 82f58e3 -- infra docker-compose.yml config`, depois `up -d` | ~5 min |
| 3. Dados | Banco corrompido | `sh infra/restore.sh backups/<dump anterior à troca>` (substitui os dados; com autorização) | ~5 min |
| 4. Frontend | Só o painel falhou | carregar `imagem-frontend-atual.tar.gz` e `docker compose up -d frontend` | ~3 min |

Depois de qualquer rollback: `python -m palacio healthcheck`, conferir a reconciliação, conferir a supervisão e registrar o incidente.

## 5. Componentes da Fase 24-K (fora da produção)
Cada um é desligado sem afetar a produção nem os dados.
- Sombra do núcleo: `systemctl disable --now palacio-sombra-nucleo.timer palacio-comparar-nucleo.timer`
- Supervisão: `systemctl disable --now palacio-supervisao.timer` (o `alertas.sh` continua gravando no log)
- Teste de restauração: `systemctl disable --now palacio-teste-restauracao.timer`
- Os dados ficam em `/var/lib/palacio-24k` (não apagar sem autorização).
