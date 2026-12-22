"""Arquivos congelados têm o hash conferido byte a byte: o checkout NUNCA pode converter para CRLF (Windows com autocrlf).
A verificação de hash não é enfraquecida; o teste faz um checkout limpo com autocrlf=true e confere cada hash contra o registro."""
import hashlib
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def _g(*a, cwd=RAIZ, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check)


def _tracked():
    r = _g("ls-files", check=False)
    if r.returncode != 0:
        pytest.skip("não é um repositório Git")
    return r.stdout.splitlines()


def test_arquivos_congelados_tem_eol_lf_no_gitattributes():
    arqs = [f for f in _tracked() if f.endswith(".sha256") or f in ("config/universidade_cargos.json", "research/m9/experimento_m9/protocolo.json",
                                                                       "research/fase24/experimento_ae/protocolo.json")]
    assert arqs
    sem = []
    for f in arqs:
        out = _g("check-attr", "eol", "--", f).stdout
        if not out.strip().endswith(": lf"):
            sem.append(f)
    assert not sem, f"sem eol=lf: {sem}"


def test_indice_do_git_dos_congelados_esta_em_lf():
    ruins = []
    for linha in _g("ls-files", "--eol", "--", "*.sha256", "config/universidade_cargos.json", "research/m9/experimento_m9/protocolo.json").stdout.splitlines():
        if "i/crlf" in linha or "i/mixed" in linha:
            ruins.append(linha)
    assert not ruins, ruins


def test_checkout_limpo_com_autocrlf_preserva_o_hash_registrado(tmp_path):
    pares = []
    for f in _tracked():
        if f.endswith(".sha256") and f[:-7] and (RAIZ / f[:-7]).exists() and (RAIZ / f[:-7]).suffix:
            pares.append((f[:-7], f))
    assert ("config/universidade_cargos.json", "config/universidade_cargos.json.sha256") in pares
    clone = tmp_path / "c"
    _g("clone", "-q", "--local", "--no-checkout", str(RAIZ), str(clone))
    head = _g("rev-parse", "HEAD").stdout.strip()
    _g("config", "core.autocrlf", "true", cwd=clone)
    _g("checkout", "-q", head, "--", ".gitattributes", *[p for par in pares for p in par], cwd=clone)
    for dado, reg in pares:
        esperado = (clone / reg).read_text(encoding="utf-8").split()[0].strip().lower()
        if len(esperado) != 64:
            continue
        assert hashlib.sha256((clone / dado).read_bytes()).hexdigest() == esperado, f"hash diverge após checkout limpo: {dado}"
        assert b"\r\n" not in (clone / dado).read_bytes(), dado
