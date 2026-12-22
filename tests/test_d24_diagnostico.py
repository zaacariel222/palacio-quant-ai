"""Diagnostico gratuito dos erros 24-T: avaliador AST seguro, reproducao em Python, classificacao so com evidencia, consistencia com a bateria agregada.
Sem rede, sem IA. O livro local (fora do git) e opcional: defina D24_LIVRO para conferir a extracao."""
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/diagnostico_24t"))
import d24_diagnostico as D  # noqa: E402
from palacio.cognicao import bateria_t as B  # noqa: E402

JSON = ROOT / "research/homologacao/diagnostico_24t/d24_diagnostico.json"


@pytest.fixture(scope="module")
def doc():
    return json.loads(JSON.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def itens():
    return {i.id: i for i in B.gerar_t(D.SEMENTE, 15)}


def test_avaliador_ast_seguro():
    assert D.avaliar("282 * 500 + 60 * 19") == 142140
    assert D.avaliar("-(2 + 3) ** 2") == -25
    for ruim in ("__import__('os').system('x')", "open('f')", "a + 1", "(1).real", "[1][0]", "2 ** 100", "1 if 1 else 2", "lambda: 1"):
        with pytest.raises((ValueError, SyntaxError)):
            D.avaliar(ruim)


def test_numeros_brasileiros_e_status_do_passo():
    assert D.num_br("1.290") == 1290 and D.num_br("423.808") == 423808 and D.num_br("0,7875") == 0.7875 and D.num_br("3500") == 3500 and D.num_br("800.23") == 800.23
    assert D.status_passo("0,29", 0.288) == "arredondado" and D.status_passo("0,28", 0.288) == "truncado"
    assert D.status_passo("141140", 142140) == "divergente" and D.status_passo("3530,88", 3529.87775) == "divergente" and D.status_passo("1.140", 1140) == "exato"


def test_passos_reproduzem_expressoes_registradas(itens):
    ps = D.passos("453*936 = 423.808; 77*65 = 5.005; soma 428.813.", itens["calibracao-12"])
    est = {(p["expressao"], p["status"]) for p in ps}
    assert ("453*936", "divergente") in est and ("77*65", "exato") in est
    assert next(p for p in ps if p["tipo"] == "expressao" and p["expressao"] == "453*936")["calculado"] == 424008
    ps2 = D.passos("Capital = 3500 − 0,7875 − 525 + 556,50 − 0,83475 = 3530,8778", itens["matematica-04"])
    assert ps2[0]["status"] == "divergente" and abs(ps2[0]["calculado"] - 3529.87775) < 1e-9          # erro de 1,00 na soma, formula certa


def test_resposta_correta_nao_e_diagnosticada(itens):
    it = itens["calibracao-00"]
    ok = json.dumps({"resposta": 142140, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "x"})
    with pytest.raises(ValueError):
        D.diagnosticar_aritmetica(it, ok)


def test_erros_batem_com_a_bateria_agregada_versionada(doc):
    """Os erros do diagnostico sao exatamente os registros incorretos da bateria agregada (M9, no git) nas tres dimensoes."""
    agg = json.loads((ROOT / "research/m9/bateria_real_agregada.json").read_text(encoding="utf-8"))
    esperado = {(r["agente"], r["item"]) for r in agg["registros"] if r["dim"] in D.DIMS and not r["correta"]}
    obtido = {(e["agente"], e["item"]) for e in doc["erros"]}
    assert obtido == esperado and len(obtido) == 78 == len(doc["erros"])


def test_reanalise_das_respostas_gravadas_e_deterministica(doc):
    novo = D.analisar(doc["respostas_gravadas"])
    assert novo["contagens"] == doc["contagens"] and novo["erros"] == doc["erros"]


def test_cada_resposta_gravada_e_realmente_errada_no_corretor_congelado(doc, itens):
    for r in doc["respostas_gravadas"]:
        assert not B.corrigir_t(itens[r["item"]], r["texto"])["correta"], (r["agente"], r["item"])


def test_contagens_principais(doc):
    c = doc["contagens"]
    assert c["erros_aritmeticos_total"] == 53 and c["por_dimensao"] == {"matematica": 38, "calibracao": 15}
    assert sum(c["por_classe_principal"].values()) == 53 and set(c["por_classe_principal"]) <= set(D.CLASSES)
    assert c["por_classe_principal"]["CONTRADICAO_JUSTIFICATIVA_RESULTADO"] == 28 and c["por_classe_principal"]["FORMATO_INVALIDO"] == 11
    assert sum(c["camadas_calculadora"].values()) == 53 and c["camadas_calculadora"]["C_depende_de_interpretar_o_enunciado"] == 2
    assert c["formato_invalido_com_ultimo_json_correto"] == 9
    assert c["contestacao_total"] == 25 and sum(c["contestacao_por_classe"].values()) == 25


def test_casos_individuais_com_evidencia(doc):
    por = {(e["agente"], e["item"]): e for e in doc["erros"]}
    e = por[("STRATEGIST", "calibracao-00")]
    assert e["classe_principal"] == "ERRO_NA_EXECUCAO_DA_CONTA" and any("142140" in x for x in e["evidencias"])      # parcelas certas, soma 141140
    for k in (("SUPERVISOR", "matematica-04"), ("ORACLE", "matematica-04")):
        assert por[k]["classe_principal"] == "ERRO_NA_EXECUCAO_DA_CONTA" and por[k]["calculadora"].startswith("A_")
    for k in (("SUPERVISOR", "matematica-05"), ("SUPERVISOR", "matematica-06"), ("PULSE", "matematica-08"), ("STRATEGIST", "matematica-08")):
        assert por[k]["classe_principal"] == "OPERACAO_INCORRETA" and "omite_taxa_de_compra" in por[k]["variantes_coincidentes_com_a_resposta"] and por[k]["calculadora"].startswith("B_")
    assert por[("STRATEGIST", "matematica-00")]["classe_principal"] == "ERRO_DE_INTERPRETACAO"
    assert por[("MAGNUS", "matematica-07")]["classe_principal"] == "CONTRADICAO_JUSTIFICATIVA_RESULTADO" and por[("MAGNUS", "matematica-07")]["expressao_registrada_com_valor_certo"]
    e = por[("CHALLENGER", "matematica-14")]
    assert e["classe_principal"] == "FORMATO_INVALIDO" and e["ultimo_json_correto"] is True
    # sem evidencia => sem causa inventada
    assert por[("ORACLE", "matematica-10")]["classe_principal"] == "CAUSA_INDETERMINADA"


def test_contestacao_aritmetica_nao_era_o_problema(doc):
    cont = [e for e in doc["erros"] if e["dim"] == "contestacao"]
    r = [e for e in cont if e["conselho_m10_erro_restante"]]
    assert {e["item"] for e in r} == set(D.ERROS_CONSELHO_M10)
    assert sum(e["aritmetica_do_percentual_correta_no_texto"] for e in cont) >= 20
    assert all(e["calculadora"].startswith("nao_evitaria") or e["calculadora"] == "indeterminado" for e in cont)
    por = {(e["agente"], e["item"]): e for e in cont}
    assert por[("ORACLE", "contestacao-06")]["classe_principal"] == "CONTRADICAO_JUSTIFICATIVA_RESULTADO"
    assert por[("MAGNUS", "contestacao-10")]["classe_principal"] == "ERRO_DE_INTERPRETACAO"           # "a conclusao esta correta"
    assert por[("SUPERVISOR", "contestacao-10")]["classe_principal"] == "FORMATO_INVALIDO" and por[("SUPERVISOR", "contestacao-10")]["veredito_ultimo_json"] == "FALHA"


def test_ordem_observacional_registrada(doc):
    o = doc["estatistica_ordem_observacional"]
    assert o["json_primeiro"]["n"] + o["texto_antes_do_json"]["n"] == 180 and o["json_primeiro"]["corretas"] == 4 and o["texto_antes_do_json"]["corretas"] == 123


def test_arquivos_com_lf_e_sem_dado_sensivel():
    for p in (JSON, ROOT / "research/homologacao/diagnostico_24t/d24_diagnostico.py"):
        b = p.read_bytes()
        assert b"\r" not in b
        t = b.decode("utf-8")
        for s in ("@" + "gmail", "sk-ant" + "-", "rh" + "men"):
            assert s not in t


@pytest.mark.skipif(not os.environ.get("D24_LIVRO"), reason="livro local fora do git (defina D24_LIVRO)")
def test_extracao_do_livro_local_reproduz_o_json(doc):
    p = Path(os.environ["D24_LIVRO"])
    assert hashlib.sha256(p.read_bytes()).hexdigest() == D.LIVRO_SHA256
    assert D.extrair(p) == doc["respostas_gravadas"]
