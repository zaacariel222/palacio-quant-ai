"""E1 fatorial (preparacao): protocolo congelado por hash, bracos que separam os fatores, calculadora segura, itens ineditos, custos, analise exata e poder.
Sem rede, sem IA, sem chamada paga (um teste verifica que os modulos nem importam bibliotecas de rede)."""
import hashlib
import itertools
import json
import random
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PASTA = ROOT / "research/homologacao/e1_fatorial"
sys.path.insert(0, str(PASTA))
import e1f_analise as AN  # noqa: E402
import e1f_desenho as DS  # noqa: E402
import e1f_poder as PO  # noqa: E402
from palacio.cognicao import bateria_t as B  # noqa: E402


@pytest.fixture(scope="module")
def protocolo():
    return json.loads((PASTA / "e1f_protocolo.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- protocolo congelado
def test_hash_do_protocolo_confere_e_arquivos_sao_lf():
    b = (PASTA / "e1f_protocolo.json").read_bytes()
    assert b"\r" not in b and b"\r" not in (PASTA / "e1f_protocolo.sha256").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (PASTA / "e1f_protocolo.sha256").read_text(encoding="ascii").split()[0]
    assert DS.conferir()
    for p in PASTA.glob("e1f_*"):
        assert b"\r" not in p.read_bytes(), p.name


def test_protocolo_regenerado_do_codigo_e_identico_ao_congelado():
    """Se o corretor congelado, os itens, os custos ou os protocolos anteriores mudarem, este teste falha (o hash deixaria de valer)."""
    assert DS.serializar(DS.montar_protocolo()) == (PASTA / "e1f_protocolo.json").read_bytes()


def test_protocolos_anteriores_nao_foram_alterados(protocolo):
    for rel, h in protocolo["protocolos_anteriores_intocados_sha256"].items():
        assert DS._sha((ROOT / rel).read_bytes()) == h, rel
    assert "research/m9/experimento_m9/protocolo.json" in protocolo["protocolos_anteriores_intocados_sha256"]
    assert protocolo["corretor_bateria_t_sha256"] == DS._sha((ROOT / "src/palacio/cognicao/bateria_t.py").read_bytes())
    assert protocolo["estado"].startswith("PREPARADO; NAO EXECUTADO; 0 chamadas pagas")


def test_nenhum_modulo_importa_biblioteca_de_rede():
    for p in PASTA.glob("e1f_*.py"):
        t = p.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(anthropic|requests|urllib|http|socket|httpx|aiohttp)", t, re.M), p.name
        assert "api.anthropic.com" not in t


# ---------------------------------------------------------------- desenho fatorial
def _dif(a, b):
    return {k for k in ("ordem", "ferramenta", "instrucao") if DS.BRACOS[a][k] != DS.BRACOS[b][k]}


def test_cada_contraste_isola_o_fator_que_diz_isolar():
    c = {i: (n, b) for i, n, b, _, _ in DS.CONTRASTES}
    assert _dif(*c["P1"]) == {"ordem"} and _dif(*c["P2"]) == {"ferramenta"} and _dif(*c["P3"]) == {"instrucao"}
    assert _dif(*c["P4"]) == {"ordem", "ferramenta", "instrucao"}          # o pacote do E1 original: composto, NAO identifica a causa
    assert _dif("BC", "B") == {"ferramenta"} and _dif("BC", "C") == {"ordem"} and _dif("F", "BC") == {"instrucao"} and _dif("F", "D") == {"ordem"}
    # 2x2 completo ordem x ferramenta (sem instrucao)
    assert {(DS.BRACOS[b]["ordem"], DS.BRACOS[b]["ferramenta"]) for b in ("A", "B", "C", "BC")} == set(itertools.product((0, 1), (0, 1)))
    assert all(DS.BRACOS[b]["instrucao"] == 0 for b in ("A", "B", "C", "BC"))
    assert [x[0] for x in DS.CONTRASTES if x[3] == "primario"] == ["P1", "P2", "P3", "P4"]
    assert all(n in DS.BRACOS and b in DS.BRACOS for _, n, b, _, _ in DS.CONTRASTES)


def test_instrucao_sem_ferramenta_nao_e_testada():
    assert not any(v["instrucao"] and not v["ferramenta"] for v in DS.BRACOS.values())


def test_prompts_so_diferem_no_fator():
    it = DS.gerar_itens(1)[0]
    pa = DS.prompt_usuario(it, "A")
    assert pa == it.prompt                                                        # braco A = formato original, byte a byte
    base = it.prompt[: -len(B.FORMATO_T)]
    for b in DS.BRACOS:
        p = DS.prompt_usuario(it, b)
        assert p.startswith(base)                                                 # enunciado identico em todos os bracos
        assert (DS.INSTRUCAO in p) == bool(DS.BRACOS[b]["instrucao"])
        assert (p.index('"justificativa"') < p.index('"resposta"')) == bool(DS.BRACOS[b]["ordem"])
        assert "30 palavras" in p                                                 # limite de raciocinio igual (ordem != extensao)
        assert bool(DS.tools_do_braco(b)) == bool(DS.BRACOS[b]["ferramenta"])
        assert str(it.esperado["valor"]) not in p
    assert DS.prompt_usuario(it, "B").replace(DS.FORMATO_O1, B.FORMATO_T) == pa


def test_calculadora_externa_segura_e_sem_gabarito():
    assert DS.calcular("282 * 500 + 60 * 19") == "142140"
    assert DS.calcular("800 - 40 - 0.06 + 41.20 - 0.0618") == "801.0782"
    assert DS.calcular("2 ** 0.5").startswith("1.414213562")
    for ruim in ("__import__('os').system('x')", "open('f')", "a + 1", "(1).real", "[1][0]", "2 ** 100", "800,5 * 2", "1/0", "lambda: 1", "", "9" * 301):
        assert DS.calcular(ruim).startswith("erro"), ruim
    assert DS.calcular(123).startswith("erro")                                    # tipo errado
    assert "referencia_deterministica" not in Path(DS.__file__).read_text(encoding="utf-8").split("def prompt_usuario")[0].replace("#", "")


def test_itens_ineditos_e_disjuntos(protocolo):
    itens = DS.gerar_itens(DS.N_PILOTO_POR_DIM + DS.N_PRINCIPAL_POR_DIM)
    A = B.gerar_t("24t-A", 15)
    H = B.gerar_t("24t-HOLDOUT", 15, excluir=frozenset({i.prompt for i in A}))
    proibidos = {i.prompt for i in A + H}
    assert not ({i.prompt for i in itens} & proibidos)
    part = DS.particionar(itens)
    assert len(part["piloto"]) == 24 and len(part["principal"]) == 80
    assert not ({i.prompt for i in part["piloto"]} & {i.prompt for i in part["principal"]})
    assert {i.dim for i in itens} == {"matematica", "calibracao"} and DS.SEMENTE_ITENS not in ("24t-A", "24t-HOLDOUT")
    assert protocolo["itens"]["sha256_piloto"] == DS.hash_itens(part["piloto"]) and protocolo["itens"]["sha256_principal"] == DS.hash_itens(part["principal"])
    assert "esperado" not in json.dumps(protocolo["itens"])                        # nenhum gabarito no protocolo


# ---------------------------------------------------------------- custos
def test_precos_vem_do_config_e_custos_sao_coerentes(protocolo):
    prec = yaml.safe_load((ROOT / "config/models.yaml").read_text(encoding="utf-8"))["prices"]["claude-haiku-5-5"]
    assert list(DS.PRECO_MTOK) == prec and DS.MODELO == "claude-haiku-5-5"
    ent, sai = DS.tokens_base()
    assert (round(ent, 1), round(sai, 1)) == (474.0, 229.1) or (round(ent), round(sai)) == (474, 229)
    for b in DS.BRACOS:
        c = DS.custo_item_braco(b)
        assert 0 < c["custo_esperado_usd"] < c["custo_max_usd"] and c["chamadas_esperadas"] <= c["chamadas_max"]
        assert c["chamadas_max"] == (1 if not DS.BRACOS[b]["ferramenta"] else 1 + DS.MAX_RODADAS_FERRAMENTA)
    assert DS.custo_item_braco("A")["custo_esperado_usd"] < DS.custo_item_braco("C")["custo_esperado_usd"] < DS.custo_item_braco("F")["custo_esperado_usd"] * 1.5
    d = protocolo["custos_por_desenho"]
    assert d["PILOTO_A_B_C_F"]["chamadas_esperadas"] == 144 and d["PILOTO_A_B_C_F"]["custo_max_usd"] < 0.10
    assert d["PRINCIPAL_COMPLETO_6_BRACOS"]["custo_max_usd"] < 1.0 and d["PRINCIPAL_FATORIAL_2x2_A_B_C_BC"]["chamadas_esperadas"] == 1440
    assert d["E1_original_A_vs_pacote"]["pares_item_agente"] == 153                   # 51 itens x 3 agentes do E1 original do M10
    assert d["E1_original_A_vs_pacote"]["chamadas_esperadas"] == 459                  # e nao 306: o braco com ferramenta exige 2 chamadas


# ---------------------------------------------------------------- analise
def test_permutacao_por_sinal_coincide_com_mcnemar_exato_com_1_agente():
    sys.path.insert(0, str(ROOT / "research/homologacao/inteligencia_coletiva"))
    import ic_estat as E
    rng = random.Random(7)
    for _ in range(40):
        b, c, z = rng.randint(0, 14), rng.randint(0, 14), rng.randint(0, 20)
        d = [1] * b + [-1] * c + [0] * z
        assert AN.p_permutacao_sinal(d) == pytest.approx(E.mcnemar(b, c)["p_exato"], abs=1e-12)


def test_permutacao_valores_conhecidos_e_agrupamento_menos_liberal():
    assert AN.p_permutacao_sinal([1, 1, 1, 1]) == pytest.approx(0.125) and AN.p_permutacao_sinal([]) == 1.0 and AN.p_permutacao_sinal([0, 0]) == 1.0
    assert AN.p_permutacao_sinal([1] * 6) == pytest.approx(2 / 64)
    # 3 agentes que mudam JUNTOS no mesmo item contam menos que 3 itens independentes
    assert AN.p_permutacao_sinal([3, 3, 3]) > AN.p_permutacao_sinal([1] * 9) and AN.p_permutacao_sinal([3, 3, 3]) == pytest.approx(0.25)


def _dados_sinteticos(rng, n_itens=60, agentes=("MAGNUS", "CHALLENGER", "SUPERVISOR"), efeitos=None):
    efeitos = efeitos or {"B": 0.0, "C": 0.30, "BC": 0.30, "D": 0.30, "F": 0.30}
    dados = {b: {} for b in DS.BRACOS}
    for i in range(n_itens):
        for a in agentes:
            base = rng.random() < 0.6
            dados["A"][(f"i{i}", a)] = int(base)
            for b, e in efeitos.items():
                dados[b][(f"i{i}", a)] = int(base or rng.random() < e)               # so melhora (efeito monotono)
    return dados


def test_analise_ponta_a_ponta_com_efeitos_conhecidos():
    dados = _dados_sinteticos(random.Random(3))
    r = AN.analisar(dados, DS.CONTRASTES)
    assert set(r) == {c[0] for c in DS.CONTRASTES}
    assert r["P2"]["diferenca"] > 0.1 and r["P2"]["p_holm_primarios"] < 0.05                      # ferramenta tem efeito 0,30 (sobre os 40% errados)
    assert r["P1"]["p_holm_primarios"] > 0.05 and r["P1"]["melhorou_so_novo"] == r["P1"]["melhorou_so_novo"]  # ordem sem efeito
    assert r["P1"]["melhorou_so_novo"] == 0 and r["P1"]["piorou_so_novo"] == 0                  # B == A nos dados sinteticos
    assert r["P3"]["papel"] == "primario" and r["S1"]["papel"] == "secundario" and "p_holm_primarios" not in r["S1"]
    assert all(0 <= r[c]["p_holm_primarios"] <= 1 for c in AN.PRIMARIOS)
    assert all(r[c]["p_holm_primarios"] >= r[c]["p_primario_permutacao_por_item"] - 1e-12 for c in AN.PRIMARIOS)
    assert r["P2"]["pares"] == 180 and r["P2"]["itens"] == 60
    # o McNemar por par ignora o agrupamento: aqui os agentes sao independentes, entao concordam em ordem de grandeza
    assert abs(r["P2"]["p_primario_permutacao_por_item"] - r["P2"]["p_mcnemar_exato_por_par_referencia"]) < 0.2


def _arm(vals):
    return {(f"i{k}", "MAGNUS"): v for k, v in enumerate(vals)}


def test_interacao_estimador_em_casos_construidos():
    n = 40
    aditivo = {"A": _arm([0] * n), "B": _arm([1, 0] * (n // 2)), "C": _arm([0] * n), "BC": _arm([1, 0] * (n // 2))}      # so a ordem ajuda; ferramenta nao: I = 0
    i = AN.interacao(aditivo, n_boot=300)
    assert i["disponivel"] and i["estimativa"] == 0 and i["ic95_bootstrap_itens"] == [0.0, 0.0]
    teto = {"A": _arm([0] * n), "B": _arm([1] * n), "C": _arm([1] * n), "BC": _arm([1] * n)}                          # cada fator sozinho resolve; juntos nao somam: I = -1
    assert AN.interacao(teto, n_boot=300)["estimativa"] == -1.0
    assert AN.interacao({"A": {}}, n_boot=10) == {"disponivel": False}


def test_holm_dos_primarios_usa_so_quatro_comparacoes():
    dados = _dados_sinteticos(random.Random(5))
    r = AN.analisar(dados, DS.CONTRASTES)
    bruto = [r[c]["p_primario_permutacao_por_item"] for c in AN.PRIMARIOS]
    ordem = sorted(range(4), key=lambda i: bruto[i])
    assert r[AN.PRIMARIOS[ordem[0]]]["p_holm_primarios"] == pytest.approx(min(1.0, 4 * bruto[ordem[0]]))


# ---------------------------------------------------------------- poder
def test_tabelas_de_poder_sao_reprodutiveis_e_coerentes():
    j = json.loads((PASTA / "e1f_poder.json").read_text(encoding="utf-8"))
    assert PO.tabela_contrastes() == j["contrastes"]
    assert PO.piloto() == j["piloto"] and PO.interacao_n() == j["interacao"]
    assert j["deff"] == pytest.approx(1.8) and j["alfa_holm_primeiro_passo"] == pytest.approx(0.0125)
    cen = j["contrastes"]["P1"]["cenarios"]
    assert all(0 <= x["poder_exato_alfa_holm_com_80_itens_x_3_agentes"] <= x["poder_exato_alfa_0_05_com_80_itens_x_3_agentes"] <= 1 for x in cen)
    ef = {x["efeito"]: x["poder_exato_alfa_holm_com_80_itens_x_3_agentes"] for x in cen if x["discordancia"] == "D_moderada"}
    assert ef["pessimista"] < ef["central"] < ef["otimista"]                       # monotono no efeito
    p3 = j["contrastes"]["P3"]["cenarios"]
    assert max(x["poder_exato_alfa_holm_com_80_itens_x_3_agentes"] for x in p3) < 0.5      # a instrucao NAO esta confirmatoriamente coberta pelo desenho principal


def test_simulacao_do_teste_real_concorda_com_a_aproximacao_e_respeita_o_tamanho():
    j = json.loads((PASTA / "e1f_poder.json").read_text(encoding="utf-8"))
    sim = PO.verificacao_simulada(n_sim=j["verificacao_simulada"][0]["n_sim"])
    assert sim == j["verificacao_simulada"]                                          # semente fixa => identico
    for s in sim[:-1]:
        assert abs(s["poder_simulado_permutacao_por_item"] - s["poder_aprox_exato_n_efetivo"]) < 0.08
    assert sim[-1]["taxa_de_rejeicao_simulada"] <= PO.ALFA_HOLM_PRIMEIRO_PASSO + 0.01


def test_piloto_nao_tem_poder_para_efeitos_pequenos():
    p = PO.piloto()
    assert p["poder_mcnemar_exato_alfa_0_05"]["delta=0.15, D=0.3"] < 0.3 and p["pares"] == 24
