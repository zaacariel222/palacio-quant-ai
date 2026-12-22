"""Gatilho de sincronização: decide pelos arquivos reais do push, não pela mensagem do último commit (simulação em repositório Git local)."""
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tools" / "conhecimento"))
import kc as KC  # noqa: E402
import kc_gatilho as GT  # noqa: E402
import kc_sync as SY  # noqa: E402


def _g(r, *a):
    return subprocess.run(["git", "-C", str(r), *a], capture_output=True, text=True, check=True).stdout.strip()


def _commit(r, arquivos: dict, msg: str) -> str:
    for c, t in arquivos.items():
        p = r / c
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")
    _g(r, "add", "-A")
    _g(r, "commit", "-q", "-m", msg)
    return _g(r, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _g(r, "init", "-q", "-b", "main")
    _g(r, "config", "user.email", "t@example.invalid")
    _g(r, "config", "user.name", "t")
    _commit(r, {"docs/homologacao/a.md": "a\n"}, "base")
    _g(r, "checkout", "-q", "-b", "claude/x")
    return r


def test_commit_so_de_recibo_proprio_nao_dispara(repo):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"knowledge/claude/recibos/leitura-manu-x.json": "{}\n", "knowledge/claude/sincronizacao.json": "{}\n"}, "recibo [skip-sync]")
    r = GT.decidir(repo, a, b)
    assert not r["processar"] and r["proprias"] == 2 and "própria" in r["motivo"]


def test_recibo_de_outra_inteligencia_dispara(repo):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"knowledge/manu/recibos/leitura-claude-x.json": "{}\n"}, "recibo da manu [skip-sync]")
    r = GT.decidir(repo, a, b)
    assert r["processar"] and r["relevantes"] == ["knowledge/manu/recibos/leitura-claude-x.json"]


def test_commit_so_de_codigo_dispara_com_ou_sem_marcador(repo):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"src/m.py": "x=1\n"}, "codigo")
    assert GT.decidir(repo, a, b)["processar"]
    c = _commit(repo, {"tests/test_t.py": "def test_a():\n    pass\n"}, "teste [skip-sync]")      # o caso real de aa0c742
    r = GT.decidir(repo, b, c)
    assert r["processar"] and r["skip_sync_em_todos"] and "ignorado" in r["motivo"]


def test_commit_misto_processa_so_o_relevante(repo):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"knowledge/claude/sincronizacao.json": "{}\n", "knowledge/ESTADO_ATUAL.md": "x\n", "research/z.md": "z\n", "notas.txt": "n\n"}, "misto [skip-sync]")
    r = GT.decidir(repo, a, b)
    assert r["processar"] and r["relevantes"] == ["research/z.md"] and r["proprias"] == 1 and r["geradas"] == 1 and r["rotina"] == 1


def test_skip_sync_sem_relevante_nao_dispara(repo):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"knowledge/ESTADO_ATUAL.md": "x\n", "knowledge/historico/h.json": "{}\n"}, "gerado [skip-sync]")
    r = GT.decidir(repo, a, b)
    assert not r["processar"] and "skip-sync" in r["motivo"]


def test_varios_commits_no_mesmo_push_marcador_so_no_ultimo_nao_esconde(repo):
    a = _g(repo, "rev-parse", "HEAD")
    _commit(repo, {"src/importante.py": "x=2\n"}, "codigo relevante")
    b = _commit(repo, {"knowledge/ESTADO_ATUAL.md": "y\n"}, "estado [skip-sync]")
    r = GT.decidir(repo, a, b)
    assert r["processar"] and r["commits"] == 2 and not r["skip_sync_em_todos"] and r["relevantes"] == ["src/importante.py"]


def test_criacao_de_branch_compara_com_a_base(repo):
    b = _commit(repo, {"research/novo.md": "n\n"}, "nova")
    r = GT.decidir(repo, GT.ZEROS, b)
    assert r["tipo"] == "branch_nova" and r["processar"] and r["relevantes"] == ["research/novo.md"]
    # branch criada sem nada novo em relação à base: não dispara
    _g(repo, "checkout", "-q", "-b", "claude/y", "main")
    r2 = GT.decidir(repo, GT.ZEROS, _g(repo, "rev-parse", "HEAD"))
    assert r2["tipo"] == "branch_nova" and not r2["processar"]


def test_sha_anterior_ausente_ou_reescrito_reprocessa(repo):
    b = _commit(repo, {"research/a.md": "a\n"}, "a")
    r = GT.decidir(repo, "deadbeef" * 5, b)
    assert r["tipo"] == "historia_reescrita_ou_antes_ausente" and r["processar"]


def test_decisao_e_idempotente_e_concorrente_nao_duplica(repo, tmp_path):
    a = _g(repo, "rev-parse", "HEAD")
    b = _commit(repo, {"docs/homologacao/n.md": "n\n"}, "doc")
    assert GT.decidir(repo, a, b) == GT.decidir(repo, a, b)
    raiz = tmp_path / "k"
    SY.detectar(raiz, repo, "claude", ["claude/x"])
    SY.detectar(raiz, repo, "claude", ["claude/x"])                       # segunda execução simultânea/repetida
    d = SY.carregar(raiz, "claude")
    assert len(d["pendencias"]) == len({(p["ref"], p["caminho"]) for p in d["pendencias"]})


def test_falha_no_meio_nao_grava_estado_parcial_e_retomada_nao_duplica(repo, tmp_path, monkeypatch):
    _g(repo, "checkout", "-q", "-b", "manu/knowledge", "main")
    _commit(repo, {"knowledge/manu/relatorios/r1.json": "{}\n"}, "r1")
    _g(repo, "checkout", "-q", "claude/x")
    raiz = tmp_path / "k"
    SY.detectar(raiz, repo, "claude", ["claude/x"])
    antes = SY.carregar(raiz, "claude")
    original = SY._primeira_vez

    def explode(repo_, ref, novo):
        if ref == "manu/knowledge":
            raise RuntimeError("queda no meio do processamento")
        return original(repo_, ref, novo)
    monkeypatch.setattr(SY, "_primeira_vez", explode)
    with pytest.raises(RuntimeError):
        SY.detectar(raiz, repo, "claude", ["claude/x", "manu/knowledge"])
    assert SY.carregar(raiz, "claude") == antes                           # nada parcial foi gravado
    monkeypatch.setattr(SY, "_primeira_vez", original)
    SY.detectar(raiz, repo, "claude", ["claude/x", "manu/knowledge"])
    SY.detectar(raiz, repo, "claude", ["claude/x", "manu/knowledge"])
    pend = [p for p in SY.carregar(raiz, "claude")["pendencias"] if p["ref"] == "manu/knowledge"]
    assert [p["caminho"] for p in pend] == ["knowledge/manu/relatorios/r1.json"]


def test_workflow_usa_arquivos_e_nao_so_a_mensagem_do_commit():
    w = (RAIZ / ".github" / "workflows" / "conhecimento-sync.yml").read_text(encoding="utf-8")
    assert "kc_gatilho" in w and "github.event.before" in w
    assert "contains(github.event.head_commit.message" not in w            # a causa do ignorado em aa0c742
    assert "contents: read" in w and "git push" not in w and "secrets." not in w
    assert "cancel-in-progress: false" in w


def test_escrita_na_pasta_de_outra_inteligencia_dispara_e_nao_e_ignorada(tmp_path):
    """Revisão independente (A4): o anti-laço é por branch+autor, não só por caminho."""
    import subprocess
    r = tmp_path / "r"
    r.mkdir()
    g = lambda *a: subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True).stdout.strip()
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (r / "knowledge" / "claude").mkdir(parents=True)
    (r / "knowledge" / "claude" / "x.json").write_text("{}", encoding="utf-8")
    g("add", "-A"); g("commit", "-q", "-m", "base")
    antes = g("rev-parse", "HEAD")
    (r / "knowledge" / "claude" / "x.json").write_text('{"a":1}', encoding="utf-8")
    g("add", "-A"); g("commit", "-q", "-m", "grok mexe na pasta do claude")
    depois = g("rev-parse", "HEAD")
    assert GT.decidir(r, antes, depois, "claude", "grok/knowledge")["processar"] is True
    assert GT.decidir(r, antes, depois, "claude", "claude/knowledge")["processar"] is False
