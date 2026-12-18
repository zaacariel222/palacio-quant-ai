"""Fase 24-Q: resiliência com processos locais REAIS (pasta descartável): dois escritores, queda no meio da escrita, arquivos corrompidos."""
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
WORKER = RAIZ / "research" / "fase24" / "excelencia_24p" / "worker_homologacao.py"


def rodar(pasta, ini, fim, *extra, timeout=180):
    return subprocess.run([sys.executable, str(WORKER), str(pasta), str(ini), str(fim), *extra], capture_output=True, text=True, timeout=timeout)


def reunioes(pasta):
    c = sqlite3.connect(str(Path(pasta) / "palacio.db"))
    try:
        return [json.loads(r[0])["at"] for r in c.execute("select payload from audit where event='meeting'")]
    finally:
        c.close()


def test_dois_processos_ao_mesmo_tempo_so_um_opera_a_pasta(tmp_path):
    """Defeito medido antes da trava: 2 processos simultâneos gravaram 10 reuniões para 6 horas (4 duplicadas)."""
    pasta = tmp_path / "p"
    a = subprocess.Popen([sys.executable, str(WORKER), str(pasta), "0", "4", "--dormir", "antes_do_pipeline:2"], stdout=subprocess.PIPE, text=True)
    try:
        linha = ""
        while linha != "PRONTO":                                  # A está no meio do ciclo 1, segurando a trava
            linha = a.stdout.readline().strip()
            assert linha != "" or a.poll() is None
        b = rodar(pasta, 0, 4)
        assert b.returncode == 3 and "RECUSADO" in b.stdout
    finally:
        a.kill()
        a.wait()
    h = reunioes(pasta)
    assert len(h) == len(set(h))                                 # nenhuma duplicata
    c = rodar(pasta, 0, 4)                                       # a trava morreu junto com A: o SO a liberou, o novo assume sem limpeza manual
    assert c.returncode == 0
    h = reunioes(pasta)
    assert len(h) == 4 and len(set(h)) == 4


def test_queda_no_meio_da_escrita_deixa_os_bancos_integros(tmp_path):
    pasta = tmp_path / "p"
    r = rodar(pasta, 0, 5, "--queda", "depois_do_pipeline:3")
    assert r.returncode == 137
    for nome in ("palacio.db", "mega.db", "incidentes.db"):
        arq = pasta / nome
        if arq.exists():
            c = sqlite3.connect(str(arq))
            assert c.execute("pragma integrity_check").fetchone()[0] == "ok", nome
            c.close()
    r2 = rodar(pasta, 0, 5)
    assert r2.returncode == 0
    h = reunioes(pasta)
    assert len(h) == 5 and len(set(h)) == 5


@pytest.mark.parametrize("arquivo", ["estado.json", "idem.json"])
@pytest.mark.parametrize("lixo", [b"\x00\xff\xfe garbage", b"", b'{"chaves": "nao-e-lista"', b"[1,2,3]"])
def test_checkpoint_corrompido_de_varias_formas_nao_derruba_nem_duplica(tmp_path, arquivo, lixo):
    pasta = tmp_path / "p"
    assert rodar(pasta, 0, 3).returncode == 0
    for f in (arquivo, arquivo + ".bak"):
        if (pasta / f).exists():
            (pasta / f).write_bytes(lixo)
    r = rodar(pasta, 0, 5)
    assert r.returncode == 0, r.stderr[-400:]
    h = reunioes(pasta)
    assert len(h) == 5 and len(set(h)) == 5


@pytest.mark.parametrize("arquivo", ["mega.db", "incidentes.db"])
def test_banco_auxiliar_apagado_ou_corrompido_nao_impede_a_operacao(tmp_path, arquivo):
    """Memória experimental e de incidentes são auxiliares: perdê-las não pode parar o ciclo nem corromper a trilha oficial."""
    pasta = tmp_path / "p"
    assert rodar(pasta, 0, 2).returncode == 0
    (pasta / arquivo).write_bytes(b"isto nao e um banco sqlite" * 50)
    for ext in ("-wal", "-shm"):
        (pasta / (arquivo + ext)).unlink(missing_ok=True)
    r = rodar(pasta, 2, 4)
    assert r.returncode == 0, r.stderr[-500:]
    h = reunioes(pasta)
    assert len(h) == 4
    assert list(pasta.glob(arquivo + ".corrompido-*"))           # o arquivo ruim foi PRESERVADO, não apagado


def test_eventos_repetidos_em_massa_depois_de_queda_e_reinicio(tmp_path):
    pasta = tmp_path / "p"
    rodar(pasta, 0, 6, "--queda", "antes_do_pipeline:4")
    for _ in range(3):
        assert rodar(pasta, 0, 6).returncode == 0
    h = reunioes(pasta)
    assert len(h) == 6 and len(set(h)) == 6


def test_processo_travado_e_encerrado_de_fora_nao_deixa_trava_presa(tmp_path):
    pasta = tmp_path / "p"
    a = subprocess.Popen([sys.executable, str(WORKER), str(pasta), "0", "3", "--dormir", "antes_do_pipeline:1"], stdout=subprocess.PIPE, text=True)
    while a.stdout.readline().strip() != "PRONTO":
        assert a.poll() is None
    a.kill()
    a.wait()
    t0 = time.time()
    assert rodar(pasta, 0, 3).returncode == 0
    assert time.time() - t0 < 120
