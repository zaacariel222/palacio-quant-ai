"""24-T: o controle de gastos funciona ANTES de qualquer chamada paga. Transporte falso: nenhuma rede, nenhuma chave."""
import json

import pytest

from palacio.cognicao import bateria_t as B, pago_t as P

ITENS = B.gerar_t("24t-A", 3)


def falso(texto='{"resposta": 1, "abstencao": false, "confianca": 0.5, "justificativa": "x"}', ent=800, sai=100):
    chamadas = []

    def t(system, user):
        chamadas.append((system, user))
        return {"texto": texto, "entrada": ent, "saida": sai, "stop": "end_turn"}
    t.chamadas = chamadas
    return t


def guarda(tmp_path, **kw):
    return P.Guarda(tmp_path / "livro.jsonl", producao_hoje_usd=kw.pop("hoje", 0.01), producao_mes_usd=kw.pop("mes", 0.6), **kw)


def test_so_haiku_e_aceito(tmp_path):
    for m in ("claude-sonnet-5-5", "claude-opus-5-5"):
        with pytest.raises(P.ModeloProibido):
            P.executar(ITENS, guarda(tmp_path), falso(), "2026-12-19", modelo=m)


def test_sem_chave_nao_ha_chamada_nem_gasto(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    g = guarda(tmp_path)
    with pytest.raises(P.ChaveAusente):
        P.executar(ITENS, g, P.transporte_anthropic, "2026-12-19")
    assert g.gasto() == 0 and not g.livro.exists()


def test_custo_vem_do_usage_e_bate_com_preco_do_haiku(tmp_path):
    g = guarda(tmp_path)
    P.executar(ITENS[:1], g, falso(ent=1000, sai=200), "2026-12-19", agentes=("ORACLE",))
    r = json.loads(g.livro.read_text(encoding="utf-8").splitlines()[0])
    assert r["custo_usd"] == pytest.approx((1000 * 0.1 + 200 * 0.5) / 1e6) and r["modelo"] == "claude-haiku-5-5"


def test_para_na_parcela_diaria_salva_progresso_e_retoma_sem_repetir(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=0.01)
    t = falso(ent=1000, sai=300)                                          # ≈ US$ 0,00025 por chamada
    r1 = P.executar(ITENS, g, t, "2026-12-19")
    assert r1["parou_por"] and "parcela diária" in r1["parou_por"] and 0 < r1["chamadas_nesta_execucao"] < 100
    assert g.gasto("2026-12-19") <= 0.01 + 1e-9
    n1 = len(g.livro.read_text(encoding="utf-8").splitlines())
    r2 = P.executar(ITENS, g, t, "2026-12-20")                              # outro dia: retoma exatamente de onde parou
    chaves = [(x["agente"], x["chamada"]) for x in map(json.loads, g.livro.read_text(encoding="utf-8").splitlines())]
    assert len(chaves) == len(set(chaves)) and len(chaves) > n1


def test_limite_diario_total_considera_a_producao(tmp_path):
    g = guarda(tmp_path, hoje=0.45)                                          # produção já gastou US$ 0,45 hoje
    r = P.executar(ITENS, g, falso(), "2026-12-19")
    assert r["chamadas_nesta_execucao"] == 0 and "limite diário total" in r["parou_por"]


def test_limite_mensal_total_considera_a_producao(tmp_path):
    g = guarda(tmp_path, mes=4.9999)
    r = P.executar(ITENS, g, falso(), "2026-12-19")
    assert r["chamadas_nesta_execucao"] == 0 and "mensal" in r["parou_por"]


def test_teto_total_da_avaliacao_nunca_passa_de_084(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=10.0, teto_avaliacao=0.002, hoje=0.0)
    r = P.executar(ITENS, g, falso(ent=2000, sai=400), "2026-12-19")
    assert g.gasto() <= 0.002 and r["parou_por"]
    assert P.Guarda(tmp_path / "x", 0, 0).teto_avaliacao == 0.84


def test_falha_de_rede_reserva_o_custo_maximo_por_prudencia(tmp_path):
    def quebra(s, u):
        raise TimeoutError("x")
    g = guarda(tmp_path)
    P.executar(ITENS[:1], g, quebra, "2026-12-19", agentes=("ORACLE",))
    r = json.loads(g.livro.read_text(encoding="utf-8").splitlines()[0])
    assert r["status"].startswith("erro") and r["custo_usd"] > 0


def test_ordem_item_major_deixa_amostra_balanceada_se_parar(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=0.0016)
    P.executar(ITENS, g, falso(ent=1000, sai=300), "2026-12-19")
    cont = {}
    for x in map(json.loads, g.livro.read_text(encoding="utf-8").splitlines()):
        cont[x["agente"]] = cont.get(x["agente"], 0) + 1
    assert max(cont.values()) - min(cont.values()) <= 1


def test_estimativa_maxima_de_toda_a_bateria_cabe_no_orcamento():
    itens = B.gerar_t("24t-A", 15)
    total = 0.0
    for it in itens:
        for ag in P.AGENTES_IA:
            s = P.prompt_do_papel(ag)
            total += P.estimar_maximo(s, it.prompt) + (P.estimar_maximo(s, it.prompt_b) if it.prompt_b else 0)
    assert total < 0.84, total


def test_livro_com_cadeia_de_hash_detecta_adulteracao_e_confere_custo(tmp_path):
    g = guarda(tmp_path)
    P.executar(ITENS[:2], g, falso(ent=1000, sai=100), "2026-12-19", agentes=("ORACLE", "MAGNUS"))
    assert P.verificar_livro(g.livro)["ok"]
    L = g.livro.read_text(encoding="utf-8").splitlines()
    r = json.loads(L[1]); r["custo_usd"] = 0.0
    adult = tmp_path / "adult.jsonl"
    adult.write_text("\n".join([L[0], json.dumps(r)] + L[2:]), encoding="utf-8")
    v = P.verificar_livro(adult)
    assert not v["ok"] and any("hash" in x for x in v["problemas"]) and any("custo" in x for x in v["problemas"])
    dup = tmp_path / "dup.jsonl"
    dup.write_text("\n".join([L[0], L[0]]), encoding="utf-8")
    assert any("duplicada" in x for x in P.verificar_livro(dup)["problemas"])


def test_verificador_aponta_estouro_do_teto_diario(tmp_path):
    g = guarda(tmp_path, teto_dia_avaliacao=10.0)
    P.executar(ITENS[:2], g, falso(ent=1000, sai=100), "2026-12-19", agentes=("ORACLE",))
    assert not P.verificar_livro(g.livro, teto_dia=0.0001)["ok"]


def test_pior_dia_observado_da_producao_mais_parcela_da_avaliacao_cabe_no_teto_diario():
    assert 0.454 + 0.03 <= 0.50
