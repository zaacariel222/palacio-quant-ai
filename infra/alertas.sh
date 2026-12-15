#!/usr/bin/env bash
# Fase 09: alertas gratuitos. Cron: */5 * * * * root /opt/palacio-quant-ai/infra/alertas.sh
# Avisa só quando o estado MUDA (problema novo ou resolvido), para não repetir a cada 5 minutos.
# Canal: Telegram (gratuito) se /root/palacio-alertas.env tiver TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID; sem isso, só registra
# em /var/log/palacio-alertas.log. O arquivo de credenciais fica fora do repositório.
set -uo pipefail
cd "$(dirname "$0")/.."
LOG=/var/log/palacio-alertas.log
ESTADO=/var/lib/palacio-alertas.estado
enviar() {
  local texto="$1"
  echo "$(date -u +%FT%TZ) $texto" >> "$LOG"
  [ -f /root/palacio-alertas.env ] || return 0
  # shellcheck disable=SC1091
  . /root/palacio-alertas.env
  [ -n "${TELEGRAM_BOT_TOKEN:-}" ] && [ -n "${TELEGRAM_CHAT_ID:-}" ] || return 0
  curl -s -m 15 -o /dev/null "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
    --data-urlencode "chat_id=${TELEGRAM_CHAT_ID}" --data-urlencode "text=Palácio Quant AI: ${texto}" || true
}
if [ "${1:-}" = "--enviar" ]; then enviar "$2"; exit 0; fi

problemas=()
code=$(curl -s -o /dev/null -m 10 -w "%{http_code}" http://127.0.0.1:8000/health)
[ "$code" = "200" ] || problemas+=("API sem resposta (HTTP $code)")
for c in palacio-quant-ai-api-1 palacio-quant-ai-worker-1 palacio-quant-ai-postgres-1 palacio-quant-ai-frontend-1 \
         palacio-quant-ai-proxy-1 deploy-trabalhador-1; do
  s=$(docker inspect -f '{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{end}}' "$c" 2>/dev/null || echo ausente)
  case "$s" in running/healthy|running/) ;; *) problemas+=("contêiner $c: $s");; esac
done
ultima=$(docker compose exec -T postgres psql -U palacio -d palacio -tAc \
  "select extract(epoch from now() - max(created_at::timestamptz))::int from audit where event='meeting'" 2>/dev/null | tr -d ' ')
[ -n "$ultima" ] && [ "$ultima" -lt 4800 ] || problemas+=("nenhuma reunião há mais de 80 min (${ultima:-?} s)")
# Fase 10: reconciliação da Binance Spot Testnet (status gravado pelo trabalhador; só existe com a Testnet habilitada)
tn=$(docker compose exec -T postgres psql -U palacio -d palacio -tAc \
  "select status from services where name='testnet'" 2>/dev/null | tr -d ' ')
[ "$tn" != "error" ] || problemas+=("Testnet: divergência na reconciliação de alguma conta (conta parada)")
disco=$(df --output=pcent / | tail -1 | tr -dc 0-9)
[ "$disco" -lt 85 ] || problemas+=("disco em ${disco}%")
livre=$(free -m | awk '/Mem/{print $7}')
[ "$livre" -gt 500 ] || problemas+=("memória disponível ${livre} MB")

# Fase 12: laboratório 24/7 e idade dos backups (a pasta de backups continua só do root).
s=$(docker inspect -f '{{.State.Status}}' palacio-laboratorio-laboratorio-1 2>/dev/null || echo ausente)
[ "$s" = "running" ] || problemas+=("laboratório: $s")
idade_h() { local f; f=$(ls -t $1 2>/dev/null | head -1); [ -n "$f" ] && echo $(( ($(date +%s) - $(stat -c %Y "$f")) / 3600 )) || echo -1; }
b_banco=$(idade_h "/opt/palacio-quant-ai/backups/palacio-*.dump")
b_contas=$(idade_h "/opt/palacio-quant-ai/backups/contas/contas-*.tar.gz")
{ [ "$b_banco" -ge 0 ] && [ "$b_banco" -le 26 ]; } || problemas+=("backup do banco com ${b_banco} h")
{ [ "$b_contas" -ge 0 ] && [ "$b_contas" -le 26 ]; } || problemas+=("backup das contas com ${b_contas} h")
# Estado legível pela Central (/api/central), sem nomes de conta nem caminhos sensíveis.
mkdir -p /var/lib/palacio-monitor && chmod 755 /var/lib/palacio-monitor
PROBLEMAS="$(printf '%s\n' "${problemas[@]:-}")" B_BANCO="$b_banco" B_CONTAS="$b_contas" python3 - <<'PY' > /var/lib/palacio-monitor/estado.json.tmp
import json, os, datetime
print(json.dumps({"em": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                  "problemas": [p for p in os.environ["PROBLEMAS"].splitlines() if p],
                  "backups": {"banco_idade_h": int(os.environ["B_BANCO"]), "contas_idade_h": int(os.environ["B_CONTAS"]),
                              "limite_h": 26}}, ensure_ascii=False))
PY
chmod 644 /var/lib/palacio-monitor/estado.json.tmp && mv /var/lib/palacio-monitor/estado.json.tmp /var/lib/palacio-monitor/estado.json

atual=$(printf '%s\n' "${problemas[@]:-}" | sort)
anterior=$(cat "$ESTADO" 2>/dev/null || true)
if [ "$atual" != "$anterior" ]; then
  if [ -z "$atual" ]; then enviar "tudo normalizado"; else enviar "ATENÇÃO: $(echo "$atual" | paste -sd ';' -)"; fi
  printf '%s' "$atual" > "$ESTADO"
fi
