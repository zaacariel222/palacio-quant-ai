#!/usr/bin/env bash
# Fase 17: relatório da manhã (07:00 BRT = 10:00 UTC), gerado na VPS sem depender de sessão aberta.
# Cópia persistente: volume palacio-data (/app/data/relatorios_manha) e /var/log/palacio-relatorios/manha-<dia>.md
set -euo pipefail
cd /opt/palacio-quant-ai
mkdir -p /var/log/palacio-relatorios
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml -f infra/docker-compose.sombra.yml --profile publico exec -T api python -m palacio relatorio-manha
DIA=$(TZ=America/Sao_Paulo date +%F)
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml -f infra/docker-compose.sombra.yml --profile publico exec -T api cat "/app/data/relatorios_manha/$DIA.md" \
  > "/var/log/palacio-relatorios/manha-$DIA.md"
