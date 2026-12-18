"""24-S Missão 5: as alternativas de persistência (leitura/coalescido/atomico) produzem as MESMAS decisões, ordens e auditoria que o motor base,
com menos SELECT/COMMIT, e continuam recuperáveis. A produção (events.py/store.py) não é tocada."""
import json
from dataclasses import replace

import pytest

from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente

MOTORES = ("base", "leitura", "coalescido", "atomico")
CICLOS = 6


def _rodar(pasta, motor):
    amb = Ambiente(pasta, clock=lambda: C.AGORA.timestamp(), motor=motor)
    saidas = []
    for i in range(CICLOS):
        r = amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
        saidas.append(json.dumps({k: r.get(k) for k in ("decision", "fill")}, sort_keys=True, default=str))
    return amb, saidas


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    amb, s = _rodar(tmp_path_factory.mktemp("base"), "base")
    info = _info(amb)
    amb.fechar()
    return s, info


def _info(amb):
    db = amb.store.db
    return {"audit_ok": amb.store.verify_audit(), "ordens": db.execute("SELECT COUNT(*) FROM orders")[0][0],
            "reunioes": len(amb.store.agent_states()) and db.execute("SELECT COUNT(*) FROM audit WHERE event='meeting'")[0][0]}


@pytest.mark.parametrize("motor", MOTORES[1:])
def test_mesmas_decisoes_ordens_e_auditoria_integra(tmp_path, base, motor):
    amb, saidas = _rodar(tmp_path, motor)
    info = _info(amb)
    amb.fechar()
    assert saidas == base[0]
    assert info == base[1] and info["audit_ok"]


def test_estado_final_dos_agentes_apos_fechar_e_igual_ao_do_motor_base(tmp_path_factory):
    finais = {}
    for m in ("base", "coalescido"):
        amb, _ = _rodar(tmp_path_factory.mktemp(m), m)
        amb.fechar()
        finais[m] = {a: (d.get("status"), d.get("current_meeting_id")) for a, d in amb.store.agent_states().items()}
    assert finais["base"] == finais["coalescido"]


def test_cache_de_leitura_elimina_selects_de_estado(tmp_path):
    cont = {"n": 0}
    amb = Ambiente(tmp_path, clock=lambda: C.AGORA.timestamp(), motor="leitura")
    orig = amb.store.db.execute

    def conta(sql, *a, **k):
        if "FROM agent_state" in sql.replace("\n", " "):
            cont["n"] += 1
        return orig(sql, *a, **k)
    amb.store.db.execute = conta
    amb.ciclo(replace(C.contexto_na_hora(0), portfolio=amb.broker.portfolio))
    amb.fechar()
    assert cont["n"] <= 1                                           # no máximo a carga inicial (o motor base faz ~115 por ciclo)


def test_motor_desconhecido_nao_ativa_nada_diferente_da_producao(tmp_path):
    amb = Ambiente(tmp_path, clock=lambda: C.AGORA.timestamp())
    assert amb.motor == "base" and type(amb.pipe.office).__name__ == "Office"
    amb.fechar()
