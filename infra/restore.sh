#!/bin/sh
# Restaura um backup, substituindo os dados atuais. Uso, na raiz do projeto:
#   sh infra/restore.sh backups/palacio-AAAAMMDDTHHMMSSZ.dump
set -eu
file="${1:?informe o arquivo de backup}"
[ -f "$file" ] || { echo "arquivo não encontrado: $file" >&2; exit 1; }
docker compose stop api worker
docker compose exec -T postgres pg_restore -U palacio -d palacio --clean --if-exists --single-transaction < "$file"
docker compose start api worker
echo "restaurado: $file"
