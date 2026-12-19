"""infra/copia_externa.ps1 contra um "servidor" falso local (pasta + ssh/scp substituídos). Sem rede."""
import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "infra" / "copia_externa.ps1"
pytestmark = pytest.mark.skipif(os.name != "nt" or not shutil.which("powershell"), reason="exige Windows PowerShell")

SERVIDOR = "root@servidor-falso.invalid"
ORIGENS = {"banco": "opt/palacio-quant-ai/backups", "contas": "opt/palacio-quant-ai/backups/contas",
           "pesquisa": "var/lib/docker/volumes/deploy_backups/_data"}

SSH_FALSO = r"""
if ($env:FAKE_FORA) { [Console]::Error.WriteLine("sem rede"); exit 255 }
if ($args[-1] -notmatch "^cd '/([^']+)'") { exit 2 }
foreach ($f in Get-ChildItem -LiteralPath (Join-Path $env:FAKE_RAIZ $Matches[1]) -File | Where-Object Name -notlike "*.parcial") {
  "$((Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower())  ./$($f.Name)"
}
exit 0
"""

SCP_FALSO = r"""
$orig = $args[-2] -replace '^[^:]+:/', ''
$destino = $args[-1]
$fonte = Join-Path $env:FAKE_RAIZ $orig
Add-Content (Join-Path $env:FAKE_RAIZ "scp.log") (Split-Path -Leaf $fonte)
$bytes = [IO.File]::ReadAllBytes($fonte)
$nome = Split-Path -Leaf $fonte
if ($env:FAKE_MORRER_EM -eq $nome -or $env:FAKE_TRUNCAR -eq $nome) {
  [IO.File]::WriteAllBytes($destino, [byte[]]$bytes[0..([int]($bytes.Length / 2))])
  if ($env:FAKE_MORRER_EM -eq $nome) { Stop-Process -Id $PID -Force }
  exit 1
}
[IO.File]::WriteAllBytes($destino, $bytes)
exit 0
"""


def carimbo(horas_atras=1.0):
    return (datetime.now(timezone.utc) - timedelta(hours=horas_atras)).strftime("%Y%m%dT%H%M%SZ")


class Mundo:
    def __init__(self, base: Path):
        self.servidor, self.pc = base / "servidor", base / "pc"
        (base / "ssh.ps1").write_text(SSH_FALSO, "utf-8")
        (base / "scp.ps1").write_text(SCP_FALSO, "utf-8")
        self.base = base
        c = carimbo()
        self.arquivos = {"banco": f"palacio-{c}.dump", "contas": f"contas-{c}.tar.gz",
                         "pesquisa": f"palacio-preservacao-{c}.tar.gz"}
        for tipo, nome in self.arquivos.items():
            self.por(tipo, nome, os.urandom(4096))

    def por(self, tipo, nome, dados):
        p = self.servidor / ORIGENS[tipo] / nome
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(dados)

    def rodar(self, *extra, **falhas):
        amb = {**os.environ, "FAKE_RAIZ": str(self.servidor), **falhas}
        return subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT),
             "-Servidor", SERVIDOR, "-Chave", "chave-falsa", "-Destino", str(self.pc),
             "-Ssh", str(self.base / "ssh.ps1"), "-Scp", str(self.base / "scp.ps1"),
             "-Tentativas", "2", "-EsperaSegundos", "0", *extra],
            env=amb, capture_output=True, timeout=120)

    def local(self, tipo):
        return self.pc / tipo / self.arquivos[tipo]

    def conferido(self):
        return all(hashlib.sha256(self.local(t).read_bytes()).digest()
                   == hashlib.sha256((self.servidor / ORIGENS[t] / n).read_bytes()).digest()
                   for t, n in self.arquivos.items())

    @property
    def concluido(self):
        return self.pc / "estado" / "concluido.json"

    @property
    def alerta(self):
        return self.pc / "ALERTA-copia.txt"

    def baixados(self):
        p = self.servidor / "scp.log"
        return p.read_text("utf-8-sig").split() if p.exists() else []


@pytest.fixture
def mundo(tmp_path):
    return Mundo(tmp_path)


def test_copia_completa_e_idempotente(mundo):
    r = mundo.rodar()
    assert r.returncode == 0, r.stderr
    assert mundo.conferido() and not mundo.alerta.exists()
    assert json.loads(mundo.concluido.read_text("utf-8-sig"))["arquivos"] == 3
    assert mundo.rodar().returncode == 0
    assert len(mundo.baixados()) == 3  # nada baixado de novo
    assert mundo.rodar("-SoVerificar").returncode == 0


def test_morte_no_meio_nao_conta_como_completo_e_retoma(mundo):
    morto = mundo.arquivos["contas"]
    r = mundo.rodar(FAKE_MORRER_EM=morto)
    assert r.returncode != 0
    assert not mundo.local("contas").exists() and not mundo.concluido.exists()
    assert mundo.local("contas").with_name(morto + ".parcial").exists()
    assert (mundo.pc / "estado" / "em_andamento.json").exists()
    assert mundo.rodar("-SoVerificar").returncode == 1 and mundo.alerta.exists()  # morte calada é detectada

    r = mundo.rodar()
    assert r.returncode == 0, r.stderr
    assert mundo.conferido() and not mundo.alerta.exists()
    assert not list(mundo.pc.rglob("*.parcial"))
    assert mundo.baixados().count(mundo.arquivos["banco"]) == 1  # o que já veio não é repetido
    assert "interrompida" in (mundo.pc / "copia.log").read_text("utf-8-sig")


def test_arquivo_truncado_vira_lista_do_que_falta(mundo):
    r = mundo.rodar(FAKE_TRUNCAR=mundo.arquivos["pesquisa"])
    assert r.returncode == 1
    assert not mundo.local("pesquisa").exists() and not mundo.concluido.exists()
    assert mundo.arquivos["pesquisa"] in (mundo.pc / "estado" / "faltando.txt").read_text("utf-8-sig")
    assert mundo.alerta.exists()


def test_local_corrompido_e_baixado_de_novo(mundo):
    assert mundo.rodar().returncode == 0
    mundo.local("banco").write_bytes(b"corrompido")
    assert mundo.rodar().returncode == 0 and mundo.conferido()


def test_servidor_fora_alerta_sem_gravar_o_endereco_e_sem_apagar(mundo):
    velho = mundo.pc / "banco" / f"palacio-{carimbo(24 * 90)}.dump"
    velho.parent.mkdir(parents=True)
    velho.write_bytes(b"x")
    r = mundo.rodar("-ManterMinimo", "0", FAKE_FORA="1")
    assert r.returncode == 1 and velho.exists() and not mundo.concluido.exists()
    texto = mundo.alerta.read_text("utf-8-sig") + (mundo.pc / "copia.log").read_text("utf-8-sig")
    assert "servidor-falso" not in texto


def test_origem_parada_alerta_e_nao_limpa(mundo):
    nome = mundo.arquivos["banco"]
    (mundo.servidor / ORIGENS["banco"] / nome).unlink()
    mundo.por("banco", f"palacio-{carimbo(24 * 90)}.dump", b"antigo")
    r = mundo.rodar("-ManterMinimo", "0")
    assert r.returncode == 1 and not mundo.concluido.exists()


def test_limpeza_so_do_antigo_que_o_servidor_ja_nao_tem(mundo):
    pasta = mundo.pc / "banco"
    pasta.mkdir(parents=True)
    velho = pasta / f"palacio-{carimbo(24 * 90)}.dump"
    velho.write_bytes(b"x")
    assert mundo.rodar().returncode == 0 and velho.exists()  # abaixo do mínimo guardado
    assert mundo.rodar("-ManterMinimo", "1").returncode == 0
    assert not velho.exists() and mundo.local("banco").exists()


def test_nome_malicioso_na_listagem_e_recusado(mundo):
    mundo.por("contas", "-nome estranho.tar.gz", b"x")
    r = mundo.rodar()
    assert r.returncode == 1 and not (mundo.pc / "contas" / "-nome estranho.tar.gz").exists()
    assert mundo.local("contas").exists()
