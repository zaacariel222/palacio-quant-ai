import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "conhecimento"))
import kc as KC  # noqa: E402
import kc_autonomia as AU  # noqa: E402

S = "a" * 40


def test_etapa_ja_gravada_nao_e_sobrescrita_e_duplicidade_conta(tmp_path):
    AU.registrar_evento(tmp_path, "manu", S, publicacao_utc="2026-12-22T10:00:00Z")
    AU.registrar_evento(tmp_path, "manu", S, publicacao_utc="2026-12-22T11:00:00Z", deteccao_utc="2026-12-22T10:05:00Z")
    e = AU.carregar(tmp_path)["registros"][0]
    assert e["publicacao_utc"] == "2026-12-22T10:00:00Z" and e["duplicidades"] == 1 and e["deteccao_utc"] == "2026-12-22T10:05:00Z" and e["leitura_utc"] == AU.NC


def test_reais_e_simulados_nao_se_misturam_e_latencia_e_calculada(tmp_path):
    AU.registrar_evento(tmp_path, "manu", S, "real", publicacao_utc="2026-12-22T10:00:00Z", deteccao_utc="2026-12-22T10:10:00Z", recibo_utc="2026-12-22T10:12:00Z", confirmacao_utc="2026-12-22T10:24:00Z", intervencao_humana=False)
    AU.registrar_evento(tmp_path, "manu", "b" * 40, "simulado", publicacao_utc="2026-12-22T10:00:00Z", deteccao_utc="2026-12-22T10:00:01Z")
    r = AU.resumo(tmp_path)
    assert r["real"]["eventos"] == 1 and r["simulado"]["eventos"] == 1
    assert r["real"]["latencia_publicacao_ate_deteccao"]["media_s"] == 600 and r["real"]["latencia_recibo_ate_confirmacao"]["media_s"] == 720


def test_uma_comunicacao_bem_sucedida_nao_declara_autonomia_24h(tmp_path):
    AU.registrar_evento(tmp_path, "manu", S, "real", publicacao_utc="2026-12-22T10:00:00Z", confirmacao_utc="2026-12-22T10:20:00Z", intervencao_humana=False)
    v = AU.veredito(AU.resumo(tmp_path))
    assert v["autonomia_24h"] == "NAO_DECLARADA" and any("janela" in m for m in v["motivos"]) and any("evento" in m for m in v["motivos"])


def test_intervencao_humana_e_nao_informada_impedem_o_veredito(tmp_path):
    for i in range(25):
        AU.registrar_evento(tmp_path, "manu", f"{i:040x}", "real", publicacao_utc=f"2026-12-{22 + i // 13}T{(i % 13) * 2:02d}:00:00Z", confirmacao_utc=f"2026-12-{22 + i // 13}T{(i % 13) * 2:02d}:05:00Z")
    v = AU.veredito(AU.resumo(tmp_path))
    assert v["autonomia_24h"] == "NAO_DECLARADA" and any("não informada" in m for m in v["motivos"])


def test_campo_desconhecido_e_sha_curto_sao_recusados(tmp_path):
    with pytest.raises(KC.ErroRecusado):
        AU.registrar_evento(tmp_path, "manu", "abc")
    with pytest.raises(KC.ErroRecusado):
        AU.registrar_evento(tmp_path, "manu", S, horario_inventado="x")
