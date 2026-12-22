"""AG: a classificação dos 24 agentes cobre todos e cada categoria cita evidência existente."""
import json
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CLASSIF = RAIZ / "research" / "homologacao" / "operacao" / "ag_classificacao.json"
CATEGORIAS = {"ESSENCIAL PARA SEGURANÇA", "ESSENCIAL PARA OPERAÇÃO", "CONTRIBUIÇÃO FINANCEIRA DEMONSTRADA",
              "UTILIDADE COGNITIVA DEMONSTRADA", "EXPERIMENTAL", "REDUNDÂNCIA DEMONSTRADA", "SEM EVIDÊNCIA SUFICIENTE"}


def _dados():
    return json.loads(CLASSIF.read_text(encoding="utf-8"))


def _codenomes():
    return {yaml.safe_load(p.read_text(encoding="utf-8"))["codename"] for p in (RAIZ / "config" / "agents").glob("*.yaml")}


def test_cobre_exatamente_os_24_agentes():
    nomes = [a["agente"] for a in _dados()["agentes"]]
    assert len(nomes) == 24 and len(set(nomes)) == 24
    assert set(nomes) == _codenomes()


def test_categorias_validas_e_definidas():
    d = _dados()
    assert set(d["categorias"]) == CATEGORIAS
    assert {a["classificacao"] for a in d["agentes"]} <= CATEGORIAS


def test_cada_agente_cita_arquivos_de_evidencia_existentes():
    for a in _dados()["agentes"]:
        assert a["arquivos_de_evidencia"], a["agente"]
        assert a["evidencia"].strip() and a["funcao"].strip()
        for arq in a["arquivos_de_evidencia"]:
            assert (RAIZ / arq).is_file(), f"{a['agente']}: {arq} não existe"


def test_cada_categoria_usada_cita_evidencia_e_nenhum_agente_e_financeiro():
    por_cat = {}
    for a in _dados()["agentes"]:
        por_cat.setdefault(a["classificacao"], []).append(a)
    for cat, itens in por_cat.items():
        assert all(a["arquivos_de_evidencia"] for a in itens), cat
    # a evidência registrada (24-X) não demonstra contribuição financeira de nenhum agente
    assert "CONTRIBUIÇÃO FINANCEIRA DEMONSTRADA" not in por_cat


def test_seguranca_inclui_sentinel_e_motor_de_risco_nao_e_agente():
    por = {a["agente"]: a["classificacao"] for a in _dados()["agentes"]}
    assert por["SENTINEL"] == "ESSENCIAL PARA SEGURANÇA"
    assert por["GUARDIAN"] == "REDUNDÂNCIA DEMONSTRADA"
