"""Missão 2 (b): o gasto de IA nunca passa do teto, nem com provedor adversarial dentro de max_tokens, nem com concorrência,
reinício, falha de gravação ou falha de rede. Tudo com transporte FALSO: nenhuma rede, nenhuma chave, nenhum custo."""
import json
import threading
import urllib.error

import pytest

from conftest import ROOT
from palacio.ai import providers as PV
from palacio.ai.gateway import Gateway
from palacio.ai.providers import PROVIDERS, AIError, Provider
from palacio.cognicao import pago_t as P
from palacio.store import Store
from test_fase09 import ENV
from test_fase24t_pago import ITENS, falso

AUTORIZADO = {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 0.5, "monthly_cost_usd": 5.0}}


def resposta(ent, sai, texto=None, stop="end_turn"):
    texto = texto or json.dumps({"summary": "ok", "signal": "WAIT"})
    return {"content": [{"type": "text", "text": texto}], "usage": {"input_tokens": ent, "output_tokens": sai}, "stop_reason": stop}


def gw(store, post, diario=0.5, mensal=5.0):
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": diario, "monthly_cost_usd": mensal}})
    provs = {n: Provider(n, ENV, post) for n in PROVIDERS}
    return Gateway(ROOT / "config/models.yaml", store, provs, max_daily_usd=diario, max_monthly_usd=mensal)


# ------------------------------------------------------------------ Gateway (produção)
def test_entrada_densa_em_numeros_nao_ultrapassa_o_teto_mesmo_com_1_token_por_byte():
    """Antes: reserva de entrada = caracteres//3; JSON denso em números custa até ~1 token por caractere => cobrança > reserva => teto furado."""
    store, total_cobrado = Store(), []

    def post(url, headers, body, timeout):
        texto = body["messages"][0]["content"] + body["system"]
        r = resposta(len(texto.encode("utf-8")), body["max_tokens"])           # provedor adversarial, mas DENTRO de max_tokens
        total_cobrado.append((r["usage"]["input_tokens"] * 2.0 + r["usage"]["output_tokens"] * 10.0) / 1e6)
        return r
    g = gw(store, post, diario=0.05)
    dados = {"serie": [f"{i}.{i % 97:02d}" for i in range(1200)]}
    for _ in range(40):
        try:
            g.ask("MAGNUS", "s", {**dados, "n": len(total_cobrado)})
        except AIError as exc:
            assert "orçamento" in str(exc) or "formato" in str(exc) or "incompleta" in str(exc) or "travada" not in str(exc)
            if "orçamento" in str(exc):
                break
    assert sum(total_cobrado) <= 0.05 + 1e-9 and g.usage()["cost_usd"] <= 0.05 + 1e-9
    assert g.trava() is None                                                      # a reserva era um limite superior: nada excedeu


def test_provedor_que_cobra_mais_que_o_reservado_trava_o_gateway_e_a_trava_sobrevive_ao_reinicio(tmp_path):
    arq = tmp_path / "p.db"
    store, chamadas = Store(arq), []

    def post(url, headers, body, timeout):
        chamadas.append(1)
        return resposta(100, body["max_tokens"] * 3)                              # viola max_tokens: cobra 3x a saída reservada
    g = gw(store, post)
    g.ask("MAGNUS", "s", {})                                                      # a resposta é válida, mas foi cobrada acima do reservado
    assert g.trava() and "reservado" in g.trava()
    custo_real = store.db.execute("SELECT cost_usd FROM ai_calls ORDER BY id DESC LIMIT 1")[0][0]
    assert custo_real == pytest.approx((100 * 2.0 + 2100 * 10.0) / 1e6)           # o custo REAL fica registrado, não o reservado
    n = len(chamadas)
    with pytest.raises(AIError, match="travada"):
        g.ask("MAGNUS", "s", {"outra": 1})
    assert len(chamadas) == n                                                     # sem nova chamada paga
    store.close()
    g2 = gw(Store(arq), post)                                                     # reinício: a trava continua
    with pytest.raises(AIError, match="travada"):
        g2.ask("MAGNUS", "s", {"outra": 2})
    g2.liberar_trava("humano")
    assert g2.trava() is None


def test_concorrencia_de_threads_nao_reserva_o_mesmo_dinheiro_duas_vezes(tmp_path):
    store, chamadas, trava = Store(tmp_path / "c.db"), [], threading.Lock()

    def post(url, headers, body, timeout):
        with trava:
            chamadas.append(1)
        return resposta(500, body["max_tokens"])
    g = gw(store, post, diario=0.03)                                              # cabe ~2 chamadas de ~US$ 0,0080 a 0,0085
    barreira, erros = threading.Barrier(12), []

    def trabalhar(i):
        barreira.wait()
        try:
            g.ask("MAGNUS", "s", {"i": i})
        except AIError as exc:
            erros.append(str(exc))
    ts = [threading.Thread(target=trabalhar, args=(i,)) for i in range(12)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert g.usage()["cost_usd"] <= 0.03 + 1e-9 and 1 <= len(chamadas) <= 3
    assert len(chamadas) + sum("orçamento" in e for e in erros) == 12


class Queda(BaseException):
    """Simula o processo morrendo no meio da chamada (não é Exception: o código de tratamento normal não roda)."""


def test_reinicio_no_meio_da_chamada_nao_perde_a_reserva(tmp_path):
    arq = tmp_path / "r.db"
    store = Store(arq)

    def post(*a):
        raise Queda()
    g = gw(store, post, diario=0.012)
    with pytest.raises(Queda):
        g.ask("MAGNUS", "s", {})
    store.close()
    store2 = Store(arq)
    g2 = gw(store2, lambda *a: pytest.fail("não deveria chamar: o orçamento está reservado"), diario=0.012)
    assert g2.usage()["cost_usd"] > 0                                             # a reserva sobreviveu ao reinício e continua contando
    gasto = g2.usage()["cost_usd"]
    for _ in range(5):
        with pytest.raises(AIError):
            g2.ask("MAGNUS", "s", {"x": _})
    assert g2.usage()["cost_usd"] == gasto <= 0.012


def test_falha_ao_gravar_a_reserva_bloqueia_a_chamada():
    store = Store()
    g = gw(store, lambda *a: pytest.fail("chamou o provedor sem reserva gravada"))
    original = store.db.execute

    def falha(sql, *a, **k):
        if "INSERT INTO ai_calls" in sql:
            raise OSError("disco cheio")
        return original(sql, *a, **k)
    store.db.execute = falha
    with pytest.raises(OSError):
        g.ask("MAGNUS", "s", {})


def test_falha_ao_atualizar_a_chamada_mantem_o_valor_reservado(tmp_path):
    store = Store(tmp_path / "f.db")
    g = gw(store, lambda *a: resposta(300, 100), diario=0.5)
    original = store.db.execute

    def falha(sql, *a, **k):
        if sql.startswith("UPDATE ai_calls"):
            raise OSError("disco cheio")
        return original(sql, *a, **k)
    store.db.execute = falha
    with pytest.raises(OSError):
        g.ask("MAGNUS", "s", {})
    store.db.execute = original
    assert g.usage()["cost_usd"] > 0 and original("SELECT status FROM ai_calls")[0][0] == "reservada"


def test_http_post_nao_repete_depois_que_a_requisicao_pode_ter_sido_enviada(monkeypatch):
    tentativas = []

    def urlopen(req, timeout=None):
        tentativas.append(1)
        raise urllib.error.URLError(ConnectionResetError("fechada pelo servidor depois do envio"))
    monkeypatch.setattr(PV.urllib.request, "urlopen", urlopen)
    with pytest.raises(AIError):
        PV.http_post("https://x.invalid", {}, {}, 1.0, sleep=lambda s: None)
    assert len(tentativas) == 1                                                   # antes: 2 (duas cobranças possíveis sobre uma reserva)
    tentativas.clear()

    def recusada(req, timeout=None):
        tentativas.append(1)
        raise urllib.error.URLError(ConnectionRefusedError())
    monkeypatch.setattr(PV.urllib.request, "urlopen", recusada)
    with pytest.raises(AIError):
        PV.http_post("https://x.invalid", {}, {}, 1.0, sleep=lambda s: None)
    assert len(tentativas) == 2                                                   # recusa na conexão: nada foi enviado, repetir é seguro


# ------------------------------------------------------------------ Guarda da avaliação (pago_t)
def test_estimativa_maxima_cobre_1_token_por_byte_inclusive_emoji():
    sistema, user = "s" * 100, "😀日本語" * 300
    ent = len((sistema + user).encode("utf-8"))
    assert P.estimar_maximo(sistema, user) >= P.custo_usd(ent, P.MAX_TOKENS)


def guarda(tmp_path, **kw):
    return P.Guarda(tmp_path / "livro.jsonl", producao_hoje_usd=0.0, producao_mes_usd=0.0, **kw)


def test_duas_guardas_sobre_o_mesmo_livro_nao_gastam_o_mesmo_saldo(tmp_path):
    """Antes: cada Guarda lia o livro uma vez e mantinha cache; dois processos viam o mesmo saldo."""
    m = P.estimar_maximo("s", "u")
    a, b = guarda(tmp_path, teto_dia_avaliacao=m * 1.5), guarda(tmp_path, teto_dia_avaliacao=m * 1.5)
    a.gasto(); b.gasto()                                                          # ambas carregam o saldo vazio
    a.reservar(m, "2026-12-19", "ORACLE", "x:a")
    with pytest.raises(P.LimiteExcedido):
        b.reservar(m, "2026-12-19", "MAGNUS", "x:a")


def test_reservas_concorrentes_com_barreira_respeitam_o_teto(tmp_path):
    m = P.estimar_maximo("s", "u")
    guardas = [guarda(tmp_path, teto_dia_avaliacao=m * 3.5) for _ in range(10)]
    barreira, ok, nao = threading.Barrier(10), [], []

    def reservar(i):
        barreira.wait()
        try:
            guardas[i].reservar(m, "2026-12-19", "ORACLE", f"i{i}:a")
            ok.append(i)
        except P.LimiteExcedido:
            nao.append(i)
    ts = [threading.Thread(target=reservar, args=(i,)) for i in range(10)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(ok) == 3 and len(nao) == 7
    assert guarda(tmp_path, teto_dia_avaliacao=m * 3.5).gasto("2026-12-19") <= m * 3.5 + 1e-12


def test_queda_depois_da_chamada_e_antes_de_gravar_no_livro_nao_apaga_o_gasto(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=0.01)
    original = g.registrar

    def falha(reg):
        raise OSError("disco cheio na hora de gravar")
    g.registrar = falha
    t = falso(ent=800, sai=100)
    with pytest.raises(OSError):
        P.executar(ITENS[:1], g, t, "2026-12-19", agentes=("ORACLE",))
    assert len(t.chamadas) == 1 and g.gasto("2026-12-19") > 0                     # a chamada paga ocorreu: o máximo continua reservado
    g2 = guarda(tmp_path, teto_dia_avaliacao=0.01)                                 # reinício
    assert g2.gasto("2026-12-19") > 0 and g2.gasto("2026-12-19") == pytest.approx(g.gasto("2026-12-19"))
    t2 = falso(ent=800, sai=100)
    r = P.executar(ITENS, g2, t2, "2026-12-19", agentes=("ORACLE",))
    assert g2.gasto("2026-12-19") <= 0.01 + 1e-9
    assert g2.gasto("2026-12-19") > sum(x["custo_usd"] for x in g2._linhas())          # sobrou a reserva da chamada que talvez foi cobrada e não gravada


def test_provedor_adversarial_dentro_de_max_tokens_nunca_passa_do_teto_da_avaliacao(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=0.02, teto_avaliacao=0.05)

    def adversarial(system, user):
        return {"texto": "x", "entrada": len((system + user).encode("utf-8")), "saida": P.MAX_TOKENS, "stop": "max_tokens"}   # pior caso permitido
    r = P.executar(ITENS, g, adversarial, "2026-12-19")
    assert r["parou_por"] and g.gasto("2026-12-19") <= 0.02 + 1e-9 and g.gasto() <= 0.05 + 1e-9
    assert P.verificar_livro(g.livro, teto_total=0.05, teto_dia=0.02)["ok"]


def test_cobranca_acima_do_maximo_reservado_para_a_execucao_e_registra_o_custo_real(tmp_path):
    g = guarda(tmp_path)

    def gananciosa(system, user):
        return {"texto": "x", "entrada": 10, "saida": P.MAX_TOKENS * 20, "stop": "end_turn"}
    r = P.executar(ITENS, g, gananciosa, "2026-12-19", agentes=("ORACLE",))
    assert r["chamadas_nesta_execucao"] == 1 and "acima do máximo reservado" in r["parou_por"]
    assert g.gasto() == pytest.approx(P.custo_usd(10, P.MAX_TOKENS * 20))


def test_chave_ausente_devolve_a_reserva(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    g = guarda(tmp_path)
    with pytest.raises(P.ChaveAusente):
        P.executar(ITENS, g, P.transporte_anthropic, "2026-12-19")
    assert g.gasto() == 0


def test_rede_cai_e_volta_a_execucao_retoma_sem_duplicar_nem_esquecer_gasto(tmp_path):
    g = guarda(tmp_path)
    estado = {"n": 0, "rede": False}

    def instavel(system, user):
        estado["n"] += 1
        if not estado["rede"]:
            raise ConnectionError("sem rede")
        return {"texto": '{"resposta": 1}', "entrada": 800, "saida": 100, "stop": "end_turn"}
    r1 = P.executar(ITENS, g, instavel, "2026-12-19", agentes=("ORACLE",), esperar=lambda s: None)
    assert "falhas seguidas" in r1["parou_por"] and estado["n"] == P.MAX_FALHAS_SEGUIDAS
    gasto_falhas = g.gasto()
    assert gasto_falhas > 0                                                       # falha de rede pode ter sido cobrada: conta o máximo
    estado["rede"] = True
    r2 = P.executar(ITENS, guarda(tmp_path), instavel, "2026-12-19", agentes=("ORACLE",), esperar=lambda s: None)
    assert r2["parou_por"] is None
    assert P.verificar_livro(g.livro)["ok"]
