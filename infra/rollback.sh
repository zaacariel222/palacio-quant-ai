#!/usr/bin/env bash
# VOLTAR para a versão anterior. É o passo a passo do Rollback de docs/finalizacao/PACOTE_IMPLANTACAO.md e o CI o
# executa (infra/ensaio_rollback/). Rodar na raiz do repositório, na versão ATUAL, por quem opera o Docker:
#
#   bash infra/rollback.sh                                  para, reverte os bancos, confere e só então sobe a antiga
#   bash /root/rollback/rollback.sh --voltar-atual          depois de uma falha: tira a barreira e religa a atual
#
# Variáveis: PALACIO_RELEASE (etiqueta da imagem ANTIGA, padrão pre-final), PALACIO_FRONT_RELEASE (idem, frontend),
# VERSAO_ANTIGA (commit, padrão 82f58e3), GUARDA (pasta fora do repositório, padrão /root/rollback),
# ACEITAR_CONTA_PARADA=1 (seguir mesmo com conta que ficará parada), COMPOSE_EXTRA (arquivos a mais; usado no ensaio),
# REVERSOR_ARGS (argumentos a mais do `docker run` do reversor; usado no ensaio).
#
# As chaves fazem o bash ler o arquivo inteiro antes de executar: o `git checkout` remove este script no meio.
{
set -euo pipefail

VERSAO_ANTIGA=${VERSAO_ANTIGA:-82f58e3}
ANTIGA_TAG=${PALACIO_RELEASE:-pre-final}
ANTIGA_FRONT=${PALACIO_FRONT_RELEASE:-pre-final}
export PALACIO_RELEASE=$ANTIGA_TAG PALACIO_FRONT_RELEASE=$ANTIGA_FRONT
GUARDA=${GUARDA:-/root/rollback}
PASTA=/app/data/contas/testnet
MODO=${1:-voltar-antiga}
INICIO=$(date +%s.%N)

passo() { echo "$(awk -v a="$INICIO" -v b="$(date +%s.%N)" 'BEGIN { printf "[t+%6.1fs]", b - a }') $*"; }
erro() { echo "ERRO: $*" >&2; }
morrer() { erro "$*"; exit 1; }

ARQUIVOS=()
for f in docker-compose.yml infra/docker-compose.vps.yml infra/docker-compose.frontend.yml \
         infra/docker-compose.sombra.yml infra/docker-compose.release.yml ${COMPOSE_EXTRA:-}; do
  ARQUIVOS+=(-f "$f")
done
dc() { docker compose "${ARQUIVOS[@]}" "$@"; }
conteiner() { dc ps -aq "$1" | head -1; }
etiqueta() {
  local c imagem
  c=$(conteiner "$1")
  [ -n "$c" ] || return 0
  imagem=$(docker inspect -f '{{.Config.Image}}' "$c")
  case $imagem in *:*) echo "${imagem##*:}" ;; *) echo latest ;; esac
}

esperar() {  # $1 = nome, resto = comando; "/health não voltar em 5 min" interrompe
  local nome=$1 limite
  limite=$(( $(date +%s) + 300 ))
  shift
  until "$@" > /dev/null 2>&1; do
    [ "$(date +%s)" -lt "$limite" ] || morrer "$nome não respondeu em 5 min"
    sleep 2
  done
  passo "$nome respondendo"
}

reversor() {  # $1 = etiqueta da imagem, resto = opções do reversor
  local tag=$1
  shift
  # shellcheck disable=SC2086
  docker run --rm --name palacio-reversor --network none ${REVERSOR_ARGS:-} -v "$VOLUME":/app/data \
    -v "$GUARDA/reverter_execucoes.py":/tmp/reverter.py:ro --entrypoint python "palacio-quant-ai:$tag" \
    -u /tmp/reverter.py "$PASTA" "$@"
}

subir() {  # $1 = etiqueta do backend, $2 = do frontend
  export PALACIO_RELEASE=$1 PALACIO_FRONT_RELEASE=$2
  dc up -d --no-build --no-deps api
  esperar api dc exec -T api python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=4)"
  local outros=(worker)
  [ -z "$(conteiner telegram)" ] || outros+=(telegram)
  dc up -d --no-build --no-deps "${outros[@]}"
  esperar worker dc exec -T worker python -m palacio healthcheck
  [ -z "$(conteiner frontend)" ] || dc up -d --no-build --no-deps frontend
  dc up -d --no-build --no-deps backup-contas
}

[ "$MODO" = "voltar-antiga" ] || [ "$MODO" = "--voltar-atual" ] || morrer "opção desconhecida: $MODO"
[ -f docker-compose.yml ] || morrer "rode na raiz do repositório"

# guardar fora do repositório o que não existe na versão antiga
mkdir -p "$GUARDA"
[ "$0" -ef "$GUARDA/rollback.sh" ] || cp "$0" "$GUARDA/rollback.sh"
for f in infra/reverter_execucoes.py infra/docker-compose.release.yml; do
  if git ls-files --error-unmatch "$f" > /dev/null 2>&1; then cp "$f" "$GUARDA/"; fi
  [ -f "$GUARDA/$(basename "$f")" ] || morrer "falta $f (nem no repositório nem em $GUARDA)"
done
[ -f infra/docker-compose.release.yml ] || cp "$GUARDA/docker-compose.release.yml" infra/
antiga=$(git rev-parse --verify "$VERSAO_ANTIGA^{commit}") || morrer "commit $VERSAO_ANTIGA não encontrado"
[ "$(git rev-parse HEAD)" = "$antiga" ] || git rev-parse HEAD > "$GUARDA/commit_atual"

# volume e imagens em uso, lidos dos contêineres (com o volume errado se reverteria uma pasta vazia)
w=$(conteiner worker)
if [ -n "$w" ]; then
  docker inspect -f '{{range .Mounts}}{{if eq .Destination "/app/data"}}{{.Name}}{{end}}{{end}}' "$w" > "$GUARDA/volume"
  atual=$(etiqueta worker)  # numa implantação interrompida, a api pode ainda ser a antiga
  [ "$atual" != "$ANTIGA_TAG" ] || atual=$(etiqueta api)
  front=$(etiqueta frontend)
  if [ -n "$atual" ] && [ "$atual" != "$ANTIGA_TAG" ]; then
    echo "$atual" > "$GUARDA/imagem_atual"
    echo "${front:-$ANTIGA_FRONT}" > "$GUARDA/imagem_front_atual"
  fi
fi
VOLUME=$(cat "$GUARDA/volume") || morrer "não achei o contêiner do trabalhador nem o volume guardado"
docker volume inspect "$VOLUME" > /dev/null || morrer "volume $VOLUME não existe"
[ -f "$GUARDA/imagem_atual" ] || morrer "não sei a etiqueta da versão atual (grave-a em $GUARDA/imagem_atual)"
ATUAL_TAG=$(cat "$GUARDA/imagem_atual")
ATUAL_FRONT=$(cat "$GUARDA/imagem_front_atual")
docker image inspect "palacio-quant-ai:$ANTIGA_TAG" "palacio-quant-ai:$ATUAL_TAG" > /dev/null || morrer "imagem ausente"

parar() {
  passo "parando quem grava nos bancos"
  dc stop api worker telegram backup-contas
  [ -z "$(docker ps -q --filter "volume=$VOLUME")" ] || morrer "ainda há contêiner usando o volume $VOLUME"
}

if [ "$MODO" = "--voltar-atual" ]; then
  parar
  reversor "$ATUAL_TAG" --liberar || morrer "não consegui tirar a barreira"
  commit=$(cat "$GUARDA/commit_atual")
  if [ "$(git rev-parse HEAD)" != "$commit" ]; then
    rm -f infra/docker-compose.release.yml
    git checkout --quiet "$commit"
  fi
  subir "$ATUAL_TAG" "$ATUAL_FRONT"
  passo "VERSÃO ATUAL RELIGADA ($ATUAL_TAG)"
  exit 0
fi

# o checkout precisa ser possível ANTES de parar qualquer coisa (nunca reset --hard nem clean)
conflito=$(comm -12 <(git diff --name-only HEAD | sort) <(git diff --name-only HEAD "$antiga" | sort))
[ -z "$conflito" ] || morrer "arquivos modificados no servidor impedem o checkout: $conflito"

parar
passo "revertendo os bancos Testnet"
opcoes=()
[ "${ACEITAR_CONTA_PARADA:-0}" != 1 ] || opcoes=(--aceitar-conta-parada)
codigo=0
reversor "$ANTIGA_TAG" "${opcoes[@]}" || codigo=$?
if [ "$codigo" = 0 ]; then reversor "$ANTIGA_TAG" --verificar || codigo=$?; fi
if [ "$codigo" != 0 ]; then
  erro "reversão NÃO concluída (código $codigo). A versão antiga NÃO foi iniciada."
  erro "Tudo está parado, inclusive o stop-loss. Religue já a versão atual: bash $GUARDA/rollback.sh --voltar-atual"
  exit "$codigo"
fi

passo "bancos conferidos; trocando o código para $VERSAO_ANTIGA"
[ "$(git rev-parse HEAD)" = "$antiga" ] || git checkout --quiet "$antiga"
cp "$GUARDA/docker-compose.release.yml" infra/
subir "$ANTIGA_TAG" "$ANTIGA_FRONT"
passo "ROLLBACK CONCLUÍDO ($ANTIGA_TAG, $VERSAO_ANTIGA)"
exit 0
}
