#!/usr/bin/env bash
# Fase 24-K (RC 1.0): prova que o backup mais recente do banco é restaurável, SEM tocar a produção.
# Restaura num Postgres descartável, sem rede, confere tabelas e a cadeia de auditoria e apaga só esse contêiner.
# Resultado: /var/lib/palacio-24k/backup/restauracao-AAAA-MM-DD.json
set -euo pipefail
SAIDA=/var/lib/palacio-24k/backup
NOME=palacio-restauracao-teste
mkdir -p "$SAIDA"
arq=$(ls -1t /opt/palacio-quant-ai/backups/palacio-*.dump | head -1)
docker rm -f "$NOME" >/dev/null 2>&1 || true
trap 'docker rm -f "$NOME" >/dev/null 2>&1 || true' EXIT
docker run -d --name "$NOME" --network none --memory 1g -e POSTGRES_USER=palacio -e POSTGRES_DB=palacio \
  -e POSTGRES_PASSWORD=somente-teste-local postgres:17-alpine >/dev/null
for _ in $(seq 1 60); do docker exec "$NOME" pg_isready -U palacio -d palacio >/dev/null 2>&1 && break; sleep 2; done
sleep 3
inicio=$(date +%s)
docker exec -i "$NOME" pg_restore -U palacio -d palacio --no-owner --exit-on-error < "$arq"
dur=$(( $(date +%s) - inicio ))
contar() { docker exec "$NOME" psql -U palacio -d palacio -tAc "select count(*) from $1" | tr -d ' '; }
cadeia=$(docker run --rm --network "container:$NOME" --user 10001:10001 \
  -e DATABASE_URL=postgresql://palacio:somente-teste-local@127.0.0.1:5432/palacio --entrypoint python palacio-quant-ai:latest \
  -c "from palacio.store import Store; print(Store('postgresql://palacio:somente-teste-local@127.0.0.1:5432/palacio').verify_audit())")
cat > "$SAIDA/restauracao-$(date -u +%F).json" <<JSON
{"em": "$(date -u +%FT%TZ)", "arquivo": "$(basename "$arq")", "tamanho_bytes": $(stat -c %s "$arq"),
 "idade_h": $(( ($(date +%s) - $(stat -c %Y "$arq")) / 3600 )), "restauracao_s": $dur,
 "linhas": {"audit": $(contar audit), "fills": $(contar fills), "orders": $(contar orders), "state": $(contar state), "candles": $(contar candles)},
 "cadeia_auditoria_integra": "$cadeia"}
JSON
cat "$SAIDA/restauracao-$(date -u +%F).json"
