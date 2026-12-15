#!/usr/bin/env bash
# Fase 16: cadastra o token do bot do Telegram SEM eco, sem histórico e sem log; liga o serviço de alertas.
# Uso (na VPS, como root):  bash /opt/palacio-quant-ai/infra/telegram_conectar.sh
# O token só vai para /opt/palacio-quant-ai/.env (permissão 600). Nada é impresso nem enviado ao GitHub.
set -euo pipefail
cd /opt/palacio-quant-ai
# Fase 18: os mesmos arquivos e perfil da implantação. Com só dois arquivos o Compose chamava o frontend e o ollama
# de "órfãos" (apenas aviso; nada era removido). Nunca usar --remove-orphans aqui.
COMPOSE=(docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml
         -f infra/docker-compose.sombra.yml --profile publico)

IFS= read -rsp "Token do bot (do @BotFather; não aparece na tela): " TOKEN; echo
if [[ ! "$TOKEN" =~ ^[0-9]{6,12}:[A-Za-z0-9_-]{30,64}$ ]]; then
  unset TOKEN; echo "Formato inválido. Nada foi alterado." >&2; exit 1
fi

TMP=$(mktemp /opt/palacio-quant-ai/.env.XXXXXX); chmod 600 "$TMP"
grep -v '^PALACIO_TELEGRAM_TOKEN=' .env > "$TMP" || true
printf 'PALACIO_TELEGRAM_TOKEN=%s\n' "$TOKEN" >> "$TMP"
unset TOKEN
mv "$TMP" .env; chmod 600 .env
echo "Token gravado em .env (600)."

echo "Conferindo o token na API do Telegram (getMe, gratuito)..."
if ! "${COMPOSE[@]}" run --rm --no-deps -T telegram python -m palacio telegram-verificar; then
  echo "O Telegram recusou o token. Confira no @BotFather e rode de novo." >&2; exit 1
fi
"${COMPOSE[@]}" up -d --no-deps telegram
sleep 5
"${COMPOSE[@]}" ps telegram
echo
echo "Próximo passo: no Telegram, abra o bot e envie /start. Ele responde com um código de 6 dígitos."
echo "Na Central do proprietário (seção Telegram), digite o código com 2FA para concluir o vínculo."
