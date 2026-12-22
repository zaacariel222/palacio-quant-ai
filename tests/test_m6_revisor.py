"""M6 (revisor independente): defeitos do revisor legado fechados com teste vermelho antes / verde depois.
Local, sem rede, sem chamada paga. Fixtures reaproveitadas de test_fase24o_autonomo (não modificado)."""
import dataclasses

import pytest

from palacio.autonomo import niveis as N, revisor as RV
from palacio.autonomo.engenheiro import Engenheiro
from test_fase24o_autonomo import BOM, ENT_REV, ERRO, PROJETO, GeradorSimulado, investigar


@pytest.fixture(scope="module")
def proposta():
    return investigar(BOM)


# ------------------------------------------------------------------ legado: homoglifos
def test_homoglifo_cirilico_nao_burla_revisor_diferente_do_autor(proposta):
    p = proposta
    falso = p.autor.replace("o", "\u043e").replace("e", "\u0435")          # o/e cirílicos: visualmente idêntico ao autor
    assert falso != p.autor
    assert N.normalizar_id(falso) == N.normalizar_id(p.autor)               # unificados
    v = RV.revisar(p, revisor_id=falso, entradas=dataclasses.replace(ENT_REV, origem=falso))
    assert not v.aprovada and not v.criterios["independencia"][0]


def test_id_com_alfabetos_misturados_e_rejeitado(proposta):
    misto = "revis\u043er_independente"                                     # 'o' cirílico no meio de texto latino
    v = RV.revisar(proposta, revisor_id=misto, entradas=dataclasses.replace(ENT_REV, origem=misto))
    assert not v.aprovada and not v.criterios["independencia"][0]
    assert "alfabeto" in v.criterios["independencia"][1]


def test_grego_tambem_e_unificado():
    assert N.normalizar_id("\u03bfp\u03b5rador") == N.normalizar_id("operador")      # omicron, epsilon gregos


# ------------------------------------------------------------------ legado: testes triviais
@pytest.mark.parametrize("fonte", [
    "def test_x():\n    assert True\n",
    "def test_x():\n    pass\n",
    "import calc\n\n\ndef test_x():\n    calc.media([1])\n",                                   # sem asserts
    "import calc\n\n\ndef test_x():\n    assert 1 == 1\n",
    "import calc\n\n\ndef test_x():\n    x = calc.media([2])\n    assert x == x\n",             # tautologia
    "def test_x():\n    assert 3 == 3\n",                                                       # não importa o módulo
    "import calc\n\n\ndef test_x():\n    assert len([1]) == 1\n",                              # importa mas não exercita
    "import calc\nimport pytest\n\n\n@pytest.mark.skip\ndef test_x():\n    assert calc.media([2]) == 2\n",
    "import calc\n\n\ndef test_x():\n    try:\n        assert calc.media([2]) == 99\n    except Exception:\n        pass\n",
])
def test_teste_trivial_do_revisor_nao_conta_como_independencia(proposta, fonte):
    ent = RV.EntradasRevisor(origem="revisor_independente", testes={"test_rev_trivial.py": fonte}, casos_dourados=("calc.media([2, 4])",))
    v = RV.revisar(proposta, entradas=ent)
    assert not v.aprovada
    assert not v.criterios["testes_do_revisor_substantivos"][0]


def test_teste_substantivo_continua_aprovado(proposta):
    assert RV.revisar(proposta, entradas=ENT_REV).aprovada


# ------------------------------------------------------------------ legado: caminho proibido vira veredito
@pytest.mark.parametrize("nome", ["config/test_rev.py", ".env", "src/palacio/risk/test_x.py", "../fora/test_x.py"])
def test_teste_do_revisor_em_caminho_proibido_e_veredito_reprovado_nao_excecao(proposta, nome):
    ent = RV.EntradasRevisor(origem="revisor_independente", testes={nome: "import calc\n\n\ndef test_x():\n    assert calc.media([2]) == 2\n"})
    v = RV.revisar(proposta, entradas=ent)                                  # não pode levantar CaminhoProibido
    assert not v.aprovada and "caminho" in v.motivo.lower()


def test_teste_de_reproducao_do_gerador_em_caminho_proibido_na_proposta_vira_reprovado(proposta):
    p = dataclasses.replace(proposta, teste_reproducao={"config/test_repro.py": "x"})
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada


# ====================================================================== M6 estrito: identidade, proveniência, 8 passos
from palacio.autonomo import evidencias as EV, identidade as ID, qualidade_teste as QT, reproducao as RP, verificacao as VF

REV_PROPRIOS = {
    "test_rev_proprio.py": "import calc\n\n\ndef test_rev_media_par():\n    assert calc.media([2, 4]) == 3\n\n\n"
                           "def test_rev_vazia_soma_um():\n    assert calc.media([]) + 1 == 1.0\n",
}
CASOS_REV = ("calc.media([2, 4])", "calc.validar(0)")


def montar(tmp_path, testes=None, casos=CASOS_REV, rotulo_revisor="revisor_independente"):
    cart = ID.Cartorio(segredo=b"segredo-do-teste-de-cartorio-32by")
    autor = cart.emitir("autor", "engenheiro_autonomo", tmp_path / "autor")
    rev = cart.emitir("revisor", rotulo_revisor, tmp_path / "revisor")
    amb = ID.AmbienteRevisao(cart, rev)
    comps = [amb.ingerir_teste(n, t) for n, t in (REV_PROPRIOS if testes is None else testes).items()]
    if casos:
        comps.append(amb.ingerir_casos(tuple(casos)))
    return cart, autor, rev, amb, comps


# ---------------------------------------------------------------- identidade
def test_cartorio_emite_ids_estaveis_unicos_e_validaveis(tmp_path):
    cart, autor, rev, _, _ = montar(tmp_path)
    assert autor.id != rev.id and autor.id.startswith("autor:") and rev.id.startswith("revisor:")
    assert cart.validar(autor, "autor")[0] and cart.validar(rev, "revisor")[0]
    assert cart.cadeia_integra() and len(cart.registro()) >= 2


def test_identidade_forjada_ou_com_papel_trocado_e_recusada(tmp_path):
    cart, autor, rev, _, _ = montar(tmp_path)
    assert not cart.validar(rev, "autor")[0]                                              # papel errado
    forjada = dataclasses.replace(rev, id="revisor:000099:deadbeef")                      # id inventado, selo copiado
    assert not cart.validar(forjada, "revisor")[0]
    outro = ID.Cartorio(segredo=b"outro-segredo-qualquer-0000000000")
    assert not outro.validar(rev, "revisor")[0]                                           # de outro cartório
    assert not cart.validar("revisor_independente", "revisor")[0]                         # string livre não é identidade
    promovida = dataclasses.replace(autor, papel="revisor")                               # autor se declara revisor
    assert not cart.validar(promovida, "revisor")[0]


def test_cartorio_recusa_rotulo_com_alfabetos_misturados_e_ambientes_aninhados(tmp_path):
    cart = ID.Cartorio()
    with pytest.raises(ValueError, match="alfabetos"):
        cart.emitir("revisor", "revis\u043er", tmp_path / "r")
    cart.emitir("autor", "a", tmp_path / "autor")
    with pytest.raises(ValueError, match="disjuntos"):
        cart.emitir("revisor", "r", tmp_path / "autor" / "dentro")                      # revisor dentro do diretório do autor
    with pytest.raises(ValueError):
        cart.emitir("gerador", "x", tmp_path / "g")                                       # papel inexistente


# ---------------------------------------------------------------- proveniência
def test_arquivo_do_revisor_adulterado_depois_da_comprovacao_e_detectado(tmp_path):
    cart, autor, rev, amb, comps = montar(tmp_path)
    alvo = next(c for c in comps if c.nome == "test_rev_proprio.py")
    ok = ID.carregar_comprovadas(cart, rev, comps, dir_autor=autor.ambiente)
    assert not ok.problemas and "test_rev_proprio.py" in ok.testes
    from pathlib import Path
    Path(alvo.caminho).write_text("import calc\n\n\ndef test_x():\n    assert calc.media([1]) == 1\n", encoding="utf-8")      # troca o conteúdo
    ruim = ID.carregar_comprovadas(cart, rev, comps, dir_autor=autor.ambiente)
    assert any("alterado" in m for m in ruim.problemas) and "test_rev_proprio.py" not in ruim.testes


def test_comprovante_forjado_ou_de_outra_identidade_e_recusado(tmp_path):
    cart, autor, rev, amb, comps = montar(tmp_path)
    c0 = comps[0]
    falso = dataclasses.replace(c0, selo="0" * 64)
    assert any("selo" in m for m in ID.carregar_comprovadas(cart, rev, [falso]).problemas)
    outra = dataclasses.replace(c0, revisor_id="revisor:000077:aaaaaaaa")
    assert ID.carregar_comprovadas(cart, rev, [outra]).problemas


def test_arquivo_do_autor_nao_serve_de_entrada_do_revisor(tmp_path):
    cart, autor, rev, amb, comps = montar(tmp_path)
    (tmp_path / "autor").mkdir(exist_ok=True)
    arq = tmp_path / "autor" / "test_do_autor.py"
    arq.write_text("import calc\n\n\ndef test_a():\n    assert calc.media([2]) == 2\n", encoding="utf-8")
    sha = ID._sha(arq.read_bytes())
    falso = ID.Comprovante(rev.id, "test_do_autor.py", sha, str(arq), cart._hmac("arq", rev.id, "test_do_autor.py", sha, str(arq)))   # selo até válido
    r = ID.carregar_comprovadas(cart, rev, [falso], dir_autor=autor.ambiente)
    assert any("fora do ambiente de revisão" in m or "diretório do autor" in m for m in r.problemas)


@pytest.mark.parametrize("nome", ["../x.py", "/abs/test.py", ".env", "config/test_a.py", "a b.py"])
def test_ambiente_recusa_nome_de_arquivo_perigoso(tmp_path, nome):
    _, _, _, amb, _ = montar(tmp_path)
    with pytest.raises(ValueError):
        amb.ingerir_teste(nome, "x")


# ---------------------------------------------------------------- qualidade e similaridade (unitários)
def test_quase_duplicata_com_comentario_nome_e_variaveis_trocados_e_detectada():
    ger = "import calc\n\n\ndef test_media_vazia():\n    assert calc.media([]) == 0.0\n"
    copia = "# escrito pelo revisor\nimport calc\n\n\ndef test_outro_nome():\n    '''doc'''\n    assert calc.media([]) == 0.0   # igual\n"
    assert QT.quase_duplicado(copia, {"g": ger}) == ["g"]
    novo = "import calc\n\n\ndef test_outra_entrada():\n    assert calc.media([5]) == 5\n"
    assert QT.quase_duplicado(novo, {"g": ger}) == []


def test_analise_de_qualidade_aceita_teste_real_e_recusa_trivial():
    mods = QT.modulos_de_arquivos(["calc.py"])
    assert QT.analisar(REV_PROPRIOS["test_rev_proprio.py"], mods).valido
    for fonte in ("def test_a():\n    assert True\n", "def test_a():\n    pass\n", "import calc\ndef test_a():\n    assert 1\n", "def test_a(:\n"):
        assert not QT.analisar(fonte, mods).valido
    derivado = "from calc import media as m\n\n\ndef test_a():\n    r = m([4])\n    assert r == 4\n"
    assert QT.analisar(derivado, mods).valido                                              # variável derivada do módulo corrigido conta
    com_raises = "import calc\nimport pytest\n\n\ndef test_a():\n    with pytest.raises(ValueError):\n        calc.validar(-1)\n"
    assert QT.analisar(com_raises, mods).valido


# ---------------------------------------------------------------- classificação da causa (unitário)
@pytest.mark.parametrize("tag,msg,texto,esperadas,quando", [
    ("failure", "assert 1 == 2", "", set(), ("ASSERCAO", True)),
    ("failure", "AssertionError: x", "", set(), ("ASSERCAO", True)),
    ("failure", "ModuleNotFoundError: No module named 'x'", "", {"ZeroDivisionError"}, ("INVALIDA:ModuleNotFoundError", False)),
    ("failure", "ImportError: cannot import name", "", set(), ("INVALIDA:ImportError", False)),
    ("failure", "NameError: name 'y' is not defined", "calc.py:2", {"NameError"}, ("INVALIDA:NameError", False)),   # nem declarada salva
    ("failure", "SyntaxError: invalid", "", set(), ("INVALIDA:SyntaxError", False)),
    ("error", "collection failure", "ModuleNotFoundError: x", set(), ("ERRO_DE_COLETA_IMPORTACAO_OU_SINTAXE", False)),
    ("error", "collection failure", "", set(), ("ERRO_DE_COLETA_OU_FIXTURE", False)),
    ("skipped", "x", "", set(), ("TESTE_PULADO", False)),
    ("failure", "ZeroDivisionError: division by zero", "calc.py:2: ZeroDivisionError", {"ZeroDivisionError"}, ("EXCECAO_ESPERADA:ZeroDivisionError", True)),
    ("failure", "ZeroDivisionError: division by zero", "test_x.py:5: ZeroDivisionError", {"ZeroDivisionError"}, ("EXCECAO_INESPERADA:ZeroDivisionError", False)),  # não veio do código corrigido
    ("failure", "KeyError: 'a'", "calc.py:2", {"ZeroDivisionError"}, ("EXCECAO_INESPERADA:KeyError", False)),
    ("failure", "Failed: DID NOT RAISE <class 'ValueError'>", "", set(), ("NAO_LEVANTOU_EXCECAO_ESPERADA", True)),
])
def test_classificacao_da_causa_da_falha(tag, msg, texto, esperadas, quando):
    assert RP.classificar(tag, msg, texto, esperadas, {"calc.py"}) == quando


# ---------------------------------------------------------------- pipeline completo (poucos casos: cada um roda sandboxes)
@pytest.fixture(scope="module")
def aprovado_estrito(tmp_path_factory, proposta):
    tmp = tmp_path_factory.mktemp("m6")
    cart, autor, rev, amb, comps = montar(tmp)
    reg = EV.RegistroEvidencias()
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps, registro=reg)
    return rel, reg, cart, autor, rev, comps


def test_pipeline_aprova_correcao_boa_com_os_8_passos_e_evidencia(aprovado_estrito):
    rel, reg, *_ = aprovado_estrito
    assert rel.aprovada, rel.veredito.motivo
    assert rel.veredito.estado == "APROVADA_PARA_REVISAO_HUMANA" and rel.veredito.prova["origem_comprovada"] is True
    assert all(d["ok"] for d in rel.passos.values()), rel.passos
    assert set(rel.passos) == {"0_identidade", "1_reproduz_defeito_original", "2_teste_independente", "3_teste_falha_no_anterior_pelo_motivo_esperado",
                               "4_passa_no_corrigido", "5_regressao", "6_efeitos_colaterais", "7_reversibilidade", "8_evidencia_permanente"}
    assert reg.verificar_cadeia() == (True, None) and len(reg.linhas()) == 1 and reg.linhas()[0]["hash"] == rel.evidencia
    VF.exigir_origem_comprovada(rel.veredito)                                              # não levanta


def test_veredito_legado_sem_comprovacao_nao_passa_no_gate_de_origem(proposta):
    v = RV.revisar(proposta, entradas=ENT_REV)
    assert v.aprovada                                                                      # legado continua aprovando (compatível)...
    with pytest.raises(N.Negado):
        VF.exigir_origem_comprovada(v)                                                     # ...mas a origem é só declarada


def test_gerador_nao_declara_origem_independente_comprovante_de_outro_cartorio(tmp_path, proposta):
    cart, autor, rev, amb, comps = montar(tmp_path)
    impostor = ID.Cartorio(segredo=b"o-gerador-monta-o-proprio-cartorio")
    a2 = impostor.emitir("autor", "engenheiro_autonomo", tmp_path / "a2")
    r2 = impostor.emitir("revisor", "revisor_falso", tmp_path / "r2")
    comps2 = [ID.AmbienteRevisao(impostor, r2).ingerir_teste("test_rev_proprio.py", REV_PROPRIOS["test_rev_proprio.py"])]
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=r2, comprovantes=comps2)
    assert not rel.aprovada and not rel.veredito.criterios["identidade_emitida_e_distinta"][0]
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=autor, comprovantes=comps)       # autor como revisor
    assert not rel.aprovada


def test_proposta_com_autor_diferente_da_identidade_emitida_e_rejeitada(tmp_path, proposta):
    cart, autor, rev, amb, comps = montar(tmp_path)
    p2 = dataclasses.replace(proposta, autor="alguem_que_nao_foi_emitido")
    rel = VF.verificar(p2, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps)
    assert not rel.aprovada and "autor declarado" in rel.veredito.criterios["identidade_emitida_e_distinta"][1]


def test_revisor_sem_entradas_comprovadas_nao_aprova(tmp_path, proposta):
    cart, autor, rev, amb, _ = montar(tmp_path)
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=[])
    assert not rel.aprovada and not rel.veredito.criterios["origem_comprovada"][0]


def test_copia_do_teste_do_gerador_no_ambiente_do_revisor_nao_e_independente(tmp_path, proposta):
    copia = "# revisado\n" + next(iter(proposta.teste_reproducao.values())).replace("test_media_vazia", "test_conferencia")
    cart, autor, rev, amb, comps = montar(tmp_path, testes={"test_conferencia.py": copia}, casos=())
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps)
    assert not rel.aprovada and not rel.veredito.criterios["entradas_independentes"][0]


def test_reprodutor_do_revisor_que_so_copia_o_gerador_nao_conta_como_reproducao(tmp_path, proposta):
    # o revisor traz um teste próprio que passa antes e depois + uma cópia do gerador: nada próprio reproduz o defeito
    so_regressao = {"test_rev_proprio.py": "import calc\n\n\ndef test_rev_media_par():\n    assert calc.media([2, 4]) == 3\n\n\n"
                    "def test_rev_vazia():\n    assert calc.media([]) == 0.0\n"}
    cart, autor, rev, amb, comps = montar(tmp_path, testes=so_regressao, casos=())
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps)
    assert not rel.aprovada and not rel.veredito.criterios["revisor_reproduz_o_defeito"][0]


def test_reproducao_por_importacao_ausente_nao_e_reproducao_valida(tmp_path):
    repro_quebrado = {"test_repro_media.py": "import calc_que_nao_existe\n\n\ndef test_media_vazia():\n    assert calc_que_nao_existe.media([]) == 0.0\n"}

    class G(GeradorSimulado):
        def teste_de_reproducao(self, e, c, a):
            return repro_quebrado
    p = Engenheiro(G(BOM)).investigar(PROJETO, ERRO, ("calc.media([1, 2, 3])",))
    assert not isinstance(p, str)                                                          # o engenheiro até propõe (falha de coleta conta como "falhou")
    cart, autor, rev, amb, comps = montar(tmp_path)
    rel = VF.verificar(p, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps)
    assert not rel.aprovada
    assert not rel.veredito.criterios["causa_corrigida"][0] and "motivo que não é o defeito" in rel.veredito.criterios["causa_corrigida"][1] or \
        not rel.veredito.criterios["causa_corrigida"][0]
    assert any("ERRO_DE_COLETA" in str(x) for x in rel.veredito.prova["reproducao"]["antes"])


def test_teste_do_revisor_que_falha_por_importacao_nao_e_aceito_como_reproducao(tmp_path, proposta):
    quebrado = {"test_rev_proprio.py": "import calc\nfrom calc import funcao_que_nao_existe\n\n\ndef test_rev_x():\n    assert funcao_que_nao_existe([]) == 0.0\n\n\n"
                "def test_rev_media_par():\n    assert calc.media([2, 4]) == 3\n"}
    cart, autor, rev, amb, comps = montar(tmp_path, testes=quebrado, casos=())
    rel = VF.verificar(proposta, cartorio=cart, ident_autor=autor, ident_revisor=rev, comprovantes=comps)
    assert not rel.aprovada
    assert not rel.veredito.criterios["revisor_reproduz_o_defeito"][0] or not rel.veredito.criterios["testes_do_revisor_nao_quebrados"][0]


# ---------------------------------------------------------------- passo 6: efeitos colaterais (unitários, sem sandbox)
def _prop_com(arquivos, diff=None, reversao=None, mudancas=("calc.media([])",)):
    p = investigar(BOM)
    from palacio.autonomo.engenheiro import Correcao
    corr = Correcao(arquivos, mudancas_esperadas=mudancas)
    return dataclasses.replace(p, correcao=corr, diff=p.diff if diff is None else diff, reversao=p.reversao if reversao is None else reversao)


def test_efeitos_estaticos_detectam_import_novo_escrita_e_diff_fora_do_declarado():
    base = BOM["calc.py"]
    assert VF.efeitos_estaticos(_prop_com(dict(BOM))) == []
    assert any("import novo" in a for a in VF.efeitos_estaticos(_prop_com({"calc.py": "import os\n" + base})))
    assert any("import novo" in a for a in VF.efeitos_estaticos(_prop_com({"calc.py": "import requests\n" + base})))
    assert any("dependência nova" in a for a in VF.efeitos_estaticos(_prop_com({"calc.py": "import numpy\n" + base})))
    assert VF.efeitos_estaticos(_prop_com({"calc.py": "import math\n" + base})) == []                       # stdlib sem E/S é aceita
    assert any("escrita" in a for a in VF.efeitos_estaticos(_prop_com({"calc.py": base + "\n\ndef _l():\n    open('x.txt', 'w').write('1')\n"})))
    assert any("escrita" in a for a in VF.efeitos_estaticos(_prop_com({"calc.py": base + "\n\ndef _l():\n    eval('1')\n"})))
    assert VF.efeitos_estaticos(_prop_com({"calc.py": base + "\n\ndef _l():\n    return open('x.txt').read()\n"})) == []   # leitura não é escrita
    desvio = _prop_com(dict(BOM), diff="--- a/calc.py\n+++ b/calc.py\n--- a/outro_modulo.py\n+++ b/outro_modulo.py\n")
    assert any("fora do declarado" in a for a in VF.efeitos_estaticos(desvio))


def test_reversao_byte_a_byte_pega_diferenca_de_um_caractere():
    p = investigar(BOM)
    assert VF.reversao_byte_a_byte(p)[0]
    ruim = dataclasses.replace(p, reversao={"calc.py": PROJETO["calc.py"] + " "})
    assert not VF.reversao_byte_a_byte(ruim)[0]
    extra = dataclasses.replace(p, reversao={**p.reversao, "test_calc.py": PROJETO["test_calc.py"]})
    assert not VF.reversao_byte_a_byte(extra)[0]                                           # reversão mexendo em arquivo que a correção não tocou
    assert not VF.reversao_byte_a_byte(dataclasses.replace(p, reversao={}))[0]


def test_sondagem_diferencial_pega_correcao_que_engole_excecao_e_aceita_a_boa():
    p_ruim = _prop_com({"calc.py": PROJETO["calc.py"].replace("    return sum(xs) / len(xs)",
                                                              "    try:\n        return sum(xs) / len(xs)\n    except Exception:\n        return 0.0")})
    nao, mesma, criados = VF.sondagem_diferencial(p_ruim, {"ZeroDivisionError"})
    assert any("calc.media(1)" in x for x in nao) and not criados                  # TypeError virou 0.0 para entradas NÃO vazias
    nao, mesma, criados = VF.sondagem_diferencial(investigar(BOM), {"ZeroDivisionError"})
    assert nao == [] and any("calc.media('')" in x for x in mesma)                         # '' deixa de dar ZeroDivisionError: mesma causa


# ---------------------------------------------------------------- evidências
def test_evidencias_so_acrescentam_e_adulteracao_quebra_a_cadeia(tmp_path):
    reg = EV.RegistroEvidencias(tmp_path / "ev.sqlite")
    h1 = reg.anexar("a", {"x": 1})
    h2 = reg.anexar("b", {"y": 2})
    ponta = reg.ponta()
    assert ponta == h2 and reg.verificar_cadeia(ponta) == (True, None)
    import sqlite3
    for sql in ("UPDATE evidencias SET payload='{}'", "DELETE FROM evidencias"):
        with pytest.raises(sqlite3.DatabaseError):
            reg.db.execute(sql)
    reg.db.execute("DROP TRIGGER ev_sem_update")                                         # quem tem acesso ao arquivo contorna o gatilho...
    reg.db.execute("UPDATE evidencias SET payload='{\"x\": 9}' WHERE n=1")
    reg.db.commit()
    assert reg.verificar_cadeia() == (False, 1)                                          # ...mas a cadeia de hashes denuncia
    reg2 = EV.RegistroEvidencias()
    reg2.anexar("a", {}); reg2.anexar("b", {})
    ponta2 = reg2.ponta()
    reg2.db.execute("DROP TRIGGER ev_sem_delete"); reg2.db.execute("DELETE FROM evidencias WHERE n=2"); reg2.db.commit()
    assert reg2.verificar_cadeia() == (True, None) and reg2.verificar_cadeia(ponta2) == (False, -1)   # truncamento só com a ponta guardada fora


# ---------------------------------------------------------------- correção que reescreve o próprio teste de reprodução (achado M6)
def test_correcao_que_sobrescreve_o_teste_de_reproducao_ou_testes_do_projeto_e_rejeitada():
    p0 = investigar(BOM)
    nome = next(iter(p0.teste_reproducao))
    silencia = {"calc.py": PROJETO["calc.py"], nome: "import calc\n\n\ndef test_media_vazia():\n    assert calc.media([1]) == 1\n"}   # código igual, teste trocado
    p = dataclasses.replace(p0, correcao=dataclasses.replace(p0.correcao, arquivos=silencia), reversao={"calc.py": PROJETO["calc.py"]})
    so_regressao = RV.EntradasRevisor(origem="revisor_independente", testes={"test_rev_regressao.py": "import calc\n\n\ndef test_r():\n    assert calc.media([2, 4]) == 3\n"})
    v = RV.revisar(p, entradas=so_regressao)
    assert not v.aprovada and not v.criterios["correcao_nao_toca_testes"][0]


def test_constante_nova_sem_origem_e_sinalizada_e_a_documentada_nao():
    p = investigar(BOM)
    assert VF.constantes_sem_origem(p, []) == []
    escondido = _prop_com({"calc.py": BOM["calc.py"].replace("    return sum(xs) / len(xs)", "    if len(xs) > 100:\n        return -1.0\n    return sum(xs) / len(xs)")})
    assert any("100" in a for a in VF.constantes_sem_origem(escondido, []))
    assert VF.constantes_sem_origem(escondido, ["def test_x():\n    assert calc.media(list(range(100))) == 50\n"]) == []
    declarada = dataclasses.replace(escondido, correcao=dataclasses.replace(escondido.correcao, mudancas_esperadas=("calc.media(list(range(100)))",)))
    assert VF.constantes_sem_origem(declarada, []) == []
