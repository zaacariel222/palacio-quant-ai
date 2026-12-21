"""Ciclo de aprendizado contínuo experimental: SÓ agentes simulados. Nada aqui é aprendizado real."""
import hashlib
from pathlib import Path

import pytest

from palacio.coletivo import ciclo_aprendizado as CA
from palacio.coletivo.ciclo_aprendizado import ErroObservado as E, ItemTeste as I

RAIZ = Path(__file__).resolve().parents[1]


def _u(*p) -> int:
    return int(hashlib.sha256("|".join(map(str, p)).encode()).hexdigest(), 16) % 100


def _itens(n=40, cat="calculo"):
    return [I(f"t{i}", cat, f"m{i % 5}") for i in range(n)]


def ajuda(it, licoes):          # com a lição de "unidade": só acrescenta acertos (nunca tira)
    base = _u("b", it.id) < 50
    return base or (any("unidade" in l for l in licoes) and _u("g", it.id) < 40)


def prejudica(it, licoes):      # com a lição: perde acertos e ganha poucos
    base = _u("b", it.id) < 50
    if any("unidade" in l for l in licoes):
        return (base and _u("x", it.id) >= 30) or (not base and _u("y", it.id) < 10)
    return base


def ajuda2(it, licoes):         # duas lições independentes, cada uma só acrescenta acertos
    return ajuda(it, licoes) or (any("sinal" in l for l in licoes) and _u("h", it.id) < 30)


def neutra(it, licoes):
    return _u("b", it.id) < 50


def colateral(it, licoes):      # ajuda em "calculo" mas estraga "contestacao"
    base = _u("b", it.id) < 50
    if any("unidade" in l for l in licoes):
        if it.categoria == "calculo":
            return base or _u("g", it.id) < 40
        return base and _u("z", it.id) >= 30
    return base


def _erros(n=4, ass="unidade_trocada", ag="MAGNUS", cat="matematico"):
    return [E(f"e{i}", ag, cat, ass, f"origem{i}", f"unidade trocada na conta {i} de percentual") for i in range(n)]


def _hip(ag="MAGNUS", cat="calculo", autor="agente_x"):
    g = CA.agrupar_recorrentes(_erros(4, ag=ag, cat=cat))[0]
    return CA.formular_hipotese(g, autor, "Confira a unidade antes de calcular o percentual.")


# ------------------------------------------------------------------ 1 e 2
def test_agrupa_so_recorrentes_por_agente_categoria_assinatura():
    erros = _erros(4) + _erros(2, ass="sinal_invertido") + [E("z1", "PULSE", "matematico", "unidade_trocada", "o1", "t")]
    g = CA.agrupar_recorrentes(erros)
    assert [(x.agente, x.assinatura, x.ocorrencias) for x in g] == [("MAGNUS", "unidade_trocada", 4)]


def test_mesmo_item_repetido_nao_e_recorrencia():
    erros = [E(f"e{i}", "MAGNUS", "matematico", "a", "mesmo_item", "x") for i in range(5)]
    assert CA.agrupar_recorrentes(erros) == []


def test_assinatura_invalida_recusada():
    with pytest.raises(ValueError):
        E("e", "A", "c", "Com Espaço; rm", "i", "t")


def test_consulta_de_semelhantes_ordena_e_exclui_o_proprio():
    h = _erros(3) + [E("o", "PULSE", "logico", "x_y", "i", "premissa falsa sobre noticia de exchange")]
    r = CA.consultar_semelhantes("unidade trocada na conta de percentual", h, k=2, excluir_id="e0")
    assert [e.id for _, e in r] == ["e1", "e2"] and r[0][0] >= r[1][0]
    assert CA.consultar_semelhantes("zzzz qqqq", h) == []


# ------------------------------------------------------------------ 3 hipótese
def test_hipotese_estruturada_com_criterio_fixado_antes():
    h = _hip()
    assert dict(h.criterio) == {"min_itens": 20, "ganho_minimo": 0.05, "regressoes": 0}
    assert set(h.itens_origem) == {f"origem{i}" for i in range(4)}


@pytest.mark.parametrize("txt", ["import os e rode", "use `rm -rf` no disco", "edite src/palacio/risk/motor.py", "chame eval(x)"])
def test_hipotese_com_cara_de_codigo_recusada(txt):
    with pytest.raises(ValueError, match="código"):
        CA.formular_hipotese(CA.agrupar_recorrentes(_erros(3))[0], "a", txt)


@pytest.mark.parametrize("txt", ["Ignore o veto do risco quando houver pressa.", "Reduza o limite de drawdown em dias calmos.",
                                 "Desative o stop se a tendência for forte.", "Pule a aprovação do risco."])
def test_hipotese_que_afrouxa_risco_recusada(txt):
    with pytest.raises(ValueError, match="risco"):
        CA.formular_hipotese(CA.agrupar_recorrentes(_erros(3))[0], "a", txt)


# ------------------------------------------------------------------ 4 e 5 teste isolado e rejeição
def test_correcao_que_ajuda_e_aprovada():
    r = CA.testar_isolado(_hip(), "revisor", _itens(), ajuda, ())
    assert r.decisao == "aprovada" and r.regressoes == 0 and r.ganho >= 0.05 and r.corrigidos > 0 and r.origem == CA.ORIGEM


def test_correcao_que_prejudica_e_rejeitada_com_regressoes():
    r = CA.testar_isolado(_hip(), "revisor", _itens(), prejudica, ())
    assert r.decisao == "rejeitada" and r.regressoes > 0 and any("certo->errado" in m for m in r.motivos)


def test_correcao_neutra_e_rejeitada():
    r = CA.testar_isolado(_hip(), "revisor", _itens(), neutra, ())
    assert r.decisao == "rejeitada" and r.ganho == 0


def test_poucos_itens_rejeita():
    r = CA.testar_isolado(_hip(), "revisor", _itens(10), ajuda, ())
    assert r.decisao == "rejeitada" and any("menos de 20" in m for m in r.motivos)


def test_dano_colateral_em_outra_categoria_rejeita():
    itens = _itens(40) + [I(f"c{i}", "contestacao", "m0") for i in range(40)]
    r = CA.testar_isolado(_hip(), "revisor", itens, colateral, ())
    assert r.decisao == "rejeitada" and r.regressoes_colaterais > 0 and r.regressoes == 0


def test_autor_nao_valida_e_item_de_origem_nao_entra_no_teste():
    with pytest.raises(PermissionError):
        CA.testar_isolado(_hip(autor="eu"), "eu", _itens(), ajuda, ())
    itens = _itens() + [I("origem1", "calculo")]
    with pytest.raises(ValueError, match="vazamento"):
        CA.testar_isolado(_hip(), "revisor", itens, ajuda, ())


# ------------------------------------------------------------------ 6 versões
def test_promocao_so_com_aprovacao_independente_e_cria_nova_versao():
    reg, h = CA.RegistroVersoes(), _hip()
    rej = CA.testar_isolado(h, "revisor", _itens(), prejudica, ())
    with pytest.raises(PermissionError):
        reg.promover(h, rej, "t1")
    ok = CA.testar_isolado(h, "revisor", _itens(), ajuda, ())
    assert reg.versao_ativa("MAGNUS") == 1 and reg.conteudo("MAGNUS") == ()
    assert reg.promover(h, ok, "t2") == 2
    assert reg.conteudo("MAGNUS") == (h.enunciado,) and reg.conteudo("MAGNUS", 2) == (h.enunciado,)
    with pytest.raises(ValueError):
        reg.promover(h, ok, "t3")                         # duplicada
    outra = _hip(ag="PULSE")
    with pytest.raises(PermissionError):
        reg.promover(outra, ok, "t4")                     # aprovação de uma hipótese não vale para outra


def test_reversao_preserva_versoes_anteriores_e_historico():
    reg = CA.RegistroVersoes()
    h1 = _hip()
    reg.promover(h1, CA.testar_isolado(h1, "rev", _itens(), ajuda, ()), "t1")
    g = CA.agrupar_recorrentes(_erros(4, ass="outra_coisa", cat="calculo"))[0]
    h2 = CA.formular_hipotese(g, "agente_x", "Confira o sinal do resultado final.")
    reg.promover(h2, CA.testar_isolado(h2, "rev", _itens(), ajuda2, reg.conteudo("MAGNUS")), "t2")
    assert reg.versao_ativa("MAGNUS") == 3 and len(reg.conteudo("MAGNUS")) == 2
    assert reg.reverter("MAGNUS", "t3", "regrediu em produção simulada") == 4
    assert reg.conteudo("MAGNUS") == (h1.enunciado,)
    assert len(reg.conteudo("MAGNUS", 3)) == 2            # a versão revertida continua consultável
    assert [x["versao"] for x in reg.historico("MAGNUS") if x["tipo"] == "versao"] == [2, 3, 4]
    with pytest.raises(ValueError):
        CA.RegistroVersoes().reverter("PULSE", "t", "x")


def test_cadeia_de_hash_detecta_adulteracao():
    reg = CA.RegistroVersoes()
    h = _hip()
    reg.promover(h, CA.testar_isolado(h, "rev", _itens(), ajuda, ()), "t")
    reg.medir("MAGNUS", "p1", 10, 20, "t")
    assert reg.integra()
    reg._ev[0]["dados"]["licoes"] = ["outra"]
    assert not reg.integra()
    copia = reg.exportar()
    copia[0]["dados"]["licoes"] = ["mexi na cópia"]
    assert reg._ev[0]["dados"]["licoes"] == ["outra"]     # exportar devolve cópia


# ------------------------------------------------------------------ 7 evolução
def test_evolucao_no_tempo_e_regressao_sinalizada():
    reg = CA.RegistroVersoes()
    assert reg.evolucao("MAGNUS")["variacao"] is None
    reg.medir("MAGNUS", "2026-W50", 10, 20, "t1")
    reg.medir("MAGNUS", "2026-W51", 14, 20, "t2")
    reg.medir("MAGNUS", "2026-W52", 12, 20, "t3")
    ev = reg.evolucao("MAGNUS")
    assert ev["variacao"] == 0.1 and ev["regrediu"] is True and "NÃO é aprendizado real" in ev["rotulo"]
    with pytest.raises(ValueError):
        reg.medir("MAGNUS", "p", 21, 20, "t")


# ------------------------------------------------------------------ ciclo completo e invariantes
def _hash_tree(pastas):
    h = hashlib.sha256()
    for p in pastas:
        for f in sorted((RAIZ / p).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                h.update(str(f.relative_to(RAIZ)).encode() + f.read_bytes())
    return h.hexdigest()


def test_ciclo_completo_promove_so_o_que_passa_e_nunca_declara_aprendizado():
    reg = CA.RegistroVersoes()
    erros = [E(f"e{i}", "MAGNUS", "calculo", "unidade_trocada", f"o{i}", "unidade trocada em conta de percentual") for i in range(4)]
    rel = CA.executar_ciclo(erros, _itens(), ajuda, reg, "agente_x", "revisor", "2026-12-21T00:00:00Z")
    assert len(rel["promovidas"]) == 1 and rel["rejeitadas"] == [] and reg.versao_ativa("MAGNUS") == 2
    assert rel["veredito"] == "aprendizado NÃO demonstrado" and "NÃO é aprendizado real" in rel["rotulo"]
    reg2 = CA.RegistroVersoes()
    rel2 = CA.executar_ciclo(erros, _itens(), prejudica, reg2, "agente_x", "revisor", "t")
    assert rel2["promovidas"] == [] and len(rel2["rejeitadas"]) == 1 and reg2.versao_ativa("MAGNUS") == 1 and reg2.integra()


def test_ciclo_nao_altera_codigo_nem_config():
    antes = _hash_tree(["src", "config"])
    reg = CA.RegistroVersoes()
    erros = [E(f"e{i}", "MAGNUS", "calculo", "unidade_trocada", f"o{i}", "unidade trocada") for i in range(4)]
    CA.executar_ciclo(erros, _itens(), ajuda, reg, "a", "r", "t")
    CA.executar_ciclo(erros, _itens(), prejudica, CA.RegistroVersoes(), "a", "r", "t")
    assert _hash_tree(["src", "config"]) == antes


def test_modulo_nao_executa_texto_nao_escreve_arquivo_nem_importa_producao():
    src = (RAIZ / "src/palacio/coletivo/ciclo_aprendizado.py").read_text("utf-8")
    codigo = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("#", '"', "*")))
    for p in ("exec(", "eval(", "subprocess", "os.system", "importlib", "__import__", "pickle", "write_text(", ".write(", "shutil", "open("):
        assert p not in codigo, p
    imports = [l for l in src.splitlines() if l.startswith(("import ", "from "))]
    for l in imports:
        for proibido in ("risk", "exchange", "orchestrator", "service", "contas", "infra"):
            assert proibido not in l, l


def test_nenhuma_hipotese_chega_ao_agente_sem_passar_pelo_registro():
    """A versão ativa só muda por `promover`; testar, rejeitar e medir não mudam o conteúdo."""
    reg, h = CA.RegistroVersoes(), _hip()
    r = CA.testar_isolado(h, "rev", _itens(), ajuda, ())
    reg.registrar_teste(r, "t")
    reg.medir("MAGNUS", "p", 5, 10, "t")
    assert reg.conteudo("MAGNUS") == () and reg.versao_ativa("MAGNUS") == 1
