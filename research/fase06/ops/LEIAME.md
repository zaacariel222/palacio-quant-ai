# Fase 06 — Operação contínua da pesquisa na VPS (Hostinger KVM 4)

Este documento descreve a operação 24 horas por dia, **somente em simulação**.

O que roda:
- o trabalhador de teste prospectivo (`worker.py`);
- a verificação de saúde (`saude.sh`);
- o backup (`backup.sh`).

O trabalhador não envia ordens, não lê credenciais e não altera limites nem estratégias de produção.

## Componentes

| Peça | Função |
|---|---|
| `worker.py` | A cada hora, 2 min depois do fechamento: enfileira a hora, baixa os candles públicos fechados que faltam, atualiza uma carteira de papel por configuração e grava checkpoint e batimento. |
| Fila (`fila` em `prospectivo.sqlite`) | Uma tarefa por hora, idempotente. Uma tarefa com erro fica `erro` e é tentada de novo, até 5 vezes. |
| Persistência | Candles, passos e fila em SQLite (WAL). As carteiras ficam em `checkpoint.json`, gravado de forma atômica (arquivo temporário + rename). |
| Recuperação | O serviço tem `Restart=always`. Ao voltar, relê o checkpoint e processa as horas pendentes da fila. |
| Monitoramento | `heartbeat.json` + `palacio-pesquisa-saude.timer` a cada 10 min. Se o batimento tiver mais de 2 h ou não estiver `ok`, o serviço é reiniciado e a falha fica no journal. |
| Backup | `palacio-pesquisa-backup.timer` diário às 03:15 UTC. Faz cópia consistente do SQLite, `tar.gz` + SHA-256, e retém 14 dias no disco. |
| Backup externo | Só ocorre se o proprietário definir `PALACIO_BACKUP_DESTINO` em `/etc/palacio/backup.env` (por exemplo, um remoto `rclone` para armazenamento próprio). Nenhum serviço é contratado. |
| Memória da pesquisa | `research/fase06/memory.py`, somente acréscimo. |

## Instalação (feita pelo proprietário na VPS; nada foi instalado por mim)

```bash
sudo useradd --system --home /var/lib/palacio-pesquisa palacio
sudo mkdir -p /var/lib/palacio-pesquisa && sudo chown palacio: /var/lib/palacio-pesquisa
sudo apt install -y sqlite3 python3-venv            # rclone só se quiser backup externo
# código em /opt/palacio-quant-ai com venv: python -m venv .venv && .venv/bin/pip install -e .
sudo cp research/fase06/ops/palacio-pesquisa*.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now palacio-pesquisa.service palacio-pesquisa-saude.timer palacio-pesquisa-backup.timer
journalctl -u palacio-pesquisa -f
```

## Configurações acompanhadas

`configs.json` é escrito **por pessoa**, nunca pelos pesquisadores. Ele começa vazio porque nenhuma estratégia foi aprovada pelo pré-registro (ver o relatório da Fase 06).

Para acompanhar uma configuração rejeitada só como observação, inclua-a manualmente. Ela continua sendo pesquisa e não muda nada na produção.

## Recursos

O trabalhador:
- mantém 400 dias de candles de 1 h por ativo;
- faz 1 chamada pública por ativo por hora;
- tem limites de 2 GB de RAM e 1,5 CPU (systemd).

## Verificado

Um ciclo real (`--uma-vez`) rodou nesta máquina em 13/12/2026 com 2 configurações de teste:
- baixou 9.600 candles por ativo;
- concluiu a tarefa da fila;
- gravou checkpoint e batimento;
- abriu as carteiras de papel no momento atual, sem preencher o passado.

A instalação systemd **não** foi testada: a VPS ainda não existe.
