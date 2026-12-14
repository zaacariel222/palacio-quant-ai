#!/usr/bin/env bash
# Fase 06.3b — teste de ponta a ponta do Docker Compose da pesquisa (rodado na CI do GitHub, que tem Docker).
# Verifica: inicialização, health check, persistência (down/up), reinício automático após queda do processo,
# retomada sem duplicação, backup verificável e vigia. Grava a evidência em $EVID (JSON por linha) e falha se algum teste falhar.
# SOMENTE SIMULAÇÃO: o trabalhador só lê candles públicos; nenhuma credencial é usada.
set -uo pipefail
cd "$(dirname "$0")"
export PALACIO_CONFIGS_ARQUIVO=./configs.teste.json PALACIO_VERSAO="${GITHUB_SHA:-local}"
DC="docker compose -p palacio-teste -f docker-compose.pesquisa.yml -f docker-compose.teste.yml"
EVID="${EVID:-$PWD/evidencia_compose.jsonl}"; : > "$EVID"
FALHAS=0
registrar() {  # nome estado detalhe(JSON) — evidência vazia ou inválida reprova o teste
  local est="$2" ev="$3"
  if ! printf '%s' "$ev" | python3 -c 'import json,sys; v=json.load(sys.stdin); sys.exit(0 if v not in (None, "", {}, []) else 1)' 2>/dev/null; then
    est=falhou; ev=$(printf '%s' "evidência vazia ou inválida: $ev" | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()))')
  fi
  local linha; linha=$(printf '{"teste":"%s","estado":"%s","em":"%s","evidencia":%s}' "$1" "$est" "$(date -u +%FT%TZ)" "$ev")
  echo "$linha" >> "$EVID"
  # anotação pública da CI (legível sem login pela API de check-runs)
  if [ "$est" = passou ]; then echo "::notice title=compose $1 passou::$(printf '%s' "$linha" | cut -c1-3500)"
  else echo "::error title=compose $1 falhou::$(printf '%s' "$linha" | cut -c1-3500)"; fi
  [ "$est" = "passou" ] || FALHAS=$((FALHAS+1))
}
cid() { $DC ps -q "$1"; }
saude() { docker inspect --format '{{.State.Health.Status}}' "$(cid trabalhador)" 2>/dev/null; }
esperar_saudavel() { for _ in $(seq 1 ${1:-60}); do [ "$(saude)" = healthy ] && return 0; sleep 3; done; return 1; }
py() { $DC exec -T trabalhador python - "$@"; }
campo() { printf '%s' "$1" | python3 -c "import json,sys;print(json.load(sys.stdin)[\"$2\"])" 2>/dev/null || echo 0; }
esperar_previsoes() {  # o health check fica "healthy" já no início; dados reais só depois do preenchimento dos candles
  for _ in $(seq 1 ${1:-80}); do E=$(estado_json 2>/dev/null); [ "$(campo "$E" previsoes)" -ge 1 ] 2>/dev/null && [ "$(campo "$E" candles)" -gt 0 ] && return 0; sleep 3; done; return 1; }
estado_json() { py <<'PY'
import json, sqlite3, collections
d = "/dados/pesquisa"
p = sqlite3.connect(f"file:{d}/prospectivo_previsoes.sqlite?mode=ro", uri=True)
w = sqlite3.connect(f"file:{d}/prospectivo.sqlite?mode=ro", uri=True)
aud = [json.loads(l) for l in open(f"{d}/auditoria.jsonl", encoding="utf-8")]
horas = collections.Counter(a["hora"] for a in aud if a["evento"] == "hora_processada")
print(json.dumps({
  "inicio_ms": p.execute("SELECT inicio_ms FROM inicio").fetchone()[0],
  "previsoes": p.execute("SELECT COUNT(*) FROM previsoes").fetchone()[0],
  "previsoes_duplicadas": p.execute("SELECT COUNT(*) FROM (SELECT config, alvo_inicio_ms FROM previsoes GROUP BY 1,2 HAVING COUNT(*)>1)").fetchone()[0],
  "detalhes": p.execute("SELECT COUNT(*) FROM previsoes_detalhe").fetchone()[0],
  "ids_previsoes": [r[0] for r in p.execute("SELECT id FROM previsoes ORDER BY id")],
  "hash_previsoes": [r[0][:12] for r in p.execute("SELECT hash FROM previsoes ORDER BY id")],
  "candles": w.execute("SELECT COUNT(*) FROM candles").fetchone()[0],
  "passos": w.execute("SELECT COUNT(*) FROM passos").fetchone()[0],
  "fila_feita": w.execute("SELECT COUNT(*) FROM fila WHERE estado='feito'").fetchone()[0],
  "horas_processadas_mais_de_uma_vez": sum(1 for v in horas.values() if v > 1),
  "auditoria_linhas": len(aud),
}))
PY
}

$DC build -q || { registrar build falhou '"docker compose build falhou"'; exit 1; }

# 1) inicialização
$DC up -d
if esperar_saudavel 80 && esperar_previsoes 80; then
  E1=$(estado_json)
  printf '%s' "$E1" | python3 -c 'import json,sys;e=json.load(sys.stdin);sys.exit(0 if e["previsoes"]>=1 and e["candles"]>0 and e["inicio_ms"] else 1)' \
    && registrar inicializacao passou "$E1" || registrar inicializacao falhou "${E1:-null}"
else
  registrar inicializacao falhou "$(printf '%s' "$($DC logs --tail 40 trabalhador 2>&1)" | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()))')"
  $DC down -v; exit 1
fi

# 2) health check (pela imagem e pela linha de comando)
CLI=$($DC exec -T trabalhador python research/fase06/ops/worker.py --saude); RC=$?
[ "$(saude)" = healthy ] && [ $RC -eq 0 ] && registrar health_check passou "{\"docker\":\"$(saude)\",\"cli\":$CLI}" \
  || registrar health_check falhou "{\"docker\":\"$(saude)\",\"rc\":$RC}"

# 3) reinício automático: derruba o processo do trabalhador (SIGKILL) e espera o Docker reiniciar
ANTES_RC=$(docker inspect --format '{{.RestartCount}}' "$(cid trabalhador)")
E_PRE_KILL=$(estado_json)
py <<'PY' || true
import os, signal
me = os.getpid()
for p in os.listdir("/proc"):
    if p.isdigit() and int(p) not in (1, me):
        try:
            cmd = open(f"/proc/{p}/cmdline", "rb").read()
        except OSError:
            continue
        if b"worker.py" in cmd and b"--saude" not in cmd:
            os.kill(int(p), signal.SIGKILL)
PY
sleep 5
if esperar_saudavel 60; then
  DEPOIS_RC=$(docker inspect --format '{{.RestartCount}}' "$(cid trabalhador)")
  E3=$(estado_json)
  MESMO=$(python3 - "$E_PRE_KILL" "$E3" <<'PY'
import json, sys
a, b = json.loads(sys.argv[1]), json.loads(sys.argv[2])
print("sim" if a["previsoes"] >= 1 and b["ids_previsoes"][:len(a["ids_previsoes"])] == a["ids_previsoes"] and b["hash_previsoes"][:len(a["hash_previsoes"])] == a["hash_previsoes"] and b["candles"] >= a["candles"] else "nao")
PY
)
  if [ "$DEPOIS_RC" -gt "$ANTES_RC" ] && [ "$MESMO" = sim ]; then registrar reinicio_automatico passou "{\"restart_count_antes\":$ANTES_RC,\"restart_count_depois\":$DEPOIS_RC,\"antes\":$E_PRE_KILL,\"depois\":$E3}"
  else registrar reinicio_automatico falhou "{\"restart_count_antes\":$ANTES_RC,\"restart_count_depois\":$DEPOIS_RC,\"antes\":${E_PRE_KILL:-null},\"depois\":${E3:-null}}"; fi
else registrar reinicio_automatico falhou '"não voltou a ficar saudável em 3 min"'; fi

# 4) persistência: down (mantém volumes) + up
E_ANTES=$(estado_json)
$DC down
$DC up -d
if esperar_saudavel 80; then
  E_DEPOIS=$(estado_json)
  OK=$(python3 - "$E_ANTES" "$E_DEPOIS" <<'PY'
import json, sys
a, b = json.loads(sys.argv[1]), json.loads(sys.argv[2])
ok = a["inicio_ms"] == b["inicio_ms"] and b["ids_previsoes"][:len(a["ids_previsoes"])] == a["ids_previsoes"] \
     and b["hash_previsoes"][:len(a["hash_previsoes"])] == a["hash_previsoes"] and b["candles"] >= a["candles"]
print("sim" if ok and a["previsoes"] >= 1 else "nao")
PY
)
  [ "$OK" = sim ] && registrar persistencia passou "{\"antes\":$E_ANTES,\"depois\":$E_DEPOIS}" || registrar persistencia falhou "{\"antes\":$E_ANTES,\"depois\":$E_DEPOIS}"
else registrar persistencia falhou '"não voltou após down/up"'; fi

# 5) retomada sem duplicação (após as duas quedas)
E5=$(estado_json)
python3 - "$E5" <<'PY' && registrar retomada_sem_duplicacao passou "$E5" || registrar retomada_sem_duplicacao falhou "$E5"
import json, sys
e = json.loads(sys.argv[1])
sys.exit(0 if e["previsoes_duplicadas"] == 0 and e["horas_processadas_mais_de_uma_vez"] == 0 and e["detalhes"] == e["previsoes"] else 1)
PY

# 6) backup verificável
for _ in $(seq 1 40); do
  B=$($DC exec -T backup sh -c 'ls -1 /dados/backups/*.tar.gz 2>/dev/null | tail -1'); [ -n "$B" ] && break; sleep 3
done
if [ -n "${B:-}" ]; then
  V=$($DC exec -T backup python research/fase063/preservacao.py verificar "$B" 2>&1 | tail -1)
  echo "$V" | grep -q "íntegro" && registrar backup passou "{\"pacote\":\"$B\",\"verificacao\":\"$V\"}" || registrar backup falhou "{\"pacote\":\"$B\",\"verificacao\":\"$V\"}"
else registrar backup falhou '"nenhum pacote gerado"'; fi

# 7) vigia (registro de estado; nenhum webhook configurado)
VG=$($DC exec -T vigia sh -c 'cat /dados/pesquisa/vigia.json 2>/dev/null')
[ -n "$VG" ] && registrar vigia passou "$VG" || registrar vigia falhou '"vigia.json ausente"'

$DC ps -a
$DC logs --tail 30 trabalhador
$DC down -v
echo "falhas: $FALHAS"
exit $FALHAS
