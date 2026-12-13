#!/usr/bin/env bash
# Confere o .env antes de ligar. Não mostra nenhum segredo. Uso: bash deploy/conferir-env.sh
set -uo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Falta o arquivo .env (cp .env.example .env)." >&2; exit 1; }

get() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//'; }
erros=0
erro() { echo "ERRO: $*"; erros=$((erros + 1)); }
aviso() { echo "aviso: $*"; }

[ ${#POSTGRES_PASSWORD_CHECK:=$(get POSTGRES_PASSWORD)} -ge 24 ] || erro "POSTGRES_PASSWORD vazia ou curta (gere com: openssl rand -hex 24)"
[[ "$(get POSTGRES_PASSWORD)" =~ ^[A-Za-z0-9]*$ ]] || erro "POSTGRES_PASSWORD deve ter só letras e números"

case "$(get SUPABASE_URL)" in
  https://*.supabase.co|https://*.supabase.co/) ;;
  https://*) aviso "SUPABASE_URL não termina em .supabase.co: confira se é o projeto certo" ;;
  *) erro "SUPABASE_URL deve ser o endereço https do projeto Supabase" ;;
esac
[ "$(get PALACIO_REQUIRE_MFA)" = 1 ] || aviso "PALACIO_REQUIRE_MFA não é 1: comandos sem 2FA"

cors=$(get PALACIO_CORS_ORIGINS)
[ -n "$cors" ] || erro "PALACIO_CORS_ORIGINS vazio: o site não conseguirá falar com a API"
case "$cors" in *'*'*) erro "PALACIO_CORS_ORIGINS não pode ter *" ;; esac
case "$cors" in *http://*) aviso "PALACIO_CORS_ORIGINS tem endereço sem https" ;; esac

[ -n "$(get PALACIO_DOMAIN)" ] || erro "PALACIO_DOMAIN vazio (ex.: api.quant.palaciododigital.com.br)"

if [[ ",$(get COMPOSE_PROFILES)," == *",site,"* ]]; then
  [ -n "$(get PALACIO_FRONTEND_DOMAIN)" ] || erro "PALACIO_FRONTEND_DOMAIN vazio (ex.: quant.palaciododigital.com.br)"
  dir=$(get FRONTEND_DIR); dir=${dir:-../palacio-quant-ai-frontend}
  [ -f "$dir/package.json" ] || erro "FRONTEND_DIR ($dir) não tem o código do site (git clone do repositório do frontend)"
  case "$(get VITE_PALACIO_API_URL)" in https://*) ;; *) erro "VITE_PALACIO_API_URL deve ser https://api...." ;; esac
  [ "$(get VITE_SUPABASE_URL)" = "$(get SUPABASE_URL)" ] || erro "VITE_SUPABASE_URL deve ser igual a SUPABASE_URL (mesmo projeto de login)"
  case "$(get VITE_SUPABASE_PUBLISHABLE_KEY)" in
    "") erro "VITE_SUPABASE_PUBLISHABLE_KEY vazia" ;;
    sb_secret_*|*service_role*) erro "VITE_SUPABASE_PUBLISHABLE_KEY é uma chave SECRETA: use a publicável" ;;
  esac
  case ",$cors," in *",https://$(get PALACIO_FRONTEND_DOMAIN),"*) ;; *) erro "PALACIO_CORS_ORIGINS precisa conter https://$(get PALACIO_FRONTEND_DOMAIN)" ;; esac
fi

usd=$(get PALACIO_AI_MAX_DAILY_USD); usd=${usd:-0}
[ "$usd" = 0 ] && echo "IA: teto diário 0 (nenhum gasto possível)" || aviso "IA: teto diário US$ $usd (gasto só após autorizar no painel)"
[ -z "$(get PALACIO_API_TOKEN)" ] || aviso "PALACIO_API_TOKEN ligado: guarde-o num gerenciador de senhas; nunca no site"

if [ "$erros" -gt 0 ]; then echo "$erros problema(s) no .env."; exit 1; fi
echo "ok: .env conferido"
