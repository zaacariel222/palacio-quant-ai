#!/usr/bin/env bash
# Baixa os pacotes originais (CC0) das fontes oficiais.
# Uso: bash scripts/fetch-assets.sh [diretorio-destino]
set -euo pipefail
DEST="${1:-downloads}"
mkdir -p "$DEST"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

kenney() {
  local pack="$1"
  local id
  id=$(python3 -c "import binascii; print(binascii.hexlify('assets/$pack'.encode()).decode())")
  local url
  url=$(curl -sL -A "$UA" -e "https://kenney.nl/assets/$pack" "https://kenney.nl/download-link/$id" \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['url'])")
  echo "Baixando Kenney $pack..."
  curl -sL -A "$UA" -o "$DEST/kenney_$pack.zip" "$url"
}

kenney furniture-kit
kenney nature-kit
kenney car-kit
kenney city-kit-commercial

echo "Quaternius (itch.io): baixe manualmente os pacotes gratuitos Standard:"
echo "  - https://quaternius.itch.io/universal-animation-library"
echo "  - https://quaternius.itch.io/universal-animation-library-2"
echo "  - https://quaternius.itch.io/universal-base-characters"
echo "Depois rode: node scripts/build-assets.mjs"
