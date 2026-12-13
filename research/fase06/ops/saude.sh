#!/usr/bin/env bash
# Falha (código 1) e reinicia o trabalhador se o batimento tiver mais de 2 h ou estado diferente de ok.
# Roda como root só para poder reiniciar o serviço; apenas lê o batimento. Não envia nada para fora.
set -uo pipefail
DIR="${PALACIO_PESQUISA_DIR:-/var/lib/palacio-pesquisa}"
HB="$DIR/heartbeat.json"
alerta() {  # registra o alerta; envia só se o proprietário configurar PALACIO_ALERTA_WEBHOOK (/etc/palacio/alerta.env)
  printf '{"ts":"%s","alerta":"%s"}\n' "$(date -u +%FT%TZ)" "$1" >> "$DIR/alertas.jsonl"
  logger -t palacio-pesquisa "ALERTA: $1"
  if [ -n "${PALACIO_ALERTA_WEBHOOK:-}" ]; then
    curl -fsS -m 10 -H 'Content-Type: application/json' -d "{\"text\":\"Palácio pesquisa: $1\"}" "$PALACIO_ALERTA_WEBHOOK" >/dev/null || true
  fi
}
if [ ! -f "$HB" ]; then alerta "sem batimento"; systemctl restart palacio-pesquisa.service; exit 1; fi
if ! python3 - "$HB" <<'PY'
import json, sys, time
hb = json.load(open(sys.argv[1], encoding="utf-8"))
age = time.time() - hb["ts"]
print(f"estado={hb['estado']} idade={age/60:.0f} min")
sys.exit(0 if hb["estado"] in ("ok", "iniciado") and age < 7200 else 1)
PY
then
  alerta "batimento atrasado ou estado inválido; serviço reiniciado"
  systemctl restart palacio-pesquisa.service
  exit 1
fi
