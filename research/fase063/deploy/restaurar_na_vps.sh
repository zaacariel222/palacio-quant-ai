#!/usr/bin/env bash
# Restaura o pacote de preservação (Fase 06.3) no volume do trabalhador, ANTES do primeiro "up".
# Uso: research/fase063/deploy/restaurar_na_vps.sh /caminho/palacio-preservacao-AAAAMMDDTHHMMSSZ.tar.gz
set -euo pipefail
PACOTE="$1"
COMPOSE="docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml"
TMP="$(mktemp -d)"
python3 research/fase063/preservacao.py verificar "$PACOTE"
python3 research/fase063/preservacao.py restaurar "$PACOTE" --destino "$TMP/r"
$COMPOSE build trabalhador
$COMPOSE run --rm --no-deps -v "$TMP/r/worker_prospectivo:/origem:ro" --entrypoint sh trabalhador \
  -c 'if [ -n "$(ls -A /dados/pesquisa)" ]; then echo "volume não está vazio: nada foi sobrescrito"; exit 1; fi; cp -a /origem/. /dados/pesquisa/'
cp "$TMP/r/worker_configs/configs.json" research/fase063/deploy/configs.json
echo "restaurado; conferir com: $COMPOSE run --rm trabalhador python research/fase06/ops/worker.py --saude"
rm -rf "$TMP"
