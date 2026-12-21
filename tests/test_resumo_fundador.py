"""Resumo 'preciso agir?' do fundador: só reorganiza campos que /api/central já traz; nada é inventado."""
import copy

import pytest

from palacio.resumo_fundador import resumo_fundador

BASE = {"protecoes": {"sistema_parado": False, "liquidando": False, "trabalhador_ativo": True,
                      "testnet": {"contas_paradas": 0, "protecao_falhando": [], "ordens_a_conciliar": 0}},
        "recuperacao": {"automatica": False, "itens": [], "pendentes": 0}, "alertas_detalhados": [], "disponibilidade": {"status": "ok"},
        "falhas_recuperadas": [{"agente": "ORACLE"}, {"agente": "PULSE"}],
        "monitoramento_externo": {"situacao": "não verificado por este servidor"}}


def _com(**kw):
    c = copy.deepcopy(BASE)
    c.update(kw)
    return c


def test_tudo_ok_mas_lista_o_nao_verificado_e_as_recuperacoes():
    r = resumo_fundador(BASE)
    assert r["nivel"] == "tudo_ok"
    assert r["exige_intervencao"] is False and r["recuperadas_automaticamente"] == 2 and r["dinheiro_real"] is False
    assert any("monitoramento externo" in x for x in r["nao_verificado"])


@pytest.mark.parametrize("mut,chave", [
    ({"protecoes": {**BASE["protecoes"], "sistema_parado": True}}, "sistema_parado"),
    ({"protecoes": {**BASE["protecoes"], "trabalhador_ativo": False}}, "trabalhador_parado"),
    ({"protecoes": {**BASE["protecoes"], "testnet": {"contas_paradas": 0, "protecao_falhando": ["conta1"], "ordens_a_conciliar": 0}}}, "protecao_falhando"),
    ({"protecoes": {**BASE["protecoes"], "testnet": {"contas_paradas": 0, "protecao_falhando": [], "ordens_a_conciliar": 2}}}, "ordens_a_conciliar"),
    ({"recuperacao": {"itens": [], "pendentes": 1}}, "incidentes_pendentes"),
    ({"disponibilidade": {"status": "degradado"}}, "servico"),
    ({"alertas_detalhados": [{"chave": "monitor:x", "gravidade": "alta", "texto": "disco cheio"}]}, "monitor:x"),
])
def test_cada_condicao_grave_exige_intervencao(mut, chave):
    r = resumo_fundador(_com(**mut))
    assert r["exige_intervencao"] is True and r["nivel"] == "agir_agora"
    assert chave in {m["chave"] for m in r["motivos"]}
    assert all(m["campo_de_origem"] for m in r["motivos"])


def test_alerta_medio_ou_baixo_so_observa():
    r = resumo_fundador(_com(alertas_detalhados=[{"chave": "fonte:x", "gravidade": "baixa", "texto": "fonte x instável"},
                                                 {"chave": "ia:y", "gravidade": "media", "texto": "IA perto do teto"}]))
    assert r["exige_intervencao"] is False and r["nivel"] == "observar" and len(r["observar"]) == 2


def test_conta_de_teste_parada_so_observa():
    p = {**BASE["protecoes"], "testnet": {"contas_paradas": 1, "protecao_falhando": [], "ordens_a_conciliar": 0}}
    r = resumo_fundador(_com(protecoes=p))
    assert r["nivel"] == "observar" and not r["exige_intervencao"]


def test_alerta_repetido_nao_duplica_motivo():
    a = {"chave": "servico", "gravidade": "alta", "texto": "serviço: degradado"}
    r = resumo_fundador(_com(alertas_detalhados=[a], disponibilidade={"status": "degradado"}))
    assert [m["chave"] for m in r["motivos"]].count("servico") == 1


def test_ausencia_de_campos_nunca_vira_tudo_ok():
    r = resumo_fundador({})
    assert r["nivel"] == "indeterminado" and r["exige_intervencao"] is False and r["nao_verificado"]
    assert resumo_fundador(None)["nivel"] == "indeterminado"
    r2 = resumo_fundador({"alertas_detalhados": []})          # sem 'protecoes': o que falta fica listado
    assert any(x.startswith("protecoes") for x in r2["nao_verificado"])


def test_nao_altera_a_entrada():
    c = _com(alertas_detalhados=[{"chave": "k", "gravidade": "alta", "texto": "t"}])
    antes = copy.deepcopy(c)
    resumo_fundador(c)
    assert c == antes


def test_funciona_sobre_a_central_real(tmp_path):
    pytest.importorskip("fastapi")
    from datetime import datetime, timezone
    from palacio.central import central
    from test_service_api import make
    c = central(make(tmp_path), {}, datetime(2026, 12, 21, tzinfo=timezone.utc))
    r = resumo_fundador(c)
    assert r["nivel"] in ("agir_agora", "observar", "tudo_ok") and isinstance(r["manchete"], str)
    assert "protecoes" in c and not any(x.startswith("protecoes") for x in r["nao_verificado"])
