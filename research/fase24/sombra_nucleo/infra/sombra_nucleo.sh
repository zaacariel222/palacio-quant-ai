#!/usr/bin/env bash
# Fase 24-K: um ciclo por hora do núcleo em sombra. Lê a produção só por COPY (somente leitura) e roda num contêiner
# sem rede, sem variáveis de ambiente da produção, com o código congelado montado só para leitura.
# Janela autorizada: 30 dias. Depois de FIM, o script não roda mais e só registra que a janela acabou.
set -euo pipefail
BASE=/var/lib/palacio-24k/sombra_nucleo
COD=/var/lib/palacio-24k/codigo
FIM="2027-01-17T23:59:59Z"
mkdir -p "$BASE/entrada" "$BASE/estado"
chown 10001:10001 "$BASE/estado"
if [ "$(date -u +%s)" -gt "$(date -u -d "$FIM" +%s)" ]; then echo "janela de 30 dias encerrada em $FIM; nada executado"; exit 0; fi
docker exec -i palacio-quant-ai-postgres-1 sh -c 'psql -v ON_ERROR_STOP=1 -X -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < "$COD/sombra/infra/velas.sql" > "$BASE/entrada/velas.csv.tmp"
mv "$BASE/entrada/velas.csv.tmp" "$BASE/entrada/velas.csv"
chmod 644 "$BASE/entrada/velas.csv"
docker run --rm --network none --user 10001:10001 --read-only --memory 768m --cpus 0.5 \
  --tmpfs /tmp:size=64m --env PYTHONPATH=/codigo/src --env PYTHONDONTWRITEBYTECODE=1 \
  -v "$COD:/codigo:ro" -v "$BASE/entrada:/entrada:ro" -v "$BASE/estado:/estado" \
  --entrypoint python palacio-quant-ai:latest /codigo/sombra/sombra.py /codigo /estado /entrada/velas.csv
