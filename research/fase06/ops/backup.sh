#!/usr/bin/env bash
# Backup consistente do estado da pesquisa (SQLite pela API de backup + checkpoint), com retenção local de 14 dias.
# Cópia externa só se o proprietário configurar PALACIO_BACKUP_DESTINO em /etc/palacio/backup.env
# (ex.: um remoto do rclone apontando para armazenamento próprio). Nenhum serviço é contratado por este script.
set -euo pipefail
DIR="${PALACIO_PESQUISA_DIR:-/var/lib/palacio-pesquisa}"
OUT="$DIR/backups"; mkdir -p "$OUT"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TMP="$(mktemp -d)"
for db in "$DIR"/*.sqlite; do
  [ -f "$db" ] && sqlite3 "$db" ".backup '$TMP/$(basename "$db")'"
done
cp -f "$DIR"/checkpoint.json "$TMP"/ 2>/dev/null || true
tar -C "$TMP" -czf "$OUT/pesquisa-$STAMP.tar.gz" .
rm -rf "$TMP"
sha256sum "$OUT/pesquisa-$STAMP.tar.gz" > "$OUT/pesquisa-$STAMP.tar.gz.sha256"
find "$OUT" -name 'pesquisa-*.tar.gz*' -mtime +14 -delete
if [ -n "${PALACIO_BACKUP_DESTINO:-}" ]; then
  rclone copy "$OUT/pesquisa-$STAMP.tar.gz" "$PALACIO_BACKUP_DESTINO" && \
  rclone copy "$OUT/pesquisa-$STAMP.tar.gz.sha256" "$PALACIO_BACKUP_DESTINO"
else
  echo "PALACIO_BACKUP_DESTINO não configurado: backup só local ($OUT)"
fi
