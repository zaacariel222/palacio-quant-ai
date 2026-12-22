"""Rota /api/central/inteligencias: só mostra o que está registrado em knowledge/; sem status online inventado."""
import json
from pathlib import Path

from palacio.api.competencia import central_inteligencias


def test_sem_pasta_diz_indisponivel(tmp_path):
    r = central_inteligencias(tmp_path / "nada")
    assert r["disponivel"] is False and "knowledge" in r["motivo"]


def test_sem_registro_tudo_nao_verificado_e_volta_nao_confirmada(tmp_path):
    (tmp_path / "claude").mkdir()
    (tmp_path / "claude" / "sincronizacao.json").write_text(json.dumps({"ultimo_commit_detectado": {"origin/manu/knowledge": "a" * 40}, "ultimo_commit_lido": {"origin/manu/knowledge": "a" * 40}, "pendencias": [1, 2], "divergencias": []}), encoding="utf-8")
    (tmp_path / "claude" / "recibos").mkdir()
    (tmp_path / "claude" / "recibos" / "leitura-manu-x.json").write_text("{}", encoding="utf-8")
    r = central_inteligencias(tmp_path)
    assert r["inteligencias"]["grok"]["ultimo_commit_lido"] == "NAO_VERIFICADO" and r["inteligencias"]["manu"]["registro_proprio"] is False
    assert r["inteligencias"]["claude"]["pendencias_de_leitura"] == 2 and r["sincronizacao_bidirecional"]["ida_claude_leu_manu"] is True
    assert str(r["sincronizacao_bidirecional"]["volta_manu_leu_resposta"]).startswith("NAO_CONFIRMADA")
    assert "online" not in json.dumps(r).replace("sem status online", "").lower().replace("status online", "")


def test_com_o_knowledge_real_do_repositorio():
    raiz = Path(__file__).resolve().parents[1] / "knowledge"
    if not raiz.is_dir():
        return
    r = central_inteligencias(raiz)
    assert r["disponivel"] is True and str(r["sincronizacao_bidirecional"]["volta_manu_leu_resposta"]).startswith(("NAO_CONFIRMADA", "VERIFICAR"))
