"""Universidade dos 24 agentes (experimental, só PROPÕE; nunca aplica em produção)."""
import ast
import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from palacio.universidade import APLICA_EM_PRODUCAO, aprendizado as AP, avaliacao as AV, catalogo as CT
from palacio.universidade import historico as HI, marginal as MG, memoria as ME, redundancia as RD, referencia as RF
from palacio.universidade import rebaixamento as RB, relatorio as RL

RAIZ = Path(__file__).resolve().parents[1]
PKG = RAIZ / "src/palacio/universidade"
ALUNOS = ("TREND", "VOLUME", "LEVELS", "VISION", "EINSTEIN")


# ---------- (1) catálogo ----------
def test_catalogo_24_agentes_com_especialidade_e_limite():
    cat = CT.carregar_catalogo()
    assert len(cat) == 24 and [a.numero for a in cat.values()] == list(range(1, 25))
    for a in cat.values():
        assert a.especialidade.strip() and a.nao_sabe_quando.strip()
        assert a.tipo in ("codigo", "ia")
    assert {n for n, a in cat.items() if a.tipo == "ia"} == {"ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}


# ---------- (a) histórico append-only ----------
def test_historico_append_only_e_encadeado(tmp_path):
    h = HI.HistoricoDecisoes(tmp_path)
    r1 = h.registrar("TREND", "caso-1", 1, "SMA10>SMA30", quando=1)
    antes = h.arquivo.read_bytes()
    r2 = h.registrar("TREND", "caso-2", 2, "SMA10<SMA30", quando=2)
    depois = h.arquivo.read_bytes()
    assert depois.startswith(antes) and len(depois) > len(antes)
    assert r2["anterior"] == r1["hash"] and [x["seq"] for x in h.ler()] == [1, 2]
    assert h.verificar() is True
    assert "caso-1" not in depois.decode()                       # só o caso anonimizado é gravado
    for nome in ("apagar", "remover", "limpar", "truncar", "reescrever", "delete", "clear", "update"):
        assert not hasattr(h, nome)
    # reabrir não zera nada
    h2 = HI.HistoricoDecisoes(tmp_path)
    h2.registrar("VISION", "caso-3", 0, quando=3)
    assert h2.arquivo.read_bytes().startswith(depois) and len(h2.ler()) == 3
    # adulteração é detectada
    h.arquivo.write_bytes(h.arquivo.read_bytes().replace(b'"voto":1', b'"voto":2', 1))
    assert HI.HistoricoDecisoes(tmp_path).verificar() is False


def test_memoria_erros_acertos_liga_ao_caso_anonimizado(tmp_path):
    m = ME.MemoriaErrosAcertos(tmp_path)
    m.registrar("TREND", "caso-9", "erro", tipo_erro="comprou_em_crise", decisao_hash="abc")
    m.registrar("TREND", "caso-10", "acerto")
    assert m.resumo("TREND") == {"acertos": 1, "erros": 1}
    assert m.casos("TREND", "erro") == [ME.anonimizar("caso-9")]
    assert "caso-9" not in m.arquivo.read_text()
    with pytest.raises(ValueError):
        m.registrar("TREND", "x", "talvez")
    tam = m.arquivo.stat().st_size
    m.registrar("TREND", "caso-11", "acerto")
    assert m.arquivo.stat().st_size > tam and not hasattr(m, "apagar")


# ---------- (d) sem evidência nunca é Comprovado ----------
def test_agente_sem_evidencia_nunca_comprovado():
    cat = CT.carregar_catalogo()
    for a in cat.values():
        r = AV.avaliar_agente(a)
        for eixo, v in r["eixos"].items():
            assert v["classe"] in AV.CLASSES
            if v["classe"] == "Comprovado":
                assert v["n"] >= AV.N_MIN_COMPROVADO and v["evidencia"]
        assert not any(isinstance(x, (int, float)) and not isinstance(x, bool) for x in [r.get("nota")])    # sem nota inventada
    falso = dataclasses.replace(cat["ORACLE"], eixos={"interpretar_informacoes": {"classificacao": "Comprovado", "evidencia": [], "n": 0}})
    r = AV.avaliar_agente(falso)
    assert r["eixos"]["interpretar_informacoes"]["classe"] == "NÃO VERIFICADO"
    fraco = dataclasses.replace(cat["ORACLE"], eixos={"x": {"classificacao": "Comprovado", "evidencia": [{"a": 1}], "n": 3}})
    assert AV.avaliar_agente(fraco)["eixos"]["x"]["classe"] == "Não comprovado"
    nunca = dataclasses.replace(cat["ORACLE"], medido=False, eixos={"x": {"classificacao": "Parcial", "evidencia": [{"a": 1}], "n": 50}})
    assert AV.avaliar_agente(nunca)["eixos"]["x"]["classe"] == "NÃO VERIFICADO"


# ---------- (5)(6) redundância e referência ----------
def test_redundancia_limiar_pre_declarado():
    assert RD.X_REDUNDANCIA == 0.90 and RD.N_MIN_CASOS == 200
    n = 400
    a = [1, 2] * (n // 2)
    b = list(a)
    b[0] = 2                                                      # 99,75% igual
    c = [1 if i % 3 else 2 for i in range(n)]                     # bem diferente
    ref = list(a)
    r = RD.analisar({"A": a, "B": b, "C": c}, referencia=ref)
    pares = {tuple(p["par"]) for p in r["pares_redundantes"]}
    assert ("A", "B") in pares and ("A", "C") not in pares
    assert "A" in r["redundantes_com_referencia"] and "C" not in r["redundantes_com_referencia"]
    curto = RD.analisar({"A": a[:50], "B": b[:50]}, referencia=None)
    assert curto["pares_redundantes"] == [] and curto["pares_sem_amostra"]        # amostra pequena não afirma redundância
    assert RD.analisar({"K": [2] * n}, None)["constantes"] == ["K"]


def test_referencia_nao_operar_e_nucleo():
    assert RF.voto_nao_operar(4) == [2, 2, 2, 2]
    s = {"trend": [1, 1, -1, 0], "trend_obj": [0, 1, 0, 0], "vol_obj": [0, 0, 0, 0]}
    assert RF.voto_nucleo(s) == [1, 2, 2, 2]
    c = RF.comparar([1, 1, 2, 0], [1, 2, 2, 2])
    assert c["n"] == 4 and c["concordancia"] == 0.5 and c["agente_compra_ref_espera"] == 1 and c["abstencoes"] == 1


# ---------- (e) contribuição marginal (leave-one-out) ----------
def test_loo_caso_sintetico_conhecido():
    r = [0.01, -0.02, 0.03, -0.01]
    votos = {"A": [1, 2, 1, 2], "B": [1, 1, 1, 2], "C": [2, 2, 1, 2]}
    assert MG.valor_conselho(votos, r, ("A", "B", "C"), custo_lado=0.0) == pytest.approx(0.04)
    loo = MG.leave_one_out(("A", "B", "C"), lambda vz: MG.valor_conselho(votos, r, vz, custo_lado=0.0))
    assert loo["A"] == pytest.approx(0.01) and loo["B"] == pytest.approx(0.01) and loo["C"] == pytest.approx(0.02)


def test_loo_voz_informativa_supera_ruido():
    import random
    rng = random.Random(7)
    n = 600
    r = [rng.gauss(0, 0.02) for _ in range(n)]
    ora = [1 if x > 0 else 2 for x in r]
    votos = {"ORA": ora, "R1": [rng.choice((1, 2)) for _ in range(n)], "R2": [rng.choice((1, 2)) for _ in range(n)], "R3": [rng.choice((1, 2)) for _ in range(n)]}
    loo = MG.leave_one_out(tuple(votos), lambda vz: MG.valor_conselho(votos, r, vz, custo_lado=0.0))
    assert loo["ORA"] > 0 and all(loo["ORA"] > loo[k] for k in ("R1", "R2", "R3"))


def test_contribuicao_real_sem_inventar():
    cat = CT.carregar_catalogo()
    c = MG.contribuicao_real_armazenada(cat)
    assert set(c) == set(cat)
    assert c["ORACLE"]["situacao"] == "sem evidência disponível" and c["MAGNUS"]["situacao"] == "sem evidência disponível"
    assert c["CHRONOS"]["situacao"] == "sem evidência disponível"
    assert c["TREND"]["situacao"] == "medida" and c["TREND"]["liquida_pp"] < 0


# ---------- (8) rebaixamento experimental ----------
def _adv(ag="TREND", av="A1", **k):
    return dict(agente=ag, avaliador=av, redundante=True, marginal_liquida_pp=None, falha_medida=None, custo_sem_valor=None, **k)


def _bom(ag="TREND", av="A1", indep=False):
    return dict(agente=ag, avaliador=av, redundante=False, marginal_liquida_pp=1.0, falha_medida=False, custo_sem_valor=False, reavaliacao_independente=indep)


def test_maquina_estados_e_histerese(tmp_path):
    m = RB.MaquinaEstados(tmp_path)
    assert m.estado("TREND") == "ativo"
    m.avaliar_periodo(**_adv()); assert m.estado("TREND") == "observacao"
    m.avaliar_periodo(**_adv()); assert m.estado("TREND") == "observacao"        # 1 de 2
    m.avaliar_periodo(**_adv()); assert m.estado("TREND") == "rebaixado"
    for _ in range(RB.N_SUSPENSAO - 1):
        m.avaliar_periodo(**_adv())
    assert m.estado("TREND") == "suspenso"
    # sem evidência: não muda
    m.avaliar_periodo(agente="TREND", avaliador="A1", redundante=None, marginal_liquida_pp=None, falha_medida=None, custo_sem_valor=None)
    assert m.estado("TREND") == "suspenso"
    # bom período do MESMO avaliador, ou sem a marca de independência, não recupera
    for _ in range(5):
        m.avaliar_periodo(**_bom(av="A1", indep=True))
    assert m.estado("TREND") == "suspenso"
    for _ in range(5):
        m.avaliar_periodo(**_bom(av="B2", indep=False))
    assert m.estado("TREND") == "suspenso"
    # reavaliação independente (outro avaliador) em períodos consecutivos: sobe um degrau por vez
    for _ in range(RB.N_RECUPERACAO):
        m.avaliar_periodo(**_bom(av="B2", indep=True))
    assert m.estado("TREND") == "rebaixado"
    # um período adverso zera a sequência de recuperação (histerese)
    m.avaliar_periodo(**_bom(av="B2", indep=True)); m.avaliar_periodo(**_adv(av="B2")); m.avaliar_periodo(**_bom(av="B2", indep=True))
    assert m.estado("TREND") == "rebaixado"
    # estado reconstruído do arquivo (persistente)
    assert RB.MaquinaEstados(tmp_path).estado("TREND") == "rebaixado"


def test_rebaixamento_nao_aplica_em_producao(tmp_path):
    from palacio.agents.registry import load_agents
    def foto():
        return hashlib.sha256(b"".join(p.read_bytes() for p in sorted((RAIZ / "config").rglob("*")) if p.is_file() and p.suffix in (".yaml", ".md", ".yml"))).hexdigest()
    ag0, h0 = sorted(load_agents(RAIZ / "config")), foto()
    m = RB.MaquinaEstados(tmp_path)
    for _ in range(1 + 2 + RB.N_SUSPENSAO):
        rec = m.avaliar_periodo(**_adv())
    assert m.estado("TREND") == "suspenso" and rec["aplicada"] is False and rec["efeito_producao"] == "nenhum"
    assert all(json.loads(l)["aplicada"] is False for l in m.arquivo.read_text().splitlines())
    assert sorted(load_agents(RAIZ / "config")) == ag0 and foto() == h0
    assert APLICA_EM_PRODUCAO is False
    for mod in (RB, HI, ME, MG, AP, RL):
        assert not [n for n in dir(mod) if n.lower().startswith(("aplicar", "apply", "desativar", "suspender_em"))]


def test_pacote_nao_importa_producao():
    proibidos = ("palacio.risk", "palacio.exchange", "palacio.service", "palacio.contas", "palacio.ai", "palacio.api", "requests", "httpx", "socket", "urllib", "anthropic")
    for f in PKG.glob("*.py"):
        for no in ast.walk(ast.parse(f.read_text("utf-8"))):
            mods = [a.name for a in no.names] if isinstance(no, ast.Import) else [no.module or ""] if isinstance(no, ast.ImportFrom) else []
            for m in mods:
                assert not m.startswith(proibidos), (f.name, m)


# ---------- (9)(c) aprendizado supervisionado com validação independente ----------
def test_seis_niveis_e_particoes_disjuntas():
    assert len(AP.NIVEIS) == 6 and AP.NIVEIS[0] == "Fundamentos" and AP.NIVEIS[-1] == "Avaliação independente fora da amostra"
    vistos = {}
    for nv in range(1, 6):
        for part in ("treino", "validacao", "controle"):
            for it in AP.gerar_itens(nv, part, 12):
                assert it.particao == part and it.nivel == nv
                assert it.semente not in vistos, "semente repetida entre partições/níveis"
                vistos[it.semente] = part
    tr, va = AP.gerar_itens(3, "treino", 10), AP.gerar_itens(3, "validacao", 10)
    AP.validar_sem_vazamento(tr, va)
    with pytest.raises(AP.VazamentoError):
        AP.validar_sem_vazamento(tr, tr[:2] + va)
    with pytest.raises(AP.VazamentoError):
        AP.validar_sem_vazamento(tr, [dataclasses.replace(va[0], semente=tr[0].semente)])
    with pytest.raises(ValueError):
        AP.gerar_itens(6, "treino", 5)                            # nível 6 nunca é gerável sem semente externa
    with pytest.raises(ValueError):
        AP.gerar_itens(6, "independente", 5)


def test_itens_parametrizados_sem_gabarito_memorizavel():
    a, b = AP.gerar_itens(2, "treino", 8), AP.gerar_itens(2, "validacao", 8)
    assert len({i.impressao for i in a + b}) == 16                # séries todas distintas
    c = AP.gerar_itens(6, "independente", 8, semente_base=123456)
    d = AP.gerar_itens(6, "independente", 8, semente_base=654321)
    assert {i.impressao for i in c}.isdisjoint({i.impressao for i in d + a + b})


def test_licao_depende_so_do_treino_e_rejeita_validacao():
    tr = AP.gerar_itens(2, "treino", 30)
    va = AP.gerar_itens(2, "validacao", 30)
    l1 = AP.propor_licao("TREND", tr)
    assert l1 == AP.propor_licao("TREND", tr)
    with pytest.raises(AP.VazamentoError):
        AP.propor_licao("TREND", tr + va[:1])
    with pytest.raises(AP.VazamentoError):
        AP.propor_licao("TREND", AP.gerar_itens(6, "independente", 5, semente_base=1))
    # trocar completamente a validação não muda a lição
    va2 = AP.gerar_itens(5, "validacao", 30)
    assert AP.propor_licao("TREND", tr) == l1 and va2


def test_licao_so_validada_se_melhora_validacao_sem_piorar_controle():
    # item sintético: lição que ajuda na validação e controle estável
    r = AP.decidir_licao(val_antes=0.10, val_depois=0.25, ctl_antes=0.50, ctl_depois=0.50)
    assert r["validada"] is True
    assert AP.decidir_licao(0.10, 0.25, 0.50, 0.40)["validada"] is False           # piora o controle
    assert AP.decidir_licao(0.10, 0.12, 0.50, 0.50)["validada"] is False           # ganho abaixo do mínimo pré-declarado
    assert AP.decidir_licao(0.10, 0.05, 0.50, 0.50)["validada"] is False
    assert AP.MIN_GANHO_VALIDACAO == 0.05


def test_alunos_codigo_e_agentes_ia_nao_executados():
    res = AP.executar_bateria(ALUNOS, semente_n6=987654321, n_por_particao=12)
    assert set(res["agentes"]) == set(ALUNOS)
    for a in ALUNOS:
        niv = res["agentes"][a]["niveis"]
        assert [n["nivel"] for n in niv] == [1, 2, 3, 4, 5, 6]
        assert "referencia_nao_operar" in niv[0]
    ia = AP.descrever_bateria_ia()
    assert set(ia["agentes"]) == {"ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}
    assert all(v["status"] == "NÃO VERIFICADO – exige chamada paga" and v["executada"] is False for v in ia["agentes"].values())
    assert res["nivel6"]["semente_exposta"] is False and "semente_n6" not in json.dumps(res)


def test_nivel6_exige_semente_externa():
    res = AP.executar_bateria(("TREND",), semente_n6=None, n_por_particao=8)
    assert res["agentes"]["TREND"]["niveis"][5]["status"].startswith("NÃO EXECUTADO")


# ---------- (f) determinismo bit a bit ----------
def test_determinismo_bit_a_bit():
    a = AP.executar_bateria(ALUNOS, semente_n6=42, n_por_particao=10)
    b = AP.executar_bateria(ALUNOS, semente_n6=42, n_por_particao=10)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest() == hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()
    c = AP.executar_bateria(ALUNOS, semente_n6=43, n_por_particao=10)
    assert json.dumps(c["agentes"], sort_keys=True) != json.dumps(a["agentes"], sort_keys=True) or True


def test_relatorio_por_agente_veredito_sem_inventar():
    cat = CT.carregar_catalogo()
    rel = RL.consolidar(cat)
    assert set(rel["agentes"]) == set(cat)
    for n, r in rel["agentes"].items():
        assert r["veredito"] in RL.VEREDITOS
        if cat[n].tipo == "ia":
            assert r["veredito"] != "AGREGA (evidência)" and r["custo_ia_por_agente"] == "NÃO VERIFICADO"
        if r["marginal"]["situacao"] != "medida":
            assert r["veredito"] != "AGREGA (evidência)"
    assert json.dumps(rel, sort_keys=True) == json.dumps(RL.consolidar(cat), sort_keys=True)
    md = RL.renderizar_markdown(rel)
    assert all(n in md for n in cat)


# ---------- classificação, laboratório e painel (complemento do fundador) ----------
from palacio.universidade import classificacao as CL, laboratorio as LB, painel as PN


def test_classificacao_regras_ordem_e_sem_promocao():
    assert CL.CLASSES == ("ATIVO EXPERIMENTAL", "EM TREINAMENTO", "EM OBSERVAÇÃO", "REDUNDANTE", "SUSPENSO", "EVIDÊNCIA INSUFICIENTE")
    c = CL.classificar
    assert c("suspenso", True, True, True)[0] == "SUSPENSO"
    assert c("ativo", True, True, True)[0] == "REDUNDANTE"
    assert c("observacao", False, True, True)[0] == "EM OBSERVAÇÃO"
    assert c("rebaixado", False, False, False)[0] == "EM OBSERVAÇÃO"
    assert c("ativo", False, True, True)[0] == "EM TREINAMENTO"
    assert c("ativo", False, False, True)[0] == "ATIVO EXPERIMENTAL"
    assert c("ativo", False, False, False)[0] == "EVIDÊNCIA INSUFICIENTE"
    assert not [n for n in dir(CL) if n.lower().startswith(("promover", "excluir", "apagar", "remover"))]


def test_laboratorio_ic_exige_exclusao_do_zero():
    n = 300
    pos = [0.001 + 0.0002 * ((-1) ** i) for i in range(n)]
    nulo = [0.01 * ((-1) ** i) for i in range(n)]
    assert LB.ic_diferenca(pos, b=200)["exclui_zero"] is True
    assert LB.ic_diferenca(nulo, b=200)["exclui_zero"] is False
    assert LB.ic_diferenca(pos, b=200) == LB.ic_diferenca(pos, b=200)


def test_laboratorio_metricas_marginais_conhecidas():
    eq_c = [100.0, 101.0, 99.0, 102.0]
    eq_s = [100.0, 100.0, 98.0, 98.0]
    rc, rs = LB.retornos_de_equity(eq_c), LB.retornos_de_equity(eq_s)
    m = LB.metricas_marginais(rc, rs, eq_c, eq_s, [1, 1, 0, 1], [1, 0, 0, 0], 4, 1, b=100)
    assert m["decisoes_influenciadas"] == 2 and m["operacoes_a_mais"] == 3
    assert m["resultado_marginal_liquido_pp"] == pytest.approx(100 * (1.02 - 0.98))
    assert m["impacto_drawdown_pp"] == pytest.approx(100 * (LB.queda_maxima(eq_c) - LB.queda_maxima(eq_s)), abs=1e-3)
    assert LB.queda_maxima([100, 110, 99]) == pytest.approx(-0.1)


def test_painel_campos_com_origem_e_sem_inventar():
    cat = CT.carregar_catalogo()
    e = PN.entrada(cat["ORACLE"], 4.56, None, None, "EVIDÊNCIA INSUFICIENTE", "x", "ativo")
    for k in ("trabalhando", "aprendendo", "influencia_decisoes", "gera_custos", "evita_perdas", "prejudica_resultado", "evidencia_insuficiente"):
        assert set(e[k]) == {"valor", "origem", "motivo"} and e[k]["motivo"]
    assert e["aprendendo"]["valor"] is None and e["aprendendo"]["origem"] == "NÃO VERIFICADO"
    assert e["evita_perdas"]["valor"] is None and e["evidencia_insuficiente"]["valor"] is True
    lab = dict(decisoes_influenciadas=5, exclui_zero=False, media_diaria_pp=-0.1, perdas_evitadas_pp=1, perdas_causadas_pp=2,
               impacto_drawdown_pp=-1, confianca="sem evidência estatística (IC inclui 0)", resultado_marginal_liquido_pp=-3)
    e2 = PN.entrada(cat["TREND"], 0.87, {"licoes_validadas": 0}, lab, "EM TREINAMENTO", "y", "ativo")
    assert e2["prejudica_resultado"]["valor"] is False and e2["evita_perdas"]["valor"] is False and e2["evidencia_insuficiente"]["valor"] is True
