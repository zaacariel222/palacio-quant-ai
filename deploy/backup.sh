#!/usr/bin/env bash
# Faz um backup do banco agora (além dos automáticos) e mostra onde ficou.
# Uso:  bash deploy/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose exec -T backup sh /backup.sh once
echo "Backups neste servidor (os mais novos primeiro):"
ls -1t backups/palacio-*.dump | head -5
echo "Lembre de copiar para fora do servidor (docs/IMPLANTACAO.md, seção Backups)."
