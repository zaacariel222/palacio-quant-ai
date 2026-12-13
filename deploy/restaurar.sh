#!/usr/bin/env bash
# Restaura um backup (substitui os dados atuais). Antes, guarda o estado atual num backup novo.
# Uso:  bash deploy/restaurar.sh                      (lista os backups)
#       bash deploy/restaurar.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump
set -euo pipefail
cd "$(dirname "$0")/.."
if [ $# -eq 0 ]; then
  echo "Backups disponíveis (os mais novos primeiro):"; ls -1t backups/palacio-*.dump; exit 0
fi
file=$1
[ -f "$file" ] || { echo "Arquivo não encontrado: $file" >&2; exit 1; }
read -r -p "Isto SUBSTITUI os dados atuais por $file. Digite RESTAURAR para continuar: " ok
[ "$ok" = RESTAURAR ] || { echo "Cancelado."; exit 1; }
bash deploy/backup.sh
sh infra/restore.sh "$file"
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8000/health > /dev/null 2>&1 && break; sleep 2; done
docker compose ps
echo "Restaurado. A carteira e o histórico voltaram ao momento do backup."
