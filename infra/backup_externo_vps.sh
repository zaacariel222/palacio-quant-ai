#!/usr/bin/env bash
# Backup externo EXPERIMENTAL que roda na própria VPS, sem o PC do fundador. NÃO INSTALADO.
# Documentação: docs/finalizacao/BACKUP_24H.md   Testes: tests/test_backup_externo_vps.py
#
#   backup_externo_vps.sh                      cifra e envia (lê as fontes; não altera nada nelas)
#   backup_externo_vps.sh restaurar ORIGEM NOVA_PASTA [CARIMBO]   fora da VPS, com a chave privada
#
# A VPS só tem a chave PÚBLICA: nada do que sai dela pode ser decifrado por ela. O script nunca apaga no destino
# (retenção é do provedor). Configuração: variáveis de ambiente ou o arquivo $PALACIO_BKP_CONF.
set -Eeuo pipefail
umask 077

CONF="${PALACIO_BKP_CONF:-/etc/palacio-backup.conf}"
# shellcheck disable=SC1090
if [ -f "$CONF" ]; then . "$CONF"; fi

: "${DESTINO:=}"                 # dir:/caminho  ou  rclone:remoto:balde/prefixo
: "${CHAVE_PUBLICA:=}"           # arquivo .asc com a chave PÚBLICA
: "${ITENS:=}"                   # lista própria de fontes (padrão: a embutida abaixo)
: "${RAIZ:=}"                    # prefixo das fontes (testes)
: "${GRUPOS:=banco contas pesquisa sombras historico config}"   # "mercado" é pesado: rodar à parte, por mês
: "${INCLUIR_SEGREDOS:=0}"       # 1 só com autorização do dono
: "${MAX_HORAS:=30}"             # idade máxima dos backups "novo"
: "${PULAR_HORAS:=0}"            # não repete se já houve envio completo há menos que isto
: "${TENTATIVAS:=3}"
: "${ESPERA:=30}"
: "${ESTADO_DIR:=/var/lib/palacio-backup}"
: "${HC_URL:=}"                  # monitor externo de ausência (dead man switch)
: "${HC_URL_RESTAURO:=}"
: "${ALERTA_CMD:=}"              # comando que recebe o texto do alerta como último argumento
: "${PYTHON:=python3}"
: "${RCLONE_OPTS:=}"

posix() { if [ -n "$1" ] && command -v cygpath >/dev/null 2>&1; then cygpath -u "$1"; else printf '%s' "$1"; fi; }
agora() { date -u +%FT%TZ; }
sha() { sha256sum < "$1" | cut -d' ' -f1; }
ping_hc() {  # url [texto]; falha do monitor nunca derruba o backup
  [ -n "$1" ] || return 0
  curl -fsS -m 15 --retry 3 -o /dev/null --data-raw "${2:-}" "$1" 2>/dev/null || echo "$(agora) aviso: monitor externo inacessível" >&2
}
sqlite_copia() {  # origem destino: cópia consistente de banco em uso + integrity_check
  "$PYTHON" -c '
import pathlib, sqlite3, sys
o = sqlite3.connect(pathlib.Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)
d = sqlite3.connect(sys.argv[2])
o.backup(d)
ok = d.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
d.close(); o.close()
sys.exit(0 if ok else 1)' "$1" "$2"
}
sqlite_confere() {
  "$PYTHON" -c '
import pathlib, sqlite3, sys
c = sqlite3.connect(pathlib.Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)
ok = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
c.close(); sys.exit(0 if ok else 1)' "$1"
}

# ---------------------------------------------------------------- restauração
if [ "${1:-}" = "restaurar" ]; then
  origem=$(posix "${2:?informe a pasta com os arquivos baixados}")
  nova=$(posix "${3:?informe uma pasta nova para restaurar}")
  ts="${4:-}"
  if [ -z "$ts" ]; then   # o conjunto COMPLETO mais novo
    for i in "$origem"/*-INDICE.txt; do
      if [ -f "$i" ] && grep -qx '# status ok' "$i"; then ts=$(basename "$i" -INDICE.txt); fi
    done
  fi
  [ -n "$ts" ] && [ -f "$origem/$ts-INDICE.txt" ] || { echo "nenhum conjunto completo em $origem" >&2; exit 1; }
  if [ -d "$nova" ] && [ -n "$(ls -A "$nova")" ]; then echo "a pasta de restauração não está vazia: $nova" >&2; exit 1; fi
  mkdir -p "$nova"
  grep -v '^#' "$origem/$ts-INDICE.txt" | (cd "$origem" && sha256sum -c --quiet -) || { echo "arquivo cifrado ausente ou alterado" >&2; exit 1; }
  while read -r _ arq; do
    grupo=${arq#"$ts"-}; grupo=${grupo%%.*}
    mkdir -p "$nova/$grupo"
    gpg --quiet --decrypt "$origem/$arq" | tar -xzf - -C "$nova/$grupo"
    (cd "$nova/$grupo" && sha256sum -c --quiet MANIFEST.sha256) || { echo "conteúdo de $grupo não confere" >&2; exit 1; }
    while IFS= read -r -d '' b; do
      sqlite_confere "$b" || { echo "banco SQLite corrompido em $grupo" >&2; exit 1; }
    done < <(find "$nova/$grupo" -type f \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' \) -print0)
    echo "restaurado e conferido: $grupo"
  done < <(grep -v '^#' "$origem/$ts-INDICE.txt")
  ping_hc "$HC_URL_RESTAURO" "restauração ok $ts"
  echo "restauração completa: $ts"
  exit 0
fi

# ---------------------------------------------------------------- envio
# grupo  tipo  caminho (aceita curinga)
#   novo   = o mais recente, obrigatório e com no máximo MAX_HORAS
#   ultimo = o mais recente, opcional        obrig = tudo, obrigatório        opc = tudo, se existir
itens_padrao() { cat <<'FIM'
banco     novo   /opt/palacio-quant-ai/backups/palacio-*.dump
contas    novo   /opt/palacio-quant-ai/backups/contas/contas-*.tar.gz
pesquisa  novo   /var/lib/docker/volumes/deploy_backups/_data/palacio-preservacao-*.tar.gz
pesquisa  novo   /var/lib/docker/volumes/deploy_backups/_data/palacio-preservacao-*.manifest.json
sombras   obrig  /var/lib/palacio-fase24/v3/sombra/registro
sombras   opc    /var/lib/palacio-fase24/v3/sombra/execucoes.log
sombras   obrig  /var/lib/palacio-fase24/codigo
sombras   obrig  /var/lib/palacio-v4/sombra_b/registro
sombras   opc    /var/lib/palacio-v4/sombra_b/execucoes.log
sombras   obrig  /var/lib/palacio-v4/codigo*
sombras   obrig  /var/lib/palacio-24k/sombra_nucleo
sombras   obrig  /var/lib/palacio-24k/codigo
historico opc    /var/lib/palacio-estrategias
historico ultimo /var/lib/palacio-exportacoes/sinais_*
historico opc    /var/lib/palacio-laboratorio/dados
historico opc    /var/lib/palacio-v4/integridade
historico opc    /var/lib/palacio-v4/saida
historico opc    /var/lib/palacio-fase24/saida
historico opc    /var/lib/docker/volumes/palacio-quant-ai_palacio-data/_data/sombra.db
historico opc    /var/lib/docker/volumes/palacio-quant-ai_palacio-data/_data/relatorios_manha
config    obrig  /etc/systemd/system/palacio-*
config    obrig  /etc/cron.d/palacio-*
config    opc    /usr/local/bin/palacio-*
config    obrig  /opt/palacio-quant-ai/docker-compose.yml
config    obrig  /opt/palacio-quant-ai/infra
config    opc    /opt/palacio-quant-ai/config
config    obrig  /opt/palacio-quant-ai/research/fase063/deploy/configs.json
config    opc    /opt/palacio-quant-ai/frontend-build
mercado   opc    /var/lib/palacio-fase24/v3/sombra/dados
mercado   opc    /var/lib/palacio-fase24/v3/d1
mercado   opc    /var/lib/palacio-fase24/v3/h4
mercado   opc    /var/lib/palacio-fase24/dados
mercado   opc    /var/lib/palacio-fase24/dados4h
mercado   opc    /var/lib/palacio-v4/sombra_b/dados
mercado   opc    /var/lib/palacio-v4/dados
mercado   opc    /var/lib/palacio-fase22
segredos  obrig  /opt/palacio-quant-ai/.env
segredos  opc    /root/palacio-*.env
segredos  opc    /root/palacio-*chave
segredos  opc    /root/palacio-testnet*.sh
FIM
}

PROBLEMAS=()
AVISADO=0
FIM_OK=0
TRAVA=""
W=""
alertar() {
  local texto
  texto="Backup externo com FALHA: $(printf '%s; ' "$@")"
  AVISADO=1
  echo "$(agora) $texto" >&2
  echo "$(agora) $texto" >> "$ESTADO_DIR/backup.log" 2>/dev/null || true
  ping_hc "${HC_URL:+$HC_URL/fail}" "$texto"
  # shellcheck disable=SC2086
  if [ -n "$ALERTA_CMD" ]; then $ALERTA_CMD "$texto" || echo "$(agora) aviso: ALERTA_CMD falhou" >&2; fi
}
sair() {
  local c=$?
  if [ -n "$W" ]; then rm -rf "$W"; fi
  if [ -n "$TRAVA" ]; then rm -rf "$TRAVA"; fi
  if [ "$FIM_OK" = 0 ] && [ "$AVISADO" = 0 ] && [ "$c" != 0 ]; then alertar "execução interrompida (código $c)"; fi
}
trap sair EXIT
trap 'exit 130' INT TERM HUP

ESTADO_DIR=$(posix "$ESTADO_DIR"); mkdir -p "$ESTADO_DIR"
[ -n "$DESTINO" ] || { alertar "DESTINO não configurado"; exit 2; }
CHAVE_PUBLICA=$(posix "$CHAVE_PUBLICA"); RAIZ=$(posix "$RAIZ")
[ -f "$CHAVE_PUBLICA" ] || { alertar "chave pública não encontrada"; exit 2; }
if grep -q 'PRIVATE KEY' "$CHAVE_PUBLICA"; then alertar "a chave configurada é PRIVADA; ela não pode ficar na VPS"; exit 2; fi
case "$DESTINO" in
  dir:*) pasta=$(posix "${DESTINO#dir:}"); mkdir -p "$pasta" || { alertar "destino inacessível"; exit 2; } ;;
  rclone:*) command -v rclone >/dev/null 2>&1 || { alertar "rclone não instalado"; exit 2; } ;;
  *) alertar "DESTINO inválido (use dir: ou rclone:)"; exit 2 ;;
esac

# uma execução por vez (trava de processo morto é retomada)
if ! mkdir "$ESTADO_DIR/trava" 2>/dev/null; then
  dono=$(cat "$ESTADO_DIR/trava/pid" 2>/dev/null || true)
  if [ -n "$dono" ] && kill -0 "$dono" 2>/dev/null; then echo "outra execução em andamento"; FIM_OK=1; exit 0; fi
  echo "$(agora) execução anterior morreu no meio; retomando" | tee -a "$ESTADO_DIR/backup.log"
  rm -rf "$ESTADO_DIR/trava"; mkdir "$ESTADO_DIR/trava"
fi
TRAVA="$ESTADO_DIR/trava"; echo $$ > "$TRAVA/pid"

if [ "$PULAR_HORAS" -gt 0 ] && [ -n "$(find "$ESTADO_DIR" -maxdepth 1 -name ultimo_ok -mmin "-$((PULAR_HORAS * 60))")" ]; then
  FIM_OK=1; exit 0
fi

ping_hc "${HC_URL:+$HC_URL/start}"
W=$(mktemp -d)
export GNUPGHOME="$W/gnupg"; mkdir -p "$GNUPGHOME"
TS=$(date -u +%Y%m%dT%H%M%SZ)

copiar_arquivo() {  # origem destino grupo
  local base=${1##*/}
  case "$base" in *-wal|*-shm|*-journal|*.parcial|*.pyc) return 0 ;; esac
  if [ "$3" != segredos ]; then
    case "$base" in .env|.env.*|*.env|*chave*|*.key|*.pem) return 0 ;; esac
  fi
  mkdir -p "$(dirname "$2")"
  case "$base" in
    *.db|*.sqlite|*.sqlite3) sqlite_copia "$1" "$2" || { PROBLEMAS+=("banco SQLite ilegível ou corrompido: $1"); rm -f "$2"; } ;;
    *) cp -p "$1" "$2" || PROBLEMAS+=("não foi possível ler: $1") ;;
  esac
}
copiar() {  # caminho destino grupo
  local f
  if [ -d "$1" ]; then
    while IFS= read -r -d '' f; do copiar_arquivo "$f" "$2${f#"$1"}" "$3"; done < <(find "$1" -type f -print0)
  elif [ -f "$1" ]; then copiar_arquivo "$1" "$2" "$3"
  fi
}

if [ -n "$ITENS" ]; then cp "$(posix "$ITENS")" "$W/itens"; else itens_padrao > "$W/itens"; fi
grupos="$GRUPOS"
if [ "$INCLUIR_SEGREDOS" = 1 ]; then grupos="$grupos segredos"; fi

while read -r grupo tipo caminho <&3; do
  case "$grupo" in ''|'#'*) continue ;; esac
  case " $grupos " in *" $grupo "*) ;; *) continue ;; esac
  if [ "$grupo" = segredos ] && [ "$INCLUIR_SEGREDOS" != 1 ]; then continue; fi
  caminho=${caminho%$'\r'}
  achados=$(compgen -G "$RAIZ$caminho" | LC_ALL=C sort || true)
  case "$tipo" in novo|ultimo) achados=$(printf '%s' "$achados" | tail -n 1) ;; esac
  if [ -z "$achados" ]; then
    case "$tipo" in novo|obrig) PROBLEMAS+=("ausente: $caminho") ;; esac
    continue
  fi
  while IFS= read -r a; do
    if [ "$tipo" = novo ]; then   # nome na raiz do grupo: mesmo leiaute que ensaio_restauracao.py espera
      if [ -n "$(find "$a" -maxdepth 0 -mmin "+$((MAX_HORAS * 60))")" ]; then PROBLEMAS+=("velho (mais de ${MAX_HORAS} h): $caminho"); fi
      copiar "$a" "$W/st/$grupo/${a##*/}" "$grupo"
    else
      copiar "$a" "$W/st/$grupo/${a#"$RAIZ"/}" "$grupo"
    fi
  done <<< "$achados"
done 3< "$W/itens"

mandar() {  # arquivo nome
  local t
  for ((t = 1; t <= TENTATIVAS; t++)); do
    case "$DESTINO" in
      dir:*)
        if [ ! -e "$pasta/$2" ] && cp "$1" "$pasta/$2.parcial" && [ "$(sha "$pasta/$2.parcial")" = "$(sha "$1")" ] \
            && mv "$pasta/$2.parcial" "$pasta/$2"; then return 0; fi
        rm -f "$pasta/$2.parcial" ;;
      rclone:*)
        # credencial só de gravação não lista: sem consulta prévia; o rclone confere o hash do envio
        # shellcheck disable=SC2086
        if rclone copyto --no-check-dest $RCLONE_OPTS "$1" "${DESTINO#rclone:}/$2"; then return 0; fi ;;
    esac
    if [ "$t" -lt "$TENTATIVAS" ]; then sleep "$ESPERA"; fi
  done
  return 1
}

mkdir -p "$W/out"
: > "$W/indice"
for grupo in $grupos; do
  [ -d "$W/st/$grupo" ] || continue
  (cd "$W/st/$grupo" && find . -type f ! -name MANIFEST.sha256 -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum > MANIFEST.sha256)
  nome="$TS-$grupo.tar.gz.gpg"
  if ! tar -czf - -C "$W/st/$grupo" . | gpg --batch --no-tty --quiet --trust-model always \
        --recipient-file "$CHAVE_PUBLICA" --encrypt --output "$W/out/$nome"; then
    PROBLEMAS+=("falha ao cifrar $grupo"); continue
  fi
  if mandar "$W/out/$nome" "$nome"; then echo "$(sha "$W/out/$nome")  $nome" >> "$W/indice"
  else PROBLEMAS+=("falha no envio de $grupo"); fi
  rm -f "$W/out/$nome"
  rm -rf "${W:?}/st/$grupo"
done
[ -s "$W/indice" ] || PROBLEMAS+=("nada foi enviado")

# o índice vai por último: conjunto sem índice, ou "incompleto", não conta como backup
estado=ok; if [ "${#PROBLEMAS[@]}" -gt 0 ]; then estado=incompleto; fi
{ echo "# status $estado"; cat "$W/indice"; } > "$W/indice.final"
mandar "$W/indice.final" "$TS-INDICE.txt" || PROBLEMAS+=("falha no envio do índice")

if [ "${#PROBLEMAS[@]}" -gt 0 ]; then alertar "${PROBLEMAS[@]}"; exit 1; fi
printf '{"em":"%s","conjunto":"%s","grupos":%s}\n' "$(agora)" "$TS" "$(wc -l < "$W/indice" | tr -d ' ')" > "$ESTADO_DIR/concluido.json"
touch "$ESTADO_DIR/ultimo_ok"
echo "$(agora) ok $TS" >> "$ESTADO_DIR/backup.log"
FIM_OK=1
ping_hc "$HC_URL" "ok $TS"
echo "backup externo completo: $TS"
