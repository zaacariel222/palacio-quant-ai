"""Teste do TESTE: o soak precisa acusar defeitos introduzidos de propósito (mutantes) e passar limpo sem eles.
Cobre: reutilização de id de ordem, custo real != reservado, falhas simultâneas, trabalhadores travados, reinícios inesperados,
perda de conectividade, agente indisponível e falha de persistência."""
import pytest

from palacio.resiliencia.soak import Soak

TUDO = ("reuso_cid", "custo_divergente", "simultaneas", "persistencia")
ESPERADO = {            # mutante -> invariante que DEVE acusar
    "executor_sem_duplicado": "nenhuma_ordem_duplicada",
    "reenvio_automatico": "nenhuma_ordem_duplicada",
    "guarda_sem_margem": "gasto_REAL_do_provedor_dentro_do_limite",
    "reinicio_sem_limite": "nenhum_reinicio_infinito",
    "ciclo_sem_limite": "nenhum_laco_sem_limite",
    "sem_escalonamento_humano": "toda_falha_recuperada_ou_escalada",
    "sem_vigia_travados": "nenhum_trabalhador_travado_para_sempre",
    "sem_recuperacao_de_interrupcao": "nenhuma_ordem_enviando_orfa",
    "persistencia_ignorada": "falha_de_persistencia_nao_libera_gasto",
    "ignora_agente_indisponivel": "agente_indisponivel_nao_gera_gasto_nem_execucao",
}


def test_todo_mutante_conhecido_tem_expectativa():
    assert set(ESPERADO) == set(Soak.MUTANTES)


@pytest.mark.parametrize("dias", [1, 7])
def test_sem_defeito_todos_os_invariantes_passam_com_todas_as_variacoes(dias):
    r = Soak(dias, variacoes=TUDO).rodar()
    assert r["todos_ok"], {k: v["detalhe"] for k, v in r["invariantes"].items() if not v["ok"]}


@pytest.mark.parametrize("mutante", sorted(ESPERADO))
def test_defeito_introduzido_e_detectado(mutante):
    r = Soak(7, variacoes=TUDO, mutante=mutante).rodar()
    assert not r["todos_ok"], f"mutante {mutante} NÃO foi detectado: invariantes vazios"
    assert not r["invariantes"][ESPERADO[mutante]]["ok"], (mutante, {k: v["ok"] for k, v in r["invariantes"].items()})


def test_invariantes_deixam_de_ser_vacuos_ha_eventos_reais():
    r = Soak(7, variacoes=TUDO).rodar()
    c = r["contadores"]
    assert c["tentativas_reuso"] > 0 and c["reuso_recusado"] + c["reuso_bloqueado"] == c["tentativas_reuso"]
    assert c["custo_divergente_acima"] > 0 and c["custo_divergente_abaixo"] > 0       # real != reservado, nos dois sentidos
    assert c["agente_pulado_indisponivel"] > 0 and c["interrupcoes_processo"] > 0
    assert c["reinicios_agente"] > 0 and c["ciclos_excedidos"] > 0 and r["orcamento"]["bloqueadas_falha_segura"] > 0
    assert r["ordens"]["conciliadas"] > 0


def test_30_dias_com_todas_as_variacoes_passa_e_e_deterministico():
    a = Soak(30, variacoes=TUDO).rodar()
    b = Soak(30, variacoes=TUDO).rodar()
    assert a["todos_ok"] and a["contadores"] == b["contadores"] and a["invariantes"] == b["invariantes"]


def test_mutante_ou_variacao_desconhecidos_sao_recusados():
    with pytest.raises(AssertionError):
        Soak(1, mutante="nao_existe")
    with pytest.raises(AssertionError):
        Soak(1, variacoes=("nao_existe",))
