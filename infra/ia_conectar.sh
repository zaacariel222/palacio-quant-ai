#!/usr/bin/env bash
# Fase 12.3 — conecta a chave da Anthropic aos 4 conselheiros (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS).
# Uso (como root na VPS):  bash /opt/palacio-quant-ai/infra/ia_conectar.sh
#   - a chave é digitada num prompt SEM ECO (read -s): não aparece na tela, não vai para o histórico do shell
#     nem para a linha de comando de nenhum processo (printf é interno do bash);
#   - grava em /opt/palacio-quant-ai/.env (dono root, permissão 600) com os tetos do servidor
#     PALACIO_AI_MAX_DAILY_USD=0.50 e PALACIO_AI_MAX_MONTHLY_USD=5;
#   - reinicia só a API e o trabalhador e valida SEM CHAMADA PAGA: GET /v1/models (lista de modelos, gratuita);
#   - NÃO autoriza gasto: as chamadas pagas continuam bloqueadas até o proprietário autorizar no painel com 2FA.
#   Sem argumento de chave por design. Para trocar a chave, rode de novo.
set -euo pipefail
umask 077
cd /opt/palacio-quant-ai
DIARIO=0.50
MENSAL=5
COMPOSE=(docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml
         -f infra/docker-compose.sombra.yml --profile publico)

read -rsp "Chave da Anthropic (não aparece na tela): " CHAVE
echo
if [[ ! "$CHAVE" =~ ^sk-ant-[A-Za-z0-9_-]{20,}$ ]]; then
  unset CHAVE
  echo "Formato inesperado (esperado sk-ant-...). Nada foi gravado." >&2
  exit 1
fi

tmp=$(mktemp /opt/palacio-quant-ai/.env.novo.XXXXXX)
grep -v -E '^(ANTHROPIC_API_KEY|PALACIO_AI_MAX_DAILY_USD|PALACIO_AI_MAX_MONTHLY_USD)=' .env > "$tmp" || true
[[ -s "$tmp" && -n "$(tail -c1 "$tmp")" ]] && echo >> "$tmp"     # última linha sem quebra: não grudar
printf 'ANTHROPIC_API_KEY=%s\n' "$CHAVE" >> "$tmp"
printf 'PALACIO_AI_MAX_DAILY_USD=%s\nPALACIO_AI_MAX_MONTHLY_USD=%s\n' "$DIARIO" "$MENSAL" >> "$tmp"
unset CHAVE
chmod 600 "$tmp"
mv -f "$tmp" .env
echo "Chave gravada em .env (600, root). Tetos do servidor: US\$ $DIARIO/dia e US\$ $MENSAL/mês."

# As reuniões rodam na virada da hora: não reiniciar entre :57 e :03.
while :; do m=$((10#$(date -u +%M))); if (( m >= 3 && m <= 56 )); then break; fi; echo "aguardando sair da virada da hora..."; sleep 30; done
PALACIO_COMMIT=$(git rev-parse --short HEAD) "${COMPOSE[@]}" up -d --no-deps api worker >/dev/null 2>&1
for i in $(seq 1 30); do
  [[ "$(docker inspect -f '{{.State.Health.Status}}' palacio-quant-ai-api-1 2>/dev/null)" == healthy ]] && break
  sleep 4
done
echo "API: $(docker inspect -f '{{.State.Health.Status}}' palacio-quant-ai-api-1)"

# Validação gratuita (nenhum token consumido). Nada da chave é impresso.
"${COMPOSE[@]}" exec -T api python - <<'PY' 2>&1 | grep -v -E "WARNING|livro de ofertas"
import json, os
from palacio.ai.providers import AIError, http_get
from palacio.service import Service

s = Service()
g = s.gateway
v = g.check_provider("claude")
s.store.log("ai_verificacao", {**v, "por": "cli-servidor"})
print(f"Conexão Anthropic: {'OK' if v['ok'] else 'FALHOU'} ({v['latencia_ms']} ms){'' if v['ok'] else ' — ' + str(v['motivo'])}")
disponiveis = set()
if v["ok"]:
    try:
        d = http_get("https://api.anthropic.com/v1/models?limit=1000",
                     {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}, 20)
        disponiveis = {m["id"] for m in d.get("data", [])}
    except AIError as e:
        print(f"Lista de modelos indisponível: {e}")
b = g.budget()
print(f"Tetos: servidor US$ {g.max_daily_usd}/dia e US$ {g.max_monthly_usd}/mês · painel US$ {b.daily_cost_usd}/dia "
      f"e US$ {b.monthly_cost_usd}/mês · efetivo hoje US$ {g.cost_ceiling} (zero até a autorização)")
print(f"Chamadas pagas autorizadas: {'SIM' if b.paid_calls_authorized else 'NÃO (bloqueadas até o painel com 2FA)'}")
prontos = 0
for a in ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"):
    alvos = [(p, m) for p, m in g._targets(a) if p.name == "claude"]
    if not alvos:
        print(f"  {a}: sem modelo Anthropic configurado")
        continue
    p, m = alvos[0]
    motivo = g.blocked(p, m)
    existe = m in disponiveis
    pronto = v["ok"] and existe and motivo in (None, "chamadas pagas não autorizadas pelo proprietário")
    prontos += pronto
    print(f"  {a}: modelo {m} {'disponível' if existe else 'NÃO encontrado na conta'} · "
          f"{'pronto; falta só a autorização no painel' if pronto and motivo else 'ATIVO' if pronto else 'bloqueio: ' + str(motivo)}")
print(f"{prontos}/4 conselheiros preparados para ativação. Dinheiro real: desativado.")
PY
