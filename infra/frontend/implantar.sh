#!/usr/bin/env bash
# Monta o contexto do frontend na VPS e (re)constrói o contêiner. Não publica nada: a porta fica em 127.0.0.1.
# Uso: infra/frontend/implantar.sh /caminho/frontend-COMMIT.tar
# Arquivos do Lovable que não estão em nenhuma branch (ex.: o logo) ficam em $FRONT_EXTRAS (padrão /root/frontend-extras).
set -euo pipefail
cd "$(dirname "$0")/../.."
TAR=${1:?informe o pacote do frontend (git archive do commit aprovado)}
rm -rf frontend-build && mkdir -p frontend-build/fonte frontend-build/muse frontend-build/l5e
tar -xf "$TAR" -C frontend-build/fonte
git fetch -q origin muse/3d-assets
git archive origin/muse/3d-assets | tar -x -C frontend-build/muse
python3 infra/frontend/mapear_modelos.py frontend-build/fonte frontend-build/muse frontend-build/l5e "${FRONT_EXTRAS:-/root/frontend-extras}"
rm -rf frontend-build/muse
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml build frontend
docker compose -f docker-compose.yml -f infra/docker-compose.vps.yml -f infra/docker-compose.frontend.yml up -d frontend
