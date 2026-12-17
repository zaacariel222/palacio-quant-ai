#!/usr/bin/env bash
# Fase 24-K: comparação diária sombra x produção. Exporta reuniões e execuções da produção (somente leitura)
# e compara num contêiner sem rede. Saída: /var/lib/palacio-24k/sombra_nucleo/comparacao/AAAA-MM-DD.json
set -euo pipefail
BASE=/var/lib/palacio-24k/sombra_nucleo
COD=/var/lib/palacio-24k/codigo
mkdir -p "$BASE/producao" "$BASE/comparacao"
chown 10001:10001 "$BASE/comparacao"
for q in reunioes fills; do
  docker exec -i palacio-quant-ai-postgres-1 sh -c 'psql -v ON_ERROR_STOP=1 -X -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
    < "$COD/sombra/infra/$q.sql" > "$BASE/producao/$q.csv.tmp"
  mv "$BASE/producao/$q.csv.tmp" "$BASE/producao/$q.csv"; chmod 644 "$BASE/producao/$q.csv"
done
[ -s "$BASE/estado/registro.jsonl" ] || { echo "sombra ainda sem ciclos"; exit 0; }
dia=$(date -u +%F)
docker run --rm --network none --user 10001:10001 --read-only --memory 512m --cpus 0.5 \
  --env PYTHONPATH=/codigo/src --env PYTHONDONTWRITEBYTECODE=1 \
  -v "$COD:/codigo:ro" -v "$BASE/estado:/estado:ro" -v "$BASE/producao:/producao:ro" -v "$BASE/comparacao:/saida" \
  --entrypoint python palacio-quant-ai:latest /codigo/sombra/comparar_producao.py \
  /estado/registro.jsonl /producao/reunioes.csv /producao/fills.csv "/saida/$dia.json"
cp "$BASE/comparacao/$dia.json" "$BASE/comparacao/ultimo.json"
