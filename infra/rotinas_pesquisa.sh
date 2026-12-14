#!/usr/bin/env bash
# Fase 10: rotinas de pesquisa em contêiner descartável (somente leitura do banco de produção).
#   sma2050   — SMA 20/50 diária em modo sombra, motor oficial, carteira própria em /var/lib/palacio-estrategias
#   exportar  — sinais dos 24 agentes desde 2026-12-13 até hoje 00:00 UTC em /var/lib/palacio-exportacoes
# Cron (/etc/cron.d/palacio-pesquisa): 10 0 * * * sma2050 ; 30 0 * * * exportar
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
RUN=(docker run --rm --network palacio-quant-ai_default --memory 384m --cpus 0.5 -e PYTHONPATH=/repo
     -v "$PWD":/repo:ro -w /repo)
case "${1:-}" in
  sma2050)
    mkdir -p /var/lib/palacio-estrategias
    "${RUN[@]}" -v /var/lib/palacio-estrategias:/estrategias palacio-quant-ai:latest \
      python -m research.fase10.sombra_sma2050 --pasta /estrategias ;;
  exportar)
    mkdir -p /var/lib/palacio-exportacoes
    "${RUN[@]}" -e DATABASE_URL="postgresql://palacio:${POSTGRES_PASSWORD}@postgres:5432/palacio" \
      -v /var/lib/palacio-exportacoes:/exportacoes palacio-quant-ai:latest \
      python -m research.fase10.exportar_sinais --inicio 2026-12-13T00:00 --fim "$(date -u +%Y-%m-%dT00:00)" --saida /exportacoes ;;
  *) echo "uso: $0 sma2050|exportar" >&2; exit 2 ;;
esac
