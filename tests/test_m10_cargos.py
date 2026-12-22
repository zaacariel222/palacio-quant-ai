"""M10: critérios por cargo congelados com sha256, 24 agentes, nenhuma excelência sem evidência, painel sem pontuação inventada."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/inteligencia_coletiva"))
import ic_cargos as K  # noqa: E402
import ic_cargos_resultados as R  # noqa: E402


def test_hash_dos_criterios_confere_e_arquivo_nao_tem_resultados():
    b = K.ARQ.read_bytes()
    assert hashlib.sha256(b).hexdigest() == K.HASH.read_text(encoding="utf-8").split()[0] and K.verificar()
    d = json.loads(b)
    assert len(d["agentes"]) == 24 and d["congelado_antes_dos_resultados"] is True
    for a in d["agentes"]:
        assert not any(k in a for k in ("resultado", "acertos", "nivel", "situacao")) and a["meta_predefinida"] and a["competencia_necessaria"] and a["falha_critica"]
    assert [a["numero"] for a in d["agentes"]] == list(range(1, 25))


def test_criterios_mudados_invalidam_o_hash(tmp_path, monkeypatch):
    f = tmp_path / "c.json"; f.write_bytes(K.ARQ.read_bytes().replace(b"LI >= 0,90", b"LI >= 0,50", 1))
    h = tmp_path / "c.sha256"; h.write_text(K.HASH.read_text(encoding="utf-8"))
    monkeypatch.setattr(K, "ARQ", f); monkeypatch.setattr(K, "HASH", h)
    assert not K.verificar()
    try:
        R.carregar(); assert False
    except SystemExit:
        pass


def test_nenhum_agente_excelente_e_regras_de_nivel():
    crit, mat, painel, res = R.avaliar()
    assert len(res) == 24 and not any(r["excelente"] for r in res) and not any("EXCELENTE" in r["situacao"] for r in res)
    assert R.nivel(60, 60)[0] == "SÊNIOR" and R.nivel(29, 29)[0] == R.NV and R.nivel(20, 40)[0] == "ESTAGIÁRIO" and R.nivel(38, 40)[0] == "PLENO" and R.nivel(35, 40)[0] == "JÚNIOR"
    assert R.nivel(100, 100)[0] == "SÊNIOR"                      # EXCELENTE nunca sai de `nivel`: exige repetições e validação fora da amostra
    por = {r["agente"]: r for r in res}
    assert por["ATLAS"]["situacao"] == "NÃO VERIFICADO" and por["EXECUTOR"]["situacao"] == "NÃO VERIFICADO"      # verdade circular / sem medida
    assert por["MAGNUS"]["situacao"].startswith("NÃO APROVADO") and por["TREND"]["situacao"].startswith("NÃO APROVADO")
    assert por["VISION"]["situacao"] == "NÃO DEMONSTRADO" and por["CHALLENGER"]["situacao"] == "NÃO VERIFICADO"
    assert por["MAGNUS"]["acertos"] == 32 and por["MAGNUS"]["n"] == 45


def test_painel_universidade_campos_com_origem_e_motivo():
    p = json.loads((ROOT / "config/painel_universidade.json").read_text(encoding="utf-8"))
    assert len(p["agentes"]) == 24 and p["criterios_sha256"] == K.HASH.read_text(encoding="utf-8").split()[0]
    for a in p["agentes"]:
        for k, v in a.items():
            if k in ("agente", "numero"):
                continue
            assert set(v) == {"valor", "origem", "motivo"} and v["motivo"], (a["agente"], k)
        if a["memorias_aprovadas"]["valor"] is None:
            assert a["memorias_aprovadas"]["origem"] == "NÃO VERIFICADO"
        assert a["excelente"]["valor"] is False


def test_resultado_reproduzivel():
    _, _, _, r1 = R.avaliar(); _, _, _, r2 = R.avaliar()
    assert r1 == r2
    g = json.loads((ROOT / "docs/homologacao/dados/m10_excelencia_por_cargo.json").read_text(encoding="utf-8"))
    assert [x["situacao"] for x in g["agentes"]] == [x["situacao"] for x in r1]
