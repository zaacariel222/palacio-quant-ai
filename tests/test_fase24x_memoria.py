"""24-X: segunda auditoria da memória de erros. Cada teste reproduz uma falha encontrada. Sem IA, rede ou dados reais."""
import sqlite3

import pytest

from palacio.coletivo import diario, memoria_erros as ME
from palacio.coletivo.conhecimento import Conhecimento
from palacio.coletivo.memoria import Memoria

FIM = "2027-12-31"


def _erro(**k):
    base = dict(id="x1", agente="TREND", versao="v1", decidido_em="2026-12-01T00:00:00", contexto="lateral", evidencias=(("sinal", "2026-12-01T00:00:00"),),
                decisao="BUY", observado_em="2026-12-02T00:00:00", resultado="preço voltou", categoria="logico", causa_provavel="cruzamento em lateral",
                licao_proposta="abster-se com força baixa", teste_de_validacao="cenários inéditos", risco_de_regressao="perder começo", reversao="invalidar")
    return ME.Erro(**{**base, **k})


def _validar(mem, erro="e-x1", em="2026-12-03T00:00:00", depois=20, revisor="outro", evidencia="casos inéditos"):
    return mem.registrar_validacao(erro, em, revisor, 30, 10, depois, 0, evidencia)


def _base(**k):
    """Um erro, uma lição validada e promovida."""
    mem = Memoria()
    lic = ME.registrar(mem, _erro(**k), "auditor", FIM)
    _validar(mem)
    mem.promover(lic, "2026-12-04T00:00:00")
    return mem, lic


def _textos(mem, ate="2026-12-10T00:00:00", agente="TREND"):
    return [r["texto"] for r in diario.licoes_para_decisao(mem, agente, ate)]


def test_validacao_reprovada_depois_revoga_a_licao():
    mem, _ = _base()
    assert _textos(mem) == ["abster-se com força baixa"]
    assert _validar(mem, em="2026-12-05T00:00:00", depois=5) == "rejeitada"
    assert _textos(mem) == [] and _textos(mem, "2026-12-04T12:00:00") == ["abster-se com força baixa"]   # antes da reprovação
    assert diario.historico(mem, "TREND", "9999")["evidencias_de_melhoria"] == []


def test_segunda_licao_do_mesmo_erro_nao_herda_a_validacao():
    mem, lic = _base()
    for erro in ("e-x1", None):                       # datada no passado, antes da validação
        with pytest.raises(ValueError):
            diario.propor_licao(mem, "TREND", "logico", "LICAO NUNCA TESTADA", "2026-12-02T00:00:00", FIM, erro=erro)
    mem.publicar("por-fora", "2026-12-02T00:00:00", "licao", "LICAO NUNCA TESTADA", "direto", "2026-12-02", FIM, erro="e-x1")
    mem.promover("por-fora", "2026-12-05T00:00:00")   # a camada congelada aceita
    assert _textos(mem) == ["abster-se com força baixa"]
    mem.invalidar(lic, "2026-12-06T00:00:00", "piorou")
    assert _textos(mem) == []                          # quem sobra não herda a validação da invalidada
    _validar(mem, em="2026-12-07T00:00:00")
    assert _textos(mem) == ["LICAO NUNCA TESTADA"]     # só com validação posterior à reversão


def test_so_entradas_do_tipo_licao_e_integras_chegam_a_decisao():
    mem = Memoria()
    ME.registrar(mem, _erro(), "auditor", FIM)
    mem.publicar("inc", "2026-12-02T00:00:00", "incidente", "não é lição", "x", "2026-12-02", FIM, erro="e-x1")
    _validar(mem)
    mem.promover("inc", "2026-12-04T00:00:00")
    assert _textos(mem) == []
    mem, _ = _base()
    mem.db.execute("DROP TRIGGER conhecimento_update")
    mem.db.execute("UPDATE conhecimento SET texto='ADULTERADA'")
    mem.db.commit()
    with pytest.raises(RuntimeError, match="íntegr"):
        _textos(mem)


@pytest.mark.parametrize("revisor,evidencia", [("trend ", "ok"), ("AUDITOR", "ok"), ("outro", " "), (" ", "ok")])
def test_revisor_disfarcado_ou_sem_evidencia_nao_vale(revisor, evidencia):
    mem = Memoria()
    lic = ME.registrar(mem, _erro(), "auditor", FIM)
    _validar(mem, revisor=revisor, evidencia=evidencia)
    mem.promover(lic, "2026-12-04T00:00:00")
    assert _textos(mem) == []


def test_evidencia_futura_em_outro_fuso_nao_entra():
    mem = Memoria()
    lic = ME.registrar(mem, _erro(), "auditor", FIM)
    _validar(mem, em="2026-12-09T23:00:00-03:00")     # = 10/12 02:00 UTC
    mem.promover(lic, "2026-12-04T00:00:00")
    assert _textos(mem, "2026-12-10T00:00:00") == [] and _textos(mem, "2026-12-10T02:00:00")
    mem, lic = _base()
    mem.invalidar(lic, "2026-12-09T23:00:00+03:00", "piorou")     # = 09/12 20:00 UTC, texto "maior" que o instante consultado
    assert _textos(mem, "2026-12-09T21:00:00") == []
    assert diario.licoes_para_decisao(mem, "TREND", "data ruim") == []


def test_registro_grava_em_utc_e_o_futuro_nao_aparece():
    mem = Memoria()
    ME.registrar(mem, _erro(observado_em="2026-12-02T23:00:00-03:00"), "auditor", FIM)     # = 03/12 02:00 UTC
    assert mem.erros("2026-12-03T00:00:00") == [] and mem.experiencias("TREND", "2026-12-03T00:00:00") == []
    assert diario.historico(mem, "TREND", "2026-12-03T00:00:00")["erros"] == []
    assert diario.historico(mem, "TREND", "2026-12-03T02:00:00")["licoes"]


@pytest.mark.parametrize("validade", ["sempre", "31/12/2027", "2026-11-01"])
def test_validade_malformada_ou_vencida_na_origem_e_recusada(validade):
    mem = Memoria()
    with pytest.raises(ValueError):
        ME.registrar(mem, _erro(), "auditor", validade)
    assert mem.experiencias("TREND", "9999") == []
    ME.registrar(mem, _erro(), "auditor", FIM)


def test_validade_malformada_publicada_por_fora_nao_chega():
    mem = Memoria()
    ME.registrar(mem, _erro(), "auditor", FIM)
    mem.invalidar("licao-TREND-logico", "2026-12-02T00:00:00", "troca")
    mem.publicar("eterna", "2026-12-02T00:00:00", "licao", "nunca vence", "x", "2026-12-02", "sempre", erro="e-x1")
    _validar(mem)
    mem.promover("eterna", "2026-12-04T00:00:00")
    assert _textos(mem) == []


@pytest.mark.parametrize("campo", ["licao_proposta", "causa_provavel", "teste_de_validacao"])
def test_falha_no_meio_do_registro_nao_deixa_metade(campo):
    mem = Memoria()
    with pytest.raises(ValueError, match="credencial"):
        ME.registrar(mem, _erro(**{campo: "senha: abcdef123"}), "auditor", FIM)
    assert mem.experiencias("TREND", "9999") == [] and mem.erros("9999") == [] and mem.conhecimento("9999-12-31") == []
    ME.registrar(mem, _erro(), "auditor", FIM)
    assert mem.integra()


def test_id_de_licao_ja_ocupado_nao_quebra_o_registro():
    mem = Memoria()
    mem.publicar("licao-TREND-logico-2", "2026-12-01", "licao", "outra", "x", "2026-12-01", FIM)
    ME.registrar(mem, _erro(), "auditor", FIM)
    assert ME.registrar(mem, _erro(id="x2"), "auditor", FIM) == "licao-TREND-logico-3"


def test_escritores_concorrentes_nao_bifurcam_a_cadeia(tmp_path):
    banco = tmp_path / "m.sqlite"
    a, b = Memoria(banco), Memoria(banco)
    b.db.execute("PRAGMA busy_timeout=50")
    original, tentativas = a._inserir, []

    def inserir_com_intruso(tabela, linha):
        if tabela == "erros":                          # outro processo tenta gravar no meio do registro
            with pytest.raises(sqlite3.OperationalError):
                ME.registrar(b, _erro(id="x2"), "auditor", FIM)
            tentativas.append(1)
        original(tabela, linha)
    a._inserir = inserir_com_intruso
    ME.registrar(a, _erro(), "auditor", FIM)
    ME.registrar(b, _erro(id="x2"), "auditor", FIM)
    assert tentativas and a.integra() and b.integra() and len(a.erros("9999")) == 2


def test_isolamento_entre_agentes_com_nomes_parecidos():
    mem, _ = _base()
    for nome in ("TREN", "TREND_", "trend", "TREND-logico"):
        assert _textos(mem, agente=nome) == []


def test_memoria_institucional_nao_entrega_validacao_do_futuro(tmp_path):
    k = Conhecimento(tmp_path / "k.jsonl")
    campos = dict(texto="conferir", origem="o", evidencia="e", limitacoes="l", contexto="c", valido_de="2026-12-01", valido_ate=FIM)
    k.observar("l1", "2026-12-01", "PULSE", **campos)
    k.revisar("l1", "2026-12-02", "R", "hipotese", evidencia="e")
    k.revisar("l1", "2026-12-03", "R", "evidencia_parcial", evidencia="e")
    k.revisar("l1", "2026-12-20", "R", "validado", evidencia="e",
              prova={"casos_ineditos": 20, "acertos_antes": 1, "acertos_depois": 9, "regressoes": 0, "agentes": ["PULSE"]})
    assert k.para_agente("PULSE", "2026-12-10") == [] and k.para_agente("PULSE", "2026-12-21")
