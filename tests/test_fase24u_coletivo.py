"""24-U: hierarquia, memória, aprendizado, metacognição, academia, conselho, painel e demonstração."""
import json
import sqlite3
import sys
from pathlib import Path

import pytest

from palacio.agents.registry import load_agents
from palacio.coletivo import academia as AC, aprendizado as A, conselho as CS, hierarquia as H, metacognicao as MC, painel as P
from palacio.coletivo.memoria import Memoria

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "fase24" / "evolucao_24u"))
import demonstracao  # noqa: E402

D, ATE = "2026-01-01", "2026-06-01"


def resp(**k):
    return json.dumps({"resposta": None, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "", **k}, ensure_ascii=False)


def test_hierarquia_cobre_os_24_sem_ciclo_e_executor_so_simula():
    agentes = load_agents(ROOT / "config")
    assert set(H.PAPEIS) == set(agentes) and len(H.PAPEIS) == 24 and {p.nivel for p in H.PAPEIS.values()} == set(range(1, 9))
    for nome in H.PAPEIS:
        assert H.cadeia(nome)[-1] == H.DONO
    assert all(H.PAPEIS[a].superior == H.DONO for a in H.INDEPENDENTES)
    assert agentes["EXECUTOR"].tools == {"simulated_broker"}
    assert H.markdown().count("### ") == 24


def test_nenhum_superior_ignora_veto():
    r = H.decisao_final("APOIAR", {"GUARDIAN": "limite diário"})
    assert r["postura"] == "ABSTER" and r["simulada"]


def _mem():
    m = Memoria()
    m.registrar_experiencia("x", D, "ORACLE", "v1", "calculo", "c", "conta de lotes", "errada", [], 0.9)
    m.registrar_erro("e", D, "x", "matematico", "soma errada", "sem conferência", "conferir", "AUDITOR")
    m.publicar("k", D, "licao", "conferir a conta de lotes", "erro e", D, "2027-01-01", erro="e")
    return m


def test_memoria_so_acrescenta_e_detecta_adulteracao(tmp_path):
    m = _mem()
    for sql in ("UPDATE erros SET erro='x'", "DELETE FROM experiencias"):
        with pytest.raises(sqlite3.IntegrityError):
            m.db.execute(sql)
    assert m.integra()
    m.db.execute("DROP TRIGGER erros_update")
    m.db.execute("UPDATE erros SET erro='outro'")
    assert not m.integra()


def test_hipotese_nao_vira_conhecimento_sem_validacao_independente():
    m = _mem()
    assert m.recuperar("conta de lotes", ATE) == [] and m.recuperar("conta de lotes", ATE, somente_validado=False)
    with pytest.raises(PermissionError):
        m.promover("k", D)
    for autor in ("AUDITOR", "ORACLE"):                                           # autor do erro e agente corrigido
        with pytest.raises(PermissionError):
            m.registrar_validacao("e", D, autor, 30, 10, 30, 0, "")
    assert m.registrar_validacao("e", D, "CHALLENGER", 10, 1, 10, 0, "") == "rejeitada"          # poucos casos
    assert m.registrar_validacao("e", D, "CHALLENGER", 30, 10, 29, 1, "") == "rejeitada"         # regressão
    with pytest.raises(PermissionError):
        m.promover("k", D)
    assert m.registrar_validacao("e", D, "CHALLENGER", 30, 10, 29, 0, "") == "aprovada"
    m.promover("k", "2026-02-01")
    assert m.recuperar("conta de lotes", ATE)[0]["versao"] == 2
    assert m.recuperar("conta de lotes", "2026-01-15") == []                      # no passado ainda era hipótese
    assert m.recuperar("conta de lotes", "2028-01-01") == []                      # validade vencida
    m.invalidar("k", "2026-03-01", "contraexemplo")
    assert m.recuperar("conta de lotes", ATE, somente_validado=False) == []
    with pytest.raises(PermissionError):
        m.promover("k", "2026-04-01")


@pytest.mark.parametrize("segredo", ["sk-ant-api03-abcdefgh", "senha=hunter2hunter", "postgresql://u:p4ss@host/db", "123456789:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"])
def test_memoria_recusa_segredos(segredo):
    m = Memoria()
    with pytest.raises(ValueError):
        m.registrar_experiencia("x", D, "PULSE", "v1", "t", "c", segredo, "r", [], None)
    assert m.experiencias("PULSE", ATE) == []


def test_classificacao_e_resultado_financeiro():
    assert set(A.classificar(resp(resposta=5, justificativa="2+2 = 5"))) >= {"matematico", "excesso_confianca"}
    assert A.classificar(resp(resposta=4, justificativa="2+2 = 4")) == []
    assert A.classificar('{"resposta": 1', "max_tokens") == ["falha_ferramenta"]
    assert A.resultado_financeiro(-10, []) == "processo_sem_falha_detectada_perda"
    assert A.resultado_financeiro(+10, ["dado vencido"]) == "erro_de_processo"


def test_revisao_periodica_aponta_recorrencia():
    m = _mem()
    m.registrar_erro("e2", D, "x", "matematico", "outra soma", "?", "conferir", "AUDITOR")
    r = A.revisao_periodica(m, D, ATE)
    assert r["recorrentes"] == [{"agente": "ORACLE", "categoria": "matematico", "ocorrencias": 2}] and r["hipoteses_pendentes"] == 1


def test_metacognicao():
    m = _mem()
    a = MC.autoavaliar("ORACLE", "calculo", set(), m, ATE)
    assert a["abster"] and a["silenciar"] and "noticias" in a["faltam"] and "TREND" in a["encaminhar_para"] and a["pedir_revisao"]
    b = MC.autoavaliar("TREND", "calculo", {"market_data"}, m, ATE, confianca=0.9)
    assert not (b["abster"] or b["silenciar"] or b["pedir_revisao"] or b["encaminhar_para"])
    assert not MC.autoavaliar("CHALLENGER", "calculo", set())["silenciar"]          # contestação não é calada


def test_academia_particoes_disjuntas_reprodutiveis_e_separadas_da_24t():
    conjuntos = {p: AC.gerar(p) for p in AC.PARTICOES}
    assert conjuntos["treino"] == AC.gerar("treino")
    textos = [{e.enunciado for e in c} for c in conjuntos.values()]
    assert all(len(t) == 80 for t in textos) and not (textos[0] & textos[1] or textos[0] & textos[2] or textos[1] & textos[2])
    from palacio.cognicao import bateria_t as B                                      # só o conjunto de avaliação, nunca o holdout
    oficiais = {i.prompt.split("\n")[0] for i in B.gerar_t("24t-A", 15)}
    assert not any(o in t for o in oficiais for c in textos for t in c)
    for e in conjuntos["avaliacao"]:
        assert AC.corrigir(e, e.gabarito) and not AC.corrigir(e, "xyz" if e.gabarito != "xyz" else None)


def test_conselho_mesma_origem_e_uma_voz_e_nao_apoia_conta_errada():
    boa = resp(resposta="SUBIR", ids=["ev1"], justificativa="ok")
    iguais = {a: {"resposta": boa, "origem": "haiku"} for a in ("ORACLE", "PULSE", "STRATEGIST")}
    r = CS.deliberar(iguais, {"ev1"})
    assert r["agentes_com_posicao"] == 3 and r["vozes_independentes"] == 1 and r["postura"] == "ABSTER"
    duas = {**iguais, "TREND": {"resposta": boa, "origem": "medias"}}
    assert CS.deliberar(duas, {"ev1"})["postura"] == "APOIAR SUBIR"
    assert CS.deliberar(duas, {"ev1"}, objecoes=["falta liquidez"])["postura"] == "ABSTER"
    assert CS.deliberar(duas, {"ev1"}, vetos={"SENTINEL": "dado vencido"})["postura"] == "ABSTER"
    with pytest.raises(ValueError):
        CS.deliberar(duas, {"ev1"}, vetos={"MAGNUS": "x"})
    ruim = CS.deliberar({"ORACLE": {"resposta": resp(resposta=5, ids=["nao-existe"], justificativa="2+2 = 5"), "origem": "h"}}, set())
    assert len(ruim["achados"]["ORACLE"]) == 2 and ruim["agentes_com_posicao"] == 0


def test_painel_nao_inventa_nota_nem_custo():
    p = {x["agente"]: x for x in P.montar(_mem(), ATE)}
    assert len(p) == 24 and p["ORACLE"]["competencia_analitica"] == "evidência insuficiente" and p["ORACLE"]["custo_usd"] is None
    assert p["ORACLE"]["competencia_funcional"] is None and p["ORACLE"]["melhorias_comprovadas"] == 0 and p["ORACLE"]["historico"]["erros"] == 1


def test_demonstracao_reproduzivel_com_limites():
    a = demonstracao.executar()
    assert a == demonstracao.executar() and a["cadeia_integra"] and a["ciclo"]["veredito"] == "aprovada"
    c = a["comparacao"]
    assert c["atual_sem_memoria"] == c["memoria_so_hipotese"] and c["atual_sem_memoria"]["total"] == 20
    assert c["memoria_validada"] == {"soma": "20/20", "transcricao": "20/20", "formula": "0/20", "nenhum": "20/20", "total": 60}
    assert c["referencia_deterministica"]["total"] == 80 and a["recuperacao_irrelevante"] == 0
