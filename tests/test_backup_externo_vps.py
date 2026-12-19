"""Backup externo que roda na VPS (infra/backup_externo_vps.sh): destino falso, chave descartável, dados fictícios.

Precisa de bash e gpg (presentes no CI Linux e no Git para Windows). Sem eles o teste FALHA, não é pulado.
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "infra" / "backup_externo_vps.sh"
MARCA = "CONTEUDO-FICTICIO-QUE-NAO-PODE-SAIR-EM-CLARO"


def _bash() -> str:
    if os.name == "nt":  # nunca o bash do WSL em System32
        return next(str(p / "bin" / "bash.exe") for p in Path(shutil.which("git")).resolve().parents
                    if (p / "bin" / "bash.exe").exists() and (p / "cmd").is_dir())
    return "bash"


def _sh(env: dict, comando: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([_bash(), "-c", comando, "sh", *args], env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)


@pytest.fixture(scope="module")
def chaves(tmp_path_factory):
    """Par descartável. Pasta curta: o socket do gpg-agent tem limite de tamanho de caminho."""
    import tempfile
    casa = Path(tempfile.mkdtemp(prefix="gk"))
    env = {**os.environ, "CASA": casa.as_posix()}
    prep = 'export GNUPGHOME="$(command -v cygpath >/dev/null && cygpath -u "$CASA" || echo "$CASA")"; '
    r = _sh(env, prep + 'gpg --batch --pinentry-mode loopback --passphrase "" '
                        '--quick-gen-key teste@exemplo.invalid rsa3072 encr never '
                        '&& gpg --batch --armor --export > "$GNUPGHOME/pub.asc"')
    assert r.returncode == 0, r.stderr
    yield casa, prep
    _sh(env, prep + "gpgconf --kill all")
    shutil.rmtree(casa, ignore_errors=True)


@pytest.fixture
def cena(tmp_path, chaves):
    casa, prep = chaves
    raiz, destino, estado = tmp_path / "vps", tmp_path / "destino", tmp_path / "estado"

    def grava(rel, texto=MARCA):
        p = raiz / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
        return p

    velho = grava("dumps/palacio-20000101T000000Z.dump", "antigo")
    os.utime(velho, (time.time() - 90 * 3600,) * 2)
    grava("dumps/palacio-20261219T140000Z.dump")
    grava("sombra/registro/dia.jsonl")
    grava("sombra/.env", "SENHA=nao-pode-ir")
    grava("sombra/api.key", "nao-pode-ir")
    db = sqlite3.connect(raiz / "sombra" / "sombra.db")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE t(v)")
    db.execute("INSERT INTO t VALUES (?)", (MARCA,))
    db.commit()  # fica aberto: a cópia tem de pegar o que ainda está no WAL
    grava("segredo/.env", "CHAVE=" + MARCA)
    itens = tmp_path / "itens"
    itens.write_text("banco novo /dumps/palacio-*.dump\nsombras obrig /sombra\nsegredos obrig /segredo/.env\n",
                     encoding="utf-8")
    alerta = tmp_path / "alerta.sh"
    alerta.write_text('printf "%s\\n" "$1" >> "$ALERTAS"\n', encoding="utf-8", newline="\n")
    env = {
        **os.environ,
        "PALACIO_BKP_CONF": (tmp_path / "sem.conf").as_posix(),
        "DESTINO": "dir:" + destino.as_posix(),
        "CHAVE_PUBLICA": (casa / "pub.asc").as_posix(),
        "ITENS": itens.as_posix(),
        "RAIZ": raiz.as_posix(),
        "GRUPOS": "banco sombras",
        "ESTADO_DIR": estado.as_posix(),
        "ALERTA_CMD": "bash " + alerta.as_posix(),
        "ALERTAS": (tmp_path / "alertas.txt").as_posix(),
        "PYTHON": Path(sys.executable).as_posix(),
        "TENTATIVAS": "1",
        "ESPERA": "0",
        "HC_URL": "",
        "HC_URL_RESTAURO": "",
        "INCLUIR_SEGREDOS": "0",
        "CASA": casa.as_posix(),
    }
    yield {"env": env, "raiz": raiz, "destino": destino, "estado": estado, "tmp": tmp_path, "prep": prep}
    db.close()


def _enviar(c, **extra):
    return _sh({**c["env"], **extra}, 'exec bash "$1"', SCRIPT.as_posix())


def _restaurar(c, pasta):
    return _sh(c["env"], c["prep"] + 'exec bash "$1" restaurar "$2" "$3"', SCRIPT.as_posix(),
               c["destino"].as_posix(), pasta.as_posix())


def _alertas(c) -> str:
    p = c["tmp"] / "alertas.txt"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def test_envia_cifrado_e_restaura(cena):
    r = _enviar(cena)
    assert r.returncode == 0, r.stderr
    nomes = sorted(p.name for p in cena["destino"].iterdir())
    assert [n.split("-", 1)[1] for n in nomes] == ["INDICE.txt", "banco.tar.gz.gpg", "sombras.tar.gz.gpg"]
    assert all(MARCA.encode() not in p.read_bytes() for p in cena["destino"].iterdir())
    assert (cena["estado"] / "concluido.json").exists() and not _alertas(cena)

    volta = cena["tmp"] / "volta"
    r = _restaurar(cena, volta)
    assert r.returncode == 0, r.stderr
    assert (volta / "banco" / "palacio-20261219T140000Z.dump").read_text(encoding="utf-8") == MARCA
    assert not (volta / "banco" / "palacio-20000101T000000Z.dump").exists()
    assert (volta / "sombras" / "sombra" / "registro" / "dia.jsonl").read_text(encoding="utf-8") == MARCA
    db = sqlite3.connect(volta / "sombras" / "sombra" / "sombra.db")
    assert db.execute("SELECT v FROM t").fetchone() == (MARCA,)
    db.close()
    assert not list(volta.rglob(".env")) and not list(volta.rglob("*.key"))
    assert _restaurar(cena, volta).returncode != 0  # nunca restaura por cima


def test_segredos_so_quando_pedido(cena):
    r = _enviar(cena, INCLUIR_SEGREDOS="1")
    assert r.returncode == 0, r.stderr
    assert len(list(cena["destino"].glob("*-segredos.tar.gz.gpg"))) == 1


def test_fonte_ausente_ou_velha_alerta_e_nao_conta(cena):
    for p in (cena["raiz"] / "dumps").glob("palacio-2026*"):
        p.unlink()
    r = _enviar(cena)
    assert r.returncode == 1
    assert "velho" in _alertas(cena)
    indice = next(cena["destino"].glob("*-INDICE.txt")).read_text(encoding="utf-8")
    assert indice.startswith("# status incompleto")
    assert not (cena["estado"] / "concluido.json").exists()
    assert _restaurar(cena, cena["tmp"] / "volta").returncode != 0

    shutil.rmtree(cena["raiz"] / "dumps")
    time.sleep(1.1)
    assert _enviar(cena).returncode == 1
    assert "ausente" in _alertas(cena)


def test_destino_quebrado_alerta(cena):
    cena["destino"].write_text("é um arquivo, não uma pasta", encoding="utf-8")
    assert _enviar(cena).returncode != 0
    assert "destino" in _alertas(cena)
    assert not (cena["estado"] / "concluido.json").exists()


def test_retoma_apos_processo_morto(cena):
    trava = cena["estado"] / "trava"
    trava.mkdir(parents=True)
    (trava / "pid").write_text("999999999\n", encoding="utf-8", newline="\n")
    r = _enviar(cena)
    assert r.returncode == 0, r.stderr
    assert "retomando" in r.stdout and not trava.exists()


def test_arquivo_cifrado_alterado_e_recusado(cena):
    assert _enviar(cena).returncode == 0
    alvo = next(cena["destino"].glob("*-banco.tar.gz.gpg"))
    alvo.write_bytes(alvo.read_bytes()[:-10])
    r = _restaurar(cena, cena["tmp"] / "volta")
    assert r.returncode != 0 and "alterado" in r.stderr


def test_recusa_chave_privada_na_vps(cena):
    ruim = cena["tmp"] / "priv.asc"
    ruim.write_text("-----BEGIN PGP PRIVATE KEY BLOCK-----\n", encoding="utf-8")
    assert _enviar(cena, CHAVE_PUBLICA=ruim.as_posix()).returncode != 0
    assert "PRIVADA" in _alertas(cena)
    assert not cena["destino"].exists()
