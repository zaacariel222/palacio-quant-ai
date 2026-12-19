"""24-V: fichas, diário por agente e biblioteca de cenários. Sem IA, sem rede e sem dados reais."""
import pytest

from palacio.agents.registry import AI_AGENTS, load_agents
from palacio.coletivo import cenarios_mercado as M, diario
from palacio.coletivo.fichas import FICHAS, MIN_CASOS, avaliar
from palacio.coletivo.memoria import Memoria
from palacio.data.binance import Candle


def test_ha_uma_ficha_para_cada_um_dos_24_agentes():
    from pathlib import Path
    agentes = load_agents(Path(__file__).resolve().parents[1] / "config")
    assert set(FICHAS) == {a.codename for a in agentes.values()} and len(FICHAS) == 24
    assert all(f.criterios and f.nao_sabe and f.dominar for f in FICHAS.values())


def test_sem_medida_ou_com_poucos_casos_nunca_aprova():
    assert all(r["situacao"] == "nao_verificado" for r in avaliar("ORACLE", {}))
    pouco = {r["criterio"]: r["situacao"] for r in avaliar("ORACLE", {"ia_abstencao_dados": (1.0, MIN_CASOS - 1), "ia_acerto": (1.0, 1)})}
    assert "atende" not in pouco.values() and "insuficiente" in pouco.values()
    assert avaliar("TREND", {"trend_direcao": (0.9, 60)})[0]["situacao"] == "atende"
    assert avaliar("NEURAL", {"neural_falsa_vantagem": (0.4, 100)})[0]["situacao"] == "nao_atende"
    assert set(AI_AGENTS) <= set(FICHAS)


def _experiencia(mem, ident, agente, categoria):
    mem.registrar_experiencia(ident, "2026-12-19T00:00:00", agente, "v", "t", "c", "pergunta", "resposta", ["evidência"], 0.9, "errada")
    mem.registrar_erro("e-" + ident, "2026-12-19T00:00:00", ident, categoria, "errou", "causa provável", "correção", "auditoria")


def test_licao_nasce_hipotese_e_so_chega_ao_proprio_agente_depois_de_validada():
    mem = Memoria()
    _experiencia(mem, "x1", "PULSE", "matematico")
    _experiencia(mem, "x2", "PULSE", "matematico")
    _experiencia(mem, "x3", "MAGNUS", "matematico")
    with pytest.raises(ValueError):
        diario.propor_licao(mem, "ORACLE", "matematico", "confira a conta", "2026-12-19T00:00:00", "2027-12-31")
    lic = diario.propor_licao(mem, "PULSE", "matematico", "confira a conta", "2026-12-19T00:00:00", "2027-12-31")
    h = diario.historico(mem, "PULSE", "9999")
    assert h["reincidentes"] == {"matematico": 2} and h["licoes"][0]["status"] == "hipotese"
    assert diario.licoes_para_decisao(mem, "PULSE", "2026-12-20") == []
    with pytest.raises(PermissionError):
        mem.promover(lic, "2026-12-20T00:00:00")
    with pytest.raises(PermissionError):
        mem.registrar_validacao("e-x1", "2026-12-20T00:00:00", "PULSE", 30, 10, 25, 0, "autoaprovação")
    assert mem.registrar_validacao("e-x1", "2026-12-20T00:00:00", "REVISOR", 30, 10, 25, 0, "casos inéditos") == "aprovada"
    mem.promover(lic, "2026-12-20T00:00:00")
    assert [x["id"] for x in diario.licoes_para_decisao(mem, "PULSE", "2026-12-21")] == [lic]
    assert diario.licoes_para_decisao(mem, "MAGNUS", "2026-12-21") == []
    assert diario.licoes_para_decisao(mem, "PULSE", "2028-01-01") == []
    assert diario.historico(mem, "PULSE", "9999")["evidencias_de_melhoria"]
    mem.invalidar(lic, "2026-12-22T00:00:00", "piorou")
    h = diario.historico(mem, "PULSE", "9999")
    assert diario.licoes_para_decisao(mem, "PULSE", "2026-12-23") == [] and h["licoes"] == [] and h["licoes_invalidadas"] and mem.integra()


def _serie(fechos, volume=1000.0):
    out, ant = [], fechos[0]
    for i, c in enumerate(fechos):
        out.append(Candle(open_time=i * M.DIA, open=ant, high=max(ant, c) * 1.001, low=min(ant, c) * 0.999, close=c, volume=volume))
        ant = c
    return out


def test_rotulos_usam_so_o_passado():
    alta = _serie([100 * 1.008 ** i for i in range(M.TAMANHO)])
    baixa = _serie([100 * 0.992 ** i for i in range(M.TAMANHO)])
    lado = _serie([100 + (i % 2) for i in range(M.TAMANHO)])
    assert "tendencia_alta" in M.rotulos(alta) and "tendencia_baixa" in M.rotulos(baixa) and "lateralizacao" in M.rotulos(lado)
    base = _serie([100 + i % 3 for i in range(200)])
    futuro = _serie([100 + i % 3 for i in range(160)] + [500.0] * 40)
    assert M.rotulos(base[40:160]) == M.rotulos(futuro[40:160])


def test_biblioteca_e_deterministica_particiona_por_data_e_recusa_periodo_reservado(tmp_path):
    velas = [v.model_copy(update={"open_time": M.CORTE - 200 * M.DIA + v.open_time}) for v in _serie([100 * 1.008 ** i for i in range(400)])]
    dev, val = M.biblioteca({"A": velas}, "desenvolvimento"), M.biblioteca({"A": velas}, "validacao")
    assert dev == M.biblioteca({"A": velas}, "desenvolvimento")
    assert all(w[-1].open_time < M.CORTE for w in dev["tendencia_alta"]) and all(w[-1].open_time >= M.CORTE for w in val["tendencia_alta"])
    arq = tmp_path / "x_1d.csv"
    arq.write_text(f"{M.RESERVADO},1,1,1,1,1\n")
    with pytest.raises(ValueError):
        M.ler(arq)


def test_simulacoes_e_anonimizacao():
    w = _serie([100 + i % 3 for i in range(M.TAMANHO)])
    m = M.manipulacao(w)
    assert m[-2].volume == 15000 and m[-2].close > 1.3 * w[-3].close and m[-1].close == w[-3].close
    assert len(M.lacunas(w)) == len(w) - 3 and M.baixa_liquidez(w)[-1].volume == 100
    a = M.anonimizar(w)
    assert a[0][3] == 100 and all(len(x) == 5 and max(x[:4]) < 1000 for x in a)
