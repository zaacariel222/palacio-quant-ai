#!/usr/bin/env bash
# Fase 19: pré-registra hipóteses das reuniões novas e avalia as que venceram o horizonte (somente dados já fechados).
set -euo pipefail
cd /opt/palacio-quant-ai
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml \
  -f infra/docker-compose.sombra.yml --profile publico exec -T api python -m palacio oportunidades
