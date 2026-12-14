#!/bin/sh
# Cópia periódica do PostgreSQL. "once" faz uma só e sai.
set -eu
backup() {
  name="/backups/palacio-$(date -u +%Y%m%dT%H%M%SZ).dump"
  pg_dump --format=custom --file="$name.parcial"
  pg_restore --list "$name.parcial" > /dev/null   # arquivo ilegível não conta como backup
  mv "$name.parcial" "$name"
  echo "backup gravado: $name"
  ls -1t /backups/palacio-*.dump | tail -n +"$((BACKUP_KEEP + 1))" | xargs -r rm -f
}
if [ "${1:-}" = "once" ]; then backup; exit; fi
while true; do
  if backup; then sleep "$((BACKUP_HOURS * 3600))"; else echo "backup falhou; nova tentativa em 5 min" >&2; sleep 300; fi
done
