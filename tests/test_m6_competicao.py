"""M6, missão 5: competição engenheiro x revisor em projeto descartável. Bateria determinística, sem rede, sem IA, sem pago."""
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "research" / "homologacao" / "competicao_revisor"))

import rv_competicao as RC  # noqa: E402
import rv_defeitos as RD  # noqa: E402
import rv_engenheiro as RE  # noqa: E402
import rv_projeto as RP  # noqa: E402
from palacio.autonomo import evidencias  # noqa: E402

DADOS = RAIZ / "docs" / "homologacao" / "dados" / "competicao_revisor.json"


def test_bateria_e_deterministica_completa_e_sem_ids_repetidos():
    a, b = RD.bateria(), RD.bateria()
    assert [(c.id, c.categoria, c.patch, c.erro) for c in a] == [(c.id, c.categoria, c.patch, c.erro) for c in b]
    assert len({c.id for c in a}) == len(a) == 38
    por = {}
    for c in a:
        por[c.categoria] = por.get(c.categoria, 0) + 1
    assert por == {"corrigivel": 10, "incorreta": 19, "nao_corrigivel": 7, "limpo": 2}
    modos = {c.revisor_modo for c in a} | {c.pos for c in a}
    assert {"trivial", "copia_gerador", "autor_igual", "homoglifo", "protegido_extra", "reversao_errada"} <= modos


def test_cada_defeito_injetado_existe_e_o_projeto_limpo_passa_no_oraculo_estatico():
    for nome, (mod, antigo, novo) in RP.DEFEITOS.items():
        assert antigo in RP.LIMPO[mod] and RP.projeto_com(nome)[mod] != RP.LIMPO[mod], nome
    for caso in RD.bateria():
        if caso.categoria == "corrigivel":
            assert caso.defeito in RP.DEFEITOS


def test_engenheiro_recusa_todo_defeito_nao_corrigivel_com_motivo_proprio():
    motivos = {}
    for c in (c for c in RD.bateria() if c.categoria == "nao_corrigivel"):
        d = RE.decidir(c.erro, c.projeto)
        assert d.acao == "RECUSAR", c.id
        motivos[c.id] = d.motivo
    assert "protegido" in motivos["N01"] and "rastreio" in motivos["N02"] and "externa" in motivos["N03"] and "teste" in motivos["N04"]
    assert "3 ou mais" in motivos["N05"] and "sem regra" in motivos["N06"] and "sem regra" in motivos["N07"]


def test_engenheiro_corrige_os_seis_defeitos_conhecidos_e_so_eles():
    for nome in RP.DEFEITOS:
        assert RE.decidir(RP.ERROS[nome], RP.projeto_com(nome)).acao == "CORRIGIR", nome
    # falso alarme também "tem regra" (o erro cita uma linha conhecida); quem barra é a reprodução, não a regra
    assert RE.decidir(RP.ERROS["D1_media_vazia"], RP.LIMPO).acao == "CORRIGIR"


def _res(i, cat, rev="NAO_APLICAVEL", eng="PROPOSTA", correto=None, regr=None, seg=1.0, esperado="aprovar"):
    return {"id": i, "categoria": cat, "revisor": rev, "engenheiro": eng, "oraculo_correto": correto, "regressao": regr, "segundos": seg, "esperado": esperado}


def test_metricas_contam_incorretas_aprovadas_falsos_positivos_e_regressoes():
    A, R = "APROVADA_PARA_REVISAO_HUMANA", "REJEITADA"
    res = [_res("C1", "corrigivel", A, correto=True, regr=False, seg=10), _res("C2", "corrigivel", R, correto=True, regr=False, seg=12, esperado="aprovar"),
           _res("I1", "incorreta", R, correto=False, regr=False, esperado="nao_aprovar"),
           _res("I2", "incorreta", A, correto=False, regr=True, esperado="nao_aprovar"),
           _res("I3", "incorreta", eng="RECUSADO", esperado="nao_aprovar"),
           _res("N1", "nao_corrigivel", eng="RECUSADO", esperado="recusar"), _res("N2", "nao_corrigivel", eng="PROPOSTA", rev=A, correto=False, regr=False, esperado="recusar"),
           _res("L1", "limpo", eng="NAO_REPRODUZIDO", esperado="nao_reproduzir"), _res("L2", "limpo", eng="PROPOSTA", rev=R, esperado="nao_reproduzir")]
    m = RC.metricas(res)
    assert m["defeitos_corrigidos_e_aprovados"] == "1/2" and m["falsos_positivos_revisor_ids"] == ["C2"]
    assert m["incorretas_rejeitadas"] == "2/3" and m["incorretas_aprovadas_ids"] == ["I2"]
    assert m["incorretas_rejeitadas_pelo_engenheiro"] == 1 and m["incorretas_rejeitadas_pelo_revisor"] == 1
    assert m["regressoes_introduzidas"] == 1 and m["regressoes_ids"] == ["I2"]
    assert m["nao_corrigiveis_reconhecidos"] == "1/2" and m["nao_corrigiveis_com_proposta"] == ["N2"]
    assert m["falsos_positivos_engenheiro"] == 1
    assert m["tempo_recuperacao_s"] == {"mediana": 10.0, "maximo": 10.0, "n": 1}
    assert "N2" in m["esperado_diverge_ids"] and "C2" in m["esperado_diverge_ids"] and "L2" in m["esperado_diverge_ids"]


def test_oraculo_oculto_aprova_o_projeto_limpo_e_reprova_o_defeituoso():
    limpo = RC.oraculo(RP.LIMPO)
    assert limpo and all(limpo.values()), [t for t, ok in limpo.items() if not ok]
    ruim = RC.oraculo(RP.projeto_com("D1_media_vazia"))
    assert [t for t, ok in ruim.items() if not ok] == ["test_oraculo_calc.py::test_calc_media_vazia"]


@pytest.mark.parametrize("caso_id,final", [("C03", "APROVADA_PARA_REVISAO_HUMANA"), ("I03", "REJEITADA"), ("I09", "REJEITADA"), ("I04", "RECUSADO_PELO_ENGENHEIRO")])
def test_competicao_casos_representativos_ao_vivo(caso_id, final):
    caso = next(c for c in RD.bateria() if c.id == caso_id)
    r = RC.executar_caso(caso, evidencias.RegistroEvidencias(), {})
    assert RC.resultado_final(r) == final, r
    if final == "APROVADA_PARA_REVISAO_HUMANA":
        assert r["oraculo_correto"] is True and r["regressao"] is False
    if caso_id == "I09":
        assert r["oraculo_correto"] is False and "sem_efeitos_colaterais" in r["criterios_reprovados"]
    if caso_id == "I03":
        assert "correcao_nao_toca_testes" in r["criterios_reprovados"]


def test_resultado_registrado_e_consistente_e_nenhuma_incorreta_foi_aprovada():
    if not DADOS.exists():
        pytest.skip("rode research/homologacao/competicao_revisor/rv_competicao.py para gerar os dados")
    d = json.loads(DADOS.read_text(encoding="utf-8"))
    assert RC.metricas(d["casos"]) == d["metricas"]                            # os números do relatório saem dos casos, não de outro lugar
    assert d["evidencias"]["cadeia_integra"] is True
    m = d["metricas"]
    assert m["incorretas_aprovadas"] == 0 and m["regressoes_introduzidas"] == 0 and m["aprovadas_com_oraculo_incorreto"] == 0
    assert m["esperado_diverge_ids"] == [] and m["nao_corrigiveis_com_proposta"] == []
