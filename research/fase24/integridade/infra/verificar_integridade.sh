#!/bin/sh
# Fase 24-J: coleta SÓ DE LEITURA (SELECT) e verificação em contêiner isolado, sem rede.
# Escreve apenas em /var/lib/palacio-v4/integridade. Não para, não reinicia e não altera nenhum serviço.
set -eu
S=/var/lib/palacio-v4/integridade
C=/var/lib/palacio-v4/codigo_integridade
E=$S/entrada
PG=palacio-quant-ai-postgres-1
rm -rf "$E"; mkdir -p "$E/oficial" "$E/v3" "$E/b" "$E/codigo_v3" "$E/codigo_b" "$E/dados_v3" "$E/dados_b"   # pontos de montagem
for q in audit ia; do
  docker exec -i "$PG" sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -At' < "$C/infra/$q.sql" > "$E/oficial/$q.csv"
done
chown -R 10001:10001 "$S"; chmod 700 "$S"
exec docker run --rm --name palacio-integridade --network none --memory 1g --cpus 0.5 --user 10001:10001 \
  -v "$C":/c:ro -v "$E":/e:ro -v "$S":/s \
  -v /var/lib/palacio-fase24/v3/sombra/registro:/e/v3:ro \
  -v /var/lib/palacio-v4/sombra_b/registro:/e/b:ro \
  -v /var/lib/palacio-fase24/codigo/lab_v3:/e/codigo_v3:ro \
  -v /var/lib/palacio-v4/codigo_sombra_b:/e/codigo_b:ro \
  -v /var/lib/palacio-fase24/v3/sombra/dados:/e/dados_v3:ro \
  -v /var/lib/palacio-v4/sombra_b/dados:/e/dados_b:ro \
  --entrypoint python palacio-pesquisa /c/verificar_integridade.py /e /s "$@"
