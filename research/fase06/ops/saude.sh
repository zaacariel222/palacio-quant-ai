#!/usr/bin/env bash
# Falha (código 1) e reinicia o trabalhador se o batimento tiver mais de 2 h ou estado diferente de ok.
# Roda como root só para poder reiniciar o serviço; apenas lê o batimento. Não envia nada para fora.
set -uo pipefail
DIR="${PALACIO_PESQUISA_DIR:-/var/lib/palacio-pesquisa}"
HB="$DIR/heartbeat.json"
if [ ! -f "$HB" ]; then echo "sem batimento"; systemctl restart palacio-pesquisa.service; exit 1; fi
if ! python3 - "$HB" <<'PY'
import json, sys, time
hb = json.load(open(sys.argv[1], encoding="utf-8"))
age = time.time() - hb["ts"]
print(f"estado={hb['estado']} idade={age/60:.0f} min")
sys.exit(0 if hb["estado"] in ("ok", "iniciado") and age < 7200 else 1)
PY
then
  systemctl restart palacio-pesquisa.service
  exit 1
fi
