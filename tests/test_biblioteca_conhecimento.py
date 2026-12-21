import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("gerar_biblioteca", RAIZ / "research" / "homologacao" / "gerar_biblioteca.py")
G = importlib.util.module_from_spec(_s)
_s.loader.exec_module(G)


def test_24_agentes_batem_com_as_fichas():
    fichas = sorted(p.stem.split("_", 1)[1].upper() for p in (RAIZ / "docs/homologacao/fichas_agentes").glob("*.md"))
    assert sorted(G.AGENTES) == fichas and len(fichas) == 24


def test_toda_fonte_tem_link_leitura_e_limitacao():
    ids = set()
    for f in G.FONTES:
        assert f["id"] not in ids
        ids.add(f["id"])
        assert f["link"].startswith("https://") and f["leitura"] and f["limitacoes"] and f["achado"]
        assert len(f["achado"]) < 600          # parafraseado, não cópia longa


def test_hipoteses_completas_e_referenciam_fontes_existentes():
    d = G.montar()
    ids = {f["id"] for f in d["fontes"]}
    for h in d["hipoteses"]:
        for k in ("variavel", "estatistica", "aceitacao", "abandono", "dados", "custo_de_transacao"):
            assert h[k].strip(), (h["id"], k)
        assert set(h["fontes"]) <= ids and h["agentes"]


def test_arquivos_gerados_estao_atualizados_e_sem_segredo_nem_holdout():
    d = G.montar()
    js = RAIZ / "docs/homologacao/dados/biblioteca_conhecimento.json"
    md = RAIZ / "docs/homologacao/BIBLIOTECA_CONHECIMENTO.md"
    assert json.loads(js.read_text(encoding="utf-8")) == d
    assert md.read_text(encoding="utf-8") == G.md(d)
    for t in (js.read_text(encoding="utf-8"), md.read_text(encoding="utf-8")):
        assert "24t-HOLDOUT" not in t and "sk-ant" not in t
