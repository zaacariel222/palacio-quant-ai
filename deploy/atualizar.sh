#!/usr/bin/env bash
# Atualiza o sistema sem perder dados: backup, código novo (main), reconstrução e conferência.
# Uso, na pasta do projeto:   bash deploy/atualizar.sh
set -euo pipefail
cd "$(dirname "$0")/.."
get() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//'; }

bash deploy/conferir-env.sh

echo "== 1/5 Backup antes de mexer"
bash deploy/backup.sh

echo "== 2/5 Código novo do backend (só a main)"
antes=$(git rev-parse --short HEAD)
git fetch --quiet origin main
git merge --ff-only origin/main
echo "backend: $antes -> $(git rev-parse --short HEAD)   (para voltar: git checkout $antes)"

if [[ ",$(get COMPOSE_PROFILES)," == *",site,"* ]]; then
  dir=$(get FRONTEND_DIR); dir=${dir:-../palacio-quant-ai-frontend}
  echo "== 3/5 Código novo do site ($dir, só a main)"
  fantes=$(git -C "$dir" rev-parse --short HEAD)
  git -C "$dir" fetch --quiet origin main
  git -C "$dir" merge --ff-only origin/main
  echo "site: $fantes -> $(git -C "$dir" rev-parse --short HEAD)"
else
  echo "== 3/5 Site não está ligado neste servidor (COMPOSE_PROFILES sem 'site')"
fi

echo "== 4/5 Reconstruindo e reiniciando (os dados ficam nos volumes)"
docker compose up -d --build --remove-orphans

echo "== 5/5 Conferência"
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8000/health > /dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:8000/health && echo
docker compose ps
echo "Atualizado. Se algo deu errado, veja docs/IMPLANTACAO.md, seção 'Voltar a versão anterior'."
