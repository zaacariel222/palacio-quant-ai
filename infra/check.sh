#!/usr/bin/env bash
# Verifica a instalação completa do Docker Compose (perfil "publico", PALACIO_DOMAIN=localhost).
set -euo pipefail
token=$(grep ^PALACIO_API_TOKEN= .env | cut -d= -f2)
api() { curl -fsS -H "authorization: Bearer $token" "http://127.0.0.1:8000$1"; }
wait_for() { for _ in $(seq 1 60); do if eval "$2" > /dev/null 2>&1; then echo "ok: $1"; return; fi; sleep 2; done
  echo "FALHOU: $1" >&2; exit 1; }
field() { python3 -c "import json,sys; d=json.load(sys.stdin); print($1)"; }

wait_for "API responde" "curl -fsS http://127.0.0.1:8000/health"
wait_for "trabalhador vivo" "api /api/system/services | grep -q '\"worker\"'"
services=$(api /api/system/services); echo "$services"
[ "$(echo "$services" | field "d['database']['detail'] + d['database']['status'] + d['redis']['status']")" = "postgresqlokok" ]
[ "$(api /api/office | field "len(d['agents'])")" = 24 ]
[ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/wallet)" = 401 ]

wait_for "HTTPS pelo proxy" "curl -fsSk https://localhost/health"
[ "$(curl -sk -o /dev/null -w '%{http_code}' https://localhost/metrics)" = 404 ]
[ "$(curl -sk --http1.1 -m 5 -o /dev/null -w '%{http_code}' -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
  -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' https://localhost/ws/events || true)" = 101 ]
site=$(curl -sk -o /dev/null -w '%{http_code}' --resolve frontend.localhost:443:127.0.0.1 https://frontend.localhost/ || true)
[ "$site" = 502 ] || [ "$site" = 200 ]   # endereço do site atendido pelo proxy (502 sem o perfil "site")
echo "ok: WSS pelo proxy; /metrics fechado; endereço do site configurado"

# Dado gravado antes da queda precisa existir depois.
curl -fsS -X POST -H "authorization: Bearer $token" -H 'content-type: application/json' \
  -d '{"message":"Qual é o desempenho atual da carteira?"}' http://127.0.0.1:8000/api/agents/22_magnus/chat > /dev/null
pid=$(docker inspect -f '{{.State.Pid}}' "$(docker compose ps -q worker)")
sudo kill -9 "$pid"
wait_for "trabalhador reiniciado pelo Docker" \
  "n=\$(docker inspect -f '{{.State.Pid}}' \$(docker compose ps -q worker)); [ \$n != 0 ] && [ \$n != $pid ]"
docker compose restart postgres > /dev/null
wait_for "API reconectada ao banco" "api /api/wallet"
[ "$(api /api/agents/22_magnus/history | field "len(d['messages'])")" = 2 ]
echo "ok: dados preservados"

docker compose exec -T backup sh /backup.sh once
sh infra/restore.sh "$(ls -1t backups/palacio-*.dump | head -1)"
wait_for "API depois da restauração" "api /api/wallet"
[ "$(api /api/agents/22_magnus/history | field "len(d['messages'])")" = 2 ]
echo "ok: backup restaurado"
wait_for "trabalhador volta a dar sinal" "docker compose exec -T worker python -m palacio healthcheck"
echo "TUDO CERTO"
