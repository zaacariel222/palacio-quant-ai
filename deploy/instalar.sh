#!/usr/bin/env bash
# Prepara um servidor Ubuntu 24.04 novo para o PALÁCIO QUANT AI (só simulação).
# Rode como root, uma vez, dentro da pasta do projeto:   bash deploy/instalar.sh
# Pode ser repetido sem estragar nada: o que já existe é mantido (inclusive o .env).
set -euo pipefail
cd "$(dirname "$0")/.."

[ "$(id -u)" = 0 ] || { echo "Rode como root (ou com sudo)." >&2; exit 1; }
grep -q 'VERSION_ID="24.04"' /etc/os-release || echo "AVISO: testado para Ubuntu 24.04; este servidor é outro." >&2

echo "== 1/6 Atualizando o sistema e instalando Docker (pacotes oficiais do Ubuntu)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -yq
apt-get install -yq git curl openssl ufw unattended-upgrades docker.io docker-compose-v2 docker-buildx
systemctl enable --now docker
dpkg-reconfigure -f noninteractive unattended-upgrades   # atualizações de segurança automáticas

echo "== 2/6 Firewall: só SSH, HTTP e HTTPS"
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo "== 3/6 Memória de reserva (swap de 4 GB), evita falha ao montar o site em servidores de 2 GB"
if ! swapon --show | grep -q .; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "== 4/6 Arquivo .env"
if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 24)/" .env
  echo "Criado .env com senha do banco gerada. Complete os outros campos (veja docs/IMPLANTACAO.md)."
else
  echo ".env já existe: mantido."
fi
chmod 600 .env

echo "== 5/6 Pasta de backups"
mkdir -p backups

echo "== 6/6 Conferência do .env"
bash deploy/conferir-env.sh || {
  echo
  echo "Edite o .env (nano .env), depois rode:  bash deploy/conferir-env.sh  e  docker compose up -d --build"
  exit 0
}
echo "Tudo pronto. Para ligar:  docker compose up -d --build"
