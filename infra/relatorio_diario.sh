#!/usr/bin/env bash
# Fase 09: relatório gerencial do dia anterior (UTC), somente leitura. Cron: 20 0 * * * root /opt/palacio-quant-ai/infra/relatorio_diario.sh
# Saída: /var/log/palacio-relatorios/AAAA-MM-DD.md. Com alertas configurados (/root/palacio-alertas.env), envia o resumo.
set -euo pipefail
cd "$(dirname "$0")/.."
DIA=${1:-$(date -u -d yesterday +%F)}
mkdir -p /var/log/palacio-relatorios
set -a; . ./.env; set +a
docker run --rm --network palacio-quant-ai_default \
  -e DATABASE_URL="postgresql://palacio:${POSTGRES_PASSWORD}@postgres:5432/palacio" \
  -e PALACIO_CONTAS_DIR=/app/data/contas -e PESQUISA_DIR=/dados/pesquisa -e PYTHONPATH=/repo \
  -v palacio-quant-ai_palacio-data:/app/data:ro -v deploy_pesquisa:/dados/pesquisa:ro -v "$PWD":/repo:ro -w /repo \
  --memory 256m --cpus 0.5 palacio-quant-ai:latest python -m research.fase09.relatorio_diario "$DIA" \
  > "/var/log/palacio-relatorios/$DIA.md.tmp"
mv "/var/log/palacio-relatorios/$DIA.md.tmp" "/var/log/palacio-relatorios/$DIA.md"
if [ -f /root/palacio-alertas.env ]; then
  infra/alertas.sh --enviar "$(head -c 3500 "/var/log/palacio-relatorios/$DIA.md")"
fi
