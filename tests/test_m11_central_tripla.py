"""Divergências (objeção ≠ encerramento), central tripla e verificação do que o Grok publicou (simulação em Git local)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "conhecimento"))
import kc as KC  # noqa: E402
import kc_central as CE  # noqa: E402
import kc_divergencias as DV  # noqa: E402
import kc_importador as IM  # noqa: E402
import grok_verifica as GV  # noqa: E402


def _g(r, *a):
    return subprocess.run(["git", "-C", str(r), *a], capture_output=True, text=True, check=True).stdout.strip()


def _w(r, c, t):
    p = r / c
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t if isinstance(t, str) else json.dumps(t), encoding="utf-8")


def _hip(raiz, prazo="2999-01-01T00:00:00Z"):
    IM.criar_hipotese(raiz, "H-1", "manu", "2026-12-21T10:00:00Z", ["ev"], prazo, "x > 1 em 3 dias (valor 1)", "x < 0 em 1 dia (valor 0)")


def test_objecao_nao_encerra_nem_altera_a_hipotese(tmp_path):
    _hip(tmp_path)
    h0 = json.loads((tmp_path / "banco" / "hipoteses.json").read_text(encoding="utf-8"))
    o = DV.registrar_objecao(tmp_path, "H-1", "grok", "NAO_VERIFICAVEL_PRELIMINAR", "sem série horária gratuita", "relatorio", "2026-12-22T01:00:00Z")
    s = DV.situacao(tmp_path, "H-1")
    assert s["estado"] == "ABERTA" and s["divergencia_ativa"] and not s["pode_encerrar_por_prazo"]
    assert json.loads((tmp_path / "banco" / "hipoteses.json").read_text(encoding="utf-8")) == h0         # hipótese intacta (prazo, critérios, hash)
    assert o["id"] == "OBJ-H-1-01"


def test_retificacao_preserva_a_objecao_anterior_e_so_o_autor_retifica(tmp_path):
    _hip(tmp_path)
    DV.registrar_objecao(tmp_path, "H-1", "grok", "NAO_VERIFICAVEL_PRELIMINAR", "sem série horária", "relatorio", "2026-12-22T01:00:00Z")
    with pytest.raises(KC.ErroRecusado):
        DV.registrar_objecao(tmp_path, "H-1", "claude", "OUTRO", "tento retificar a do grok", "relatorio", "2026-12-22T02:00:00Z", retifica="OBJ-H-1-01")
    DV.registrar_objecao(tmp_path, "H-1", "grok", "NAO_VERIFICAVEL_PRELIMINAR", "ressalva preliminar; segue aberta", "retificacao", "2026-12-22T02:00:00Z", retifica="OBJ-H-1-01")
    s = DV.situacao(tmp_path, "H-1")
    assert len(s["historico_de_objecoes"]) == 2 and [o["id"] for o in s["objecoes_vigentes"]] == ["OBJ-H-1-02"]
    assert s["historico_de_objecoes"][0]["retificada_por"] == "OBJ-H-1-02"


def test_autor_nao_objeta_a_propria_hipotese_e_texto_com_segredo_e_sanitizado(tmp_path):
    _hip(tmp_path)
    with pytest.raises(KC.ErroRecusado):
        DV.registrar_objecao(tmp_path, "H-1", "manu", "OUTRO", "discordo de mim mesma", "relatorio", "2026-12-22T01:00:00Z")
    DV.registrar_objecao(tmp_path, "H-1", "grok", "OUTRO", "chave sk-ant-api03-ABCDEFGHIJKLMN no texto", "relatorio", "2026-12-22T01:00:00Z")
    assert "sk-ant" not in (tmp_path / "banco" / "objecoes.json").read_text(encoding="utf-8")


def test_nao_encerra_antes_do_prazo_sem_criterio_cumprido(tmp_path):
    _hip(tmp_path, prazo="2999-01-01T00:00:00Z")
    for r in ("NAO_VERIFICAVEL", "INCONCLUSIVA_NO_PRAZO", "CONFIRMADA"):
        with pytest.raises(KC.ErroRecusado):
            IM.encerrar_hipotese(tmp_path, "H-1", r, "parecer externo qualquer", "2026-12-22T01:00:00Z", "grok")
    IM.encerrar_hipotese(tmp_path, "H-1", "REJEITADA", "critério de rejeição ocorrido (medido)", "2026-12-22T01:00:00Z", "grok", criterio_cumprido=True)


@pytest.fixture
def tres(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    _g(r, "init", "-q", "-b", "main")
    _g(r, "config", "user.email", "t@example.invalid")
    _g(r, "config", "user.name", "t")
    _w(r, "README.md", "x")
    _g(r, "add", "-A"); _g(r, "commit", "-q", "-m", "base")
    for ia in ("claude", "manu", "grok"):
        _g(r, "checkout", "-q", "-b", f"{ia}/knowledge", "main")
        _w(r, f"knowledge/{ia}/ESTADO_ATUAL.json", {"agente": ia})
        _w(r, f"knowledge/{ia}/pesquisas/INV.json", {"pesquisas": [{"id": "P1", "titulo": "auditoria estatistica conselho experimental", "status": "CONCLUIDA"}], "pendentes": [f"pendente de {ia}"]})
        _g(r, "add", "-A"); _g(r, "commit", "-q", "-m", f"{ia} publica")
    for ia in ("claude", "manu", "grok"):
        _g(r, "update-ref", f"refs/remotes/origin/{ia}/knowledge", f"refs/heads/{ia}/knowledge")
    return r


def _prova(r, h):
    """leitura.json com PROVA: documento + commit + sha256 do blob."""
    conteudo = subprocess.run(["git", "-C", str(r), "show", f"{h}:knowledge/manu/ESTADO_ATUAL.json"], capture_output=True).stdout
    return {"meta": {"documentos_examinados": {"knowledge/manu/ESTADO_ATUAL.json": {"commit": h, "sha256": KC._sha(conteudo)}}}}


REFS = {"claude": "origin/claude/knowledge", "manu": "origin/manu/knowledge", "grok": "origin/grok/knowledge"}


def test_central_separa_indexado_de_lido_e_aponta_duplicado_e_pendente(tres):
    c = CE.consolidar(tres, REFS)
    d = c["documentos"]["knowledge/manu/ESTADO_ATUAL.json"]
    assert d["indexado"] and d["lido_por"] == {"claude": "nao_registrada", "grok": "nao_registrada"}      # indexar NÃO é ler
    assert c["duplicados"] and any(m["participante"] == "grok" for m in c["missoes_incompletas"])
    assert c["resumo"]["documentos_indexados"] == 6


def test_leitura_comprovada_exige_hash_que_confere_e_declarada_nao_basta(tres):
    h = _g(tres, "rev-parse", "origin/manu/knowledge")
    sha = KC._sha((tres / "knowledge" / "x").read_bytes()) if False else None
    _g(tres, "checkout", "-q", "grok/knowledge")
    conteudo = subprocess.run(["git", "-C", str(tres), "show", f"{h}:knowledge/manu/ESTADO_ATUAL.json"], capture_output=True).stdout
    _w(tres, "knowledge/grok/leitura.json", {"commits_estudados": {"manu/knowledge": [h]}, "arquivos_lidos": ["knowledge/manu/ESTADO_ATUAL.json"]})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "grok declara"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    assert CE.consolidar(tres, REFS)["documentos"]["knowledge/manu/ESTADO_ATUAL.json"]["lido_por"]["grok"] == "declarada"
    _w(tres, "knowledge/grok/leitura.json", {"meta": {"documentos_examinados": {"knowledge/manu/ESTADO_ATUAL.json": {"commit": h, "sha256": KC._sha(conteudo)}}}})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "grok comprova"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    assert CE.consolidar(tres, REFS)["documentos"]["knowledge/manu/ESTADO_ATUAL.json"]["lido_por"]["grok"] == "comprovada"
    _w(tres, "knowledge/grok/leitura.json", {"meta": {"documentos_examinados": {"knowledge/manu/ESTADO_ATUAL.json": {"commit": h, "sha256": "0" * 64}}}})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "hash errado"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    assert CE.consolidar(tres, REFS)["documentos"]["knowledge/manu/ESTADO_ATUAL.json"]["lido_por"]["grok"] == "desatualizada"


def test_atualizacao_sob_demanda_mostra_so_novidades_desde_a_ultima_leitura_confirmada(tres):
    h = _g(tres, "rev-parse", "origin/manu/knowledge")
    _g(tres, "checkout", "-q", "grok/knowledge")
    _w(tres, "knowledge/grok/leitura.json", _prova(tres, h))
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "g"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    _g(tres, "checkout", "-q", "manu/knowledge")
    _w(tres, "knowledge/manu/relatorios/novo.json", {"a": 1})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "novo"); _g(tres, "update-ref", "refs/remotes/origin/manu/knowledge", "refs/heads/manu/knowledge")
    u = CE.atualizacao_para(tres, "grok", REFS)
    assert u["novidades"]["manu"]["ler_nesta_ordem"] == ["knowledge/manu/relatorios/novo.json"] and u["novidades"]["manu"]["ultima_leitura_confirmada"] == h
    assert "NÃO significa" in u["aviso"]
    u2 = CE.atualizacao_para(tres, "grok", REFS)
    assert {**u, "gerado_em_utc": 0} == {**u2, "gerado_em_utc": 0}                                                   # determinístico


def test_verificacao_do_grok_pega_sha_falso_horario_futuro_e_leitura_sem_hash(tres):
    h = _g(tres, "rev-parse", "origin/manu/knowledge")
    dados = {"knowledge/grok/leitura.json": {"commits_estudados": {"manu/knowledge": [h, "f" * 40]}, "arquivos_lidos": ["knowledge/manu/NAO_EXISTE.json"], "data_utc": "2999-01-01T00:00:00Z"},
             "knowledge/grok/ESTADO_ATUAL.json": {"monitoramento_recorrente": False, "ultima_sincronizacao_utc": "2999-01-01T00:00:00Z"}}
    _g(tres, "checkout", "-q", "grok/knowledge")
    _w(tres, "knowledge/grok/leitura.json", dados["knowledge/grok/leitura.json"]); _w(tres, "knowledge/grok/ESTADO_ATUAL.json", dados["knowledge/grok/ESTADO_ATUAL.json"])
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "g")
    div, val = GV.verificar(tres, _g(tres, "rev-parse", "HEAD"), dados)
    tipos = {d["tipo"] for d in div}
    assert {"sha_inexistente", "arquivo_lido_inexistente", "leitura_sem_hash", "horario"} <= tipos


def test_memoria_canonica_mostra_publicado_vs_estudado_e_marca_desatualizada(tres, tmp_path):
    h = _g(tres, "rev-parse", "origin/manu/knowledge")
    _g(tres, "checkout", "-q", "grok/knowledge")
    _w(tres, "knowledge/grok/leitura.json", _prova(tres, h))
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "g"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    _g(tres, "checkout", "-q", "manu/knowledge")
    _w(tres, "knowledge/manu/relatorios/novo.json", {"a": 1})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "novo"); _g(tres, "update-ref", "refs/remotes/origin/manu/knowledge", "refs/heads/manu/knowledge")
    m = CE.memoria_canonica(tres, REFS)
    g = m["participantes"]["grok"]
    assert g["ultimo_efetivamente_estudado"]["manu/knowledge"]["ultimo_estudado"] == h and g["memoria_desatualizada"] == ["manu/knowledge"]
    assert m["participantes"]["manu"]["ultimo_publicado"] == _g(tres, "rev-parse", "origin/manu/knowledge")
    raiz = tmp_path / "k"
    raiz.mkdir()
    (raiz / "ESTADO_ATUAL.md").write_text("antigo cita 820bc5e\n", encoding="utf-8")
    CE.arquivar_e_regravar_estado(raiz, m)
    assert any("820bc5e" in p.read_text(encoding="utf-8") for p in (raiz / "historico").glob("ESTADO_ATUAL_*.md"))      # evidência anterior preservada
    assert "gerado; não edite" in (raiz / "ESTADO_ATUAL.md").read_text(encoding="utf-8") and "DESATUALIZADO" in (raiz / "ESTADO_ATUAL.md").read_text(encoding="utf-8")


def test_declarar_o_head_sem_hash_nao_zera_novidades_nem_defasagem(tres):
    """Achado da revisão independente: declaração de SHA NÃO é leitura comprovada."""
    h = _g(tres, "rev-parse", "origin/manu/knowledge")
    _g(tres, "checkout", "-q", "grok/knowledge")
    _w(tres, "knowledge/grok/leitura.json", {"commits_estudados": {"manu/knowledge": [h]}})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "g"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    u = CE.atualizacao_para(tres, "grok", REFS)
    assert u["novidades"]["manu"]["estado"] != "SEM_NOVIDADE" and u["novidades"]["manu"]["base"] == "declarada_sem_prova"
    m = CE.memoria_canonica(tres, REFS)["participantes"]["grok"]
    assert m["ultimo_efetivamente_estudado"] == {} and m["declarado_sem_prova"]["manu/knowledge"] == [h]


@pytest.mark.parametrize("conteudo", [{"meta": {"documentos_examinados": ["a"]}}, {"meta": "x"}, ["a"], {"commits_estudados": ["a"]}, {"arquivos_lidos": 5}, {"commits_estudados": {"manu/knowledge": [5, None]}}])
def test_json_hostil_nao_derruba_a_consolidacao(tres, conteudo):
    _g(tres, "checkout", "-q", "grok/knowledge")
    _w(tres, "knowledge/grok/leitura.json", conteudo)
    _w(tres, "knowledge/grok/pesquisas/p.json", {"pendentes": 5, "pesquisas": "x"})
    _g(tres, "add", "-A"); _g(tres, "commit", "-q", "-m", "hostil"); _g(tres, "update-ref", "refs/remotes/origin/grok/knowledge", "refs/heads/grok/knowledge")
    c = CE.consolidar(tres, REFS)
    assert c["resumo"]["documentos_indexados"] >= 6
    CE.memoria_canonica(tres, REFS, c)
    CE.atualizacao_para(tres, "grok", REFS, c)
