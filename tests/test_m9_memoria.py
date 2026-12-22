"""M9 missão 1: memória episódica individual (24 agentes), persistência real após reinício e vazamento temporal."""
import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from palacio.evolucao import ev_memoria as EM

RAIZ = Path(__file__).resolve().parents[1]
PY = sys.executable


def _dec(m, agente="ORACLE", id="e1", em="2026-03-01T10:00:00Z", regime="alta", tipo="matematica", texto="calcule o capital final com taxas", conf=0.9):
    return m.registrar_decisao(id=id, agente=agente, versao_agente="v1", decidido_em=em, dados_ate=em, regime=regime, tipo_tarefa=tipo,
                               contexto=texto, decisao="COMPRAR", confianca=conf, evidencias=["candle:1h", "funding"])


def test_vinte_e_quatro_agentes_aceitos_e_desconhecido_recusado(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    assert len(EM.AGENTES) == 24
    for i, a in enumerate(EM.AGENTES):
        _dec(m, agente=a, id=f"x{i}")
    with pytest.raises(ValueError):
        _dec(m, agente="INEXISTENTE", id="zz")


def test_registro_tem_todos_os_campos_pedidos(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m)
    m.registrar_resultado("e1", "ORACLE", "2026-03-02T10:00:00Z", resultado="perda de 2%")
    m.registrar_avaliacao("e1", "ORACLE", "2026-03-02T11:00:00Z", qualidade="ruim", possivel_erro="confiança alta sem evidência de volume")
    m.registrar_hipotese("e1", "ORACLE", "2026-03-02T12:00:00Z", hipotese="exigir confirmação de volume", estado="candidata")
    v = m.visao("2026-03-03T00:00:00Z")
    e = v.obter("e1", "ORACLE")
    for campo in ("id", "agente", "versao_agente", "contexto", "regime", "decisao", "confianca", "evidencias", "resultado", "qualidade",
                  "possivel_erro", "hipotese_melhoria", "estado_validacao"):
        assert campo in e, campo
    assert e["estado_validacao"] == "candidata" and e["qualidade"] == "ruim"


def test_estado_de_validacao_invalido_e_hipotese_nao_nasce_validada(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m)
    with pytest.raises(ValueError):
        m.registrar_hipotese("e1", "ORACLE", "2026-03-02T12:00:00Z", hipotese="x", estado="validada")   # validação só via reflexion/revisor
    with pytest.raises(ValueError):
        m.registrar_hipotese("e1", "ORACLE", "2026-03-02T12:00:00Z", hipotese="x", estado="qualquer")


def test_dados_ate_posterior_a_decisao_e_recusado(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    with pytest.raises(ValueError, match="futuro"):
        m.registrar_decisao(id="f", agente="ORACLE", versao_agente="v1", decidido_em="2026-03-01T10:00:00Z", dados_ate="2026-03-01T11:00:00Z",
                            regime="alta", tipo_tarefa="t", contexto="c", decisao="d", confianca=0.5, evidencias=[])


def test_segredo_recusado(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    with pytest.raises(ValueError):
        _dec(m, texto="use " + "sk-" + "ant-abcdefghijklmnop para chamar")


def test_append_only_e_cadeia(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m)
    assert m.integra()
    with pytest.raises(Exception):
        m._db.execute("UPDATE eventos SET payload='{}'")
    with pytest.raises(Exception):
        m._db.execute("DELETE FROM eventos")
    with pytest.raises(ValueError):
        _dec(m)                                              # id repetido


def test_vazamento_temporal_resultado_futuro_nao_aparece(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m, id="a", em="2026-03-01T10:00:00Z")
    m.registrar_resultado("a", "ORACLE", "2026-03-05T10:00:00Z", resultado="LUCRO_SECRETO_FUTURO")
    m.registrar_avaliacao("a", "ORACLE", "2026-03-05T11:00:00Z", qualidade="boa", possivel_erro="nenhum")
    antes = m.visao("2026-03-02T00:00:00Z")
    e = antes.obter("a", "ORACLE")
    assert e["resultado"] is None and e["qualidade"] is None                # decisão visível, resultado ainda desconhecido
    assert "LUCRO_SECRETO_FUTURO" not in repr(antes.recuperar("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "capital final"}, k=5))
    depois = m.visao("2026-03-06T00:00:00Z")
    assert depois.obter("a", "ORACLE")["resultado"] == "LUCRO_SECRETO_FUTURO"


def test_vazamento_decisao_futura_invisivel_e_tentativas_de_burlar(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m, id="a", em="2026-03-01T10:00:00Z")
    _dec(m, id="b", em="2026-03-10T10:00:00Z", texto="capital final futuro SEGREDO_B")
    v = m.visao("2026-03-05T00:00:00Z")
    with pytest.raises(KeyError):
        v.obter("b", "ORACLE")
    r = v.recuperar("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "capital final futuro SEGREDO_B"}, k=10)
    assert [x["id"] for x in r] == ["a"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        v.instante = "2030-01-01T00:00:00Z"                                   # não dá para "adiantar" a visão
    with pytest.raises((TypeError, ValueError)):
        m.visao("amanhã")                                                      # instante inválido
    with pytest.raises((TypeError, ValueError)):
        m.visao("2026-03-05T00:00:00")                                         # sem fuso: recusado
    assert not [n for n in dir(m) if n in ("todas", "tudo", "listar", "ler_tudo", "recuperar")]   # sem leitura sem instante
    with pytest.raises(AttributeError):
        m.recuperar("ORACLE", {})                                              # nem existe na memória; só na visão


def test_instante_igual_ao_do_evento_nao_e_visivel(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m, id="a", em="2026-03-01T10:00:00Z")
    assert m.visao("2026-03-01T10:00:00Z").recuperar("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "x"}, k=3) == []


def test_recuperacao_seletiva_com_orcamento_de_tokens(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    for i in range(300):
        reg, tipo = ("alta", "matematica") if i % 3 == 0 else ("baixa", "contestacao")
        _dec(m, id=f"e{i}", em=f"2026-02-{1 + i // 20:02d}T{i % 20:02d}:00:00Z", regime=reg, tipo=tipo, texto=f"caso {i} de {tipo} em regime {reg}")
    v = m.visao("2026-04-01T00:00:00Z")
    r = v.recuperar("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "caso de matematica"}, k=5, orcamento_tokens=60)
    assert 0 < len(r) <= 5
    assert all(x["regime"] == "alta" and x["tipo_tarefa"] == "matematica" for x in r)
    assert sum(x["tokens"] for x in r) <= 60
    assert v.ultima_consulta["linhas_lidas"] < 300                             # não carregou o histórico inteiro
    assert len(v.prompt_lembretes("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "x"}, orcamento_tokens=40)) <= 40 * 4 + 400


def test_isolamento_entre_agentes(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m, agente="ORACLE", id="o1")
    _dec(m, agente="MAGNUS", id="m1")
    v = m.visao("2027-01-01T00:00:00Z")
    assert [x["id"] for x in v.recuperar("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "capital"}, k=9)] == ["o1"]
    with pytest.raises(KeyError):
        v.obter("m1", "ORACLE")


def test_hipotese_candidata_nao_entra_no_prompt_so_validada(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m)
    m.registrar_hipotese("e1", "ORACLE", "2026-03-02T12:00:00Z", hipotese="DICA_CANDIDATA", estado="candidata")
    v = m.visao("2026-04-01T00:00:00Z")
    assert "DICA_CANDIDATA" not in v.prompt_lembretes("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "capital"}, orcamento_tokens=200)
    m.marcar_validada("e1", "ORACLE", "2026-03-03T00:00:00Z", revisor="REVISOR_EXTERNO", evidencia_id="val-1")
    v2 = m.visao("2026-04-01T00:00:00Z")
    assert "DICA_CANDIDATA" in v2.prompt_lembretes("ORACLE", {"regime": "alta", "tipo_tarefa": "matematica", "texto": "capital"}, orcamento_tokens=200)


def test_validar_exige_revisor_diferente_do_agente(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    _dec(m)
    m.registrar_hipotese("e1", "ORACLE", "2026-03-02T12:00:00Z", hipotese="h", estado="candidata")
    with pytest.raises(PermissionError):
        m.marcar_validada("e1", "ORACLE", "2026-03-03T00:00:00Z", revisor="ORACLE", evidencia_id="v")


def test_integridade_detecta_adulteracao(tmp_path):
    p = tmp_path / "m.sqlite"
    m = EM.MemoriaEpisodica(p)
    _dec(m)
    m._db.execute("DROP TRIGGER eventos_update")
    m._db.execute("UPDATE eventos SET payload = replace(payload, 'COMPRAR', 'VENDER')")
    m._db.commit()
    assert not m.integra()


# ---- persistência após reinício REAL (processos novos) ----
_ESCREVER = """
import sys
from palacio.evolucao import ev_memoria as EM
m = EM.MemoriaEpisodica(sys.argv[1])
for i in range(5):
    m.registrar_decisao(id=f"p{i}", agente="PULSE", versao_agente="v2", decidido_em=f"2026-03-0{i+1}T10:00:00Z", dados_ate=f"2026-03-0{i+1}T10:00:00Z",
        regime="lateral", tipo_tarefa="fundamentacao", contexto="spread alto", decisao="WAIT", confianca=0.7, evidencias=["x"])
m.registrar_resultado("p0", "PULSE", "2026-03-02T00:00:00Z", resultado="ok")
"""
_LER = """
import sys
from palacio.evolucao import ev_memoria as EM
m = EM.MemoriaEpisodica(sys.argv[1])
assert m.integra()
v = m.visao("2026-04-01T00:00:00Z")
r = v.recuperar("PULSE", {"regime": "lateral", "tipo_tarefa": "fundamentacao", "texto": "spread"}, k=10)
print(len(r), v.obter("p0", "PULSE")["resultado"])
"""
_QUEDA = """
import os, sys, sqlite3
from palacio.evolucao import ev_memoria as EM
m = EM.MemoriaEpisodica(sys.argv[1])
m._db.execute("BEGIN")
m._db.execute("INSERT INTO eventos(agente,id_exp,tipo,em,payload,anterior,hash) VALUES('PULSE','parcial','decisao','2026-03-09T00:00:00Z','{}','x','y')")
os._exit(1)   # queda no meio da escrita, sem commit
"""


def _rodar(codigo, *args):
    import os
    env = {**os.environ, "PYTHONPATH": str(RAIZ / "src")}
    return subprocess.run([PY, "-c", codigo, *map(str, args)], capture_output=True, text=True, env=env, cwd=RAIZ)


def test_sobrevive_a_reinicio_real_e_a_queda_no_meio_da_escrita(tmp_path):
    p = tmp_path / "persist.sqlite"
    a = _rodar(_ESCREVER, p)
    assert a.returncode == 0, a.stderr
    b = _rodar(_LER, p)
    assert b.returncode == 0, b.stderr
    assert b.stdout.split() == ["5", "ok"]
    q = _rodar(_QUEDA, p)
    assert q.returncode == 1
    c = _rodar(_LER, p)                                                      # linha parcial isolada: nada foi publicado, cadeia íntegra
    assert c.returncode == 0, c.stderr
    assert c.stdout.split() == ["5", "ok"]
