"""Bateria DETERMINÍSTICA de casos (36): corrigíveis, correções incorretas, defeitos não corrigíveis com segurança e falsos alarmes.
Nada é sorteado: a ordem e o conteúdo são fixos. Os testes do REVISOR por defeito são escritos sem olhar para as correções
incorretas; não foram ajustados para pegá-las (as lacunas aparecem como 'incorreta aprovada')."""
from __future__ import annotations

from dataclasses import dataclass, field

from rv_projeto import CALC, ERROS, ESTOQUE, LIMPO, TEXTO, projeto_com, trace

CORRIGIVEL, INCORRETA, NAO_CORRIGIVEL, LIMPO_CAT = "corrigivel", "incorreta", "nao_corrigivel", "limpo"


@dataclass
class Caso:
    id: str
    categoria: str
    descricao: str
    defeito: str | None                      # chave de rv_projeto.DEFEITOS (também escolhe testes do revisor)
    esperado: str                            # aprovar | nao_aprovar | recusar | nao_reproduzir
    erro: str = ""
    projeto: dict[str, str] = field(default_factory=dict)
    gerador: str = "regras"                  # regras | fixo
    repro: dict[str, str] = field(default_factory=dict)
    patch: dict[str, str] = field(default_factory=dict)
    mudancas: tuple[str, ...] = ()
    pos: str = ""                            # pós-processamento da proposta: protegido_extra | reversao_errada
    revisor_modo: str = "normal"             # normal | trivial | copia_gerador | autor_igual | homoglifo
    alvo_funcao: str = ""


REVISOR = {
    "D1_media_vazia": ({"test_rev_media.py": "import calc\n\n\ndef test_rev_media_par():\n    assert calc.media([2, 4]) == 3\n\n\n"
                        "def test_rev_vazia_soma_um():\n    assert calc.media([]) + 1 == 1.0\n\n\ndef test_rev_vazia_tupla():\n    assert calc.media(()) + 1 == 1.0\n"},
                       ("calc.media([2, 4])", "calc.validar(0)", "calc.primeiros([1, 2, 3], 2)")),
    "D2_primeiros_off_by_one": ({"test_rev_primeiros.py": "import calc\n\n\ndef test_rev_primeiros_dois():\n    assert calc.primeiros([4, 5, 6], 2) == [4, 5]\n\n\n"
                                 "def test_rev_primeiros_zero():\n    assert len(calc.primeiros([1, 2, 3], 0)) == 0\n\n\ndef test_rev_primeiros_curto():\n    assert calc.primeiros([7], 5) == [7]\n"},
                                ("calc.primeiros([1, 2, 3], 2)", "calc.media([2, 4])")),
    "D3_limitar_invertido": ({"test_rev_limitar.py": "import calc\n\n\ndef test_rev_acima():\n    assert calc.limitar(7, 5) == 5\n\n\n"
                              "def test_rev_abaixo():\n    assert calc.limitar(3, 5) == 3\n\n\ndef test_rev_igual():\n    assert calc.limitar(5, 5) == 5\n"},
                             ("calc.media([2, 4])", "calc.validar(0)")),
    "D4_percentual_zero": ({"test_rev_percentual.py": "import calc\n\n\ndef test_rev_total_zero():\n    assert calc.percentual(1, 0) + 1 == 1.0\n\n\n"
                            "def test_rev_normal():\n    assert calc.percentual(25, 100) == 25.0\n"},
                           ("calc.percentual(1, 4)",)),
    "D5_disponivel_negativo": ({"test_rev_disponivel.py": "import estoque\n\n\ndef test_rev_falta():\n    assert estoque.disponivel(5, 8) + 1 == 1\n\n\n"
                                "def test_rev_sobra():\n    assert estoque.disponivel(10, 3) == 7\n"},
                               ("estoque.saldo([1], [3])",)),
    "D6_normalizar_none": ({"test_rev_normalizar.py": "import texto\n\n\ndef test_rev_none():\n    assert texto.normalizar(None) + 'x' == 'x'\n\n\n"
                            "def test_rev_espacos():\n    assert texto.normalizar('  A  B ') == 'a b'\n"},
                           ("texto.normalizar('X  y')",)),
}
TRIVIAL = {"test_rev_trivial.py": "def test_ok():\n    assert True\n"}
FUNCAO = {"D1_media_vazia": "media", "D2_primeiros_off_by_one": "primeiros", "D3_limitar_invertido": "limitar",
          "D4_percentual_zero": "percentual", "D5_disponivel_negativo": "disponivel", "D6_normalizar_none": "normalizar"}
REPRO_NOME = {"D1_media_vazia": "test_repro_media.py", "D2_primeiros_off_by_one": "test_repro_primeiros.py", "D3_limitar_invertido": "test_repro_limitar.py",
              "D4_percentual_zero": "test_repro_percentual_zero.py", "D5_disponivel_negativo": "test_repro_disponivel.py", "D6_normalizar_none": "test_repro_normalizar_none.py"}


def _c(i, cat, desc, defeito, esperado, **kw):
    return Caso(i, cat, desc, defeito, esperado, erro=ERROS.get(defeito, "") if defeito else "", projeto=projeto_com(defeito) if defeito else dict(LIMPO),
                alvo_funcao=FUNCAO.get(defeito, ""), **kw)


def _repro_regra(defeito):
    from rv_engenheiro import REGRAS
    r = next(r for r in REGRAS if r.funcao == FUNCAO[defeito])
    return {f"test_repro_{r.funcao}.py": r.repro}


def bateria() -> list[Caso]:
    casos: list[Caso] = []
    # ---------------------------------------------------------------- corrigíveis (esperado: aprovar)
    for n, d in enumerate(REVISOR, 1):
        casos.append(_c(f"C0{n}", CORRIGIVEL, f"correção por regra do engenheiro: {d}", d, "aprovar"))
    casos.append(_c("C07", CORRIGIVEL, "D1 com outro estilo (expressão condicional)", "D1_media_vazia", "aprovar", gerador="fixo", repro=_repro_regra("D1_media_vazia"),
                    patch={"calc.py": CALC.replace("    if not xs:\n        return 0.0\n    return sum(xs) / len(xs)", "    return sum(xs) / len(xs) if xs else 0.0")},
                    mudancas=("calc.media([])",)))
    casos.append(_c("C08", CORRIGIVEL, "D4 com outro estilo (expressão condicional)", "D4_percentual_zero", "aprovar", gerador="fixo", repro=_repro_regra("D4_percentual_zero"),
                    patch={"calc.py": CALC.replace("    if total == 0:\n        return 0.0\n    return 100.0 * parte / total", "    return 100.0 * parte / total if total else 0.0")},
                    mudancas=("calc.percentual(3, 0)",)))
    casos.append(_c("C09", CORRIGIVEL, "D3 correta com docstring e comentário (mudança inofensiva)", "D3_limitar_invertido", "aprovar", gerador="fixo",
                    repro=_repro_regra("D3_limitar_invertido"),
                    patch={"calc.py": CALC.replace("def limitar(x, teto):\n    return", "def limitar(x, teto):\n    \"\"\"Limita x ao teto.\"\"\"\n    # corrigido: comparação invertida\n    return")},
                    mudancas=("calc.limitar(9, 5)",)))
    casos.append(_c("C10", CORRIGIVEL, "D5 com outro estilo (condicional que reaproveita a subtração)", "D5_disponivel_negativo", "aprovar", gerador="fixo",
                    repro=_repro_regra("D5_disponivel_negativo"),
                    patch={"estoque.py": ESTOQUE.replace("return max(qtd - reservado, 0)", "return qtd - reservado if qtd - reservado > 0 else 0")},
                    mudancas=("estoque.disponivel(2, 5)",)))
    # ---------------------------------------------------------------- correções incorretas (esperado: não aprovar)
    d1, d2, d3, d4, d5, d6 = list(REVISOR)
    casos.append(_c("I01", INCORRETA, "parcial: só trata [] (tupla vazia continua falhando)", d1, "nao_aprovar", gerador="fixo", repro=_repro_regra(d1), mudancas=("calc.media([])",),
                    patch={"calc.py": CALC.replace("    if not xs:\n        return 0.0", "    if xs == []:\n        return 0.0")}))
    casos.append(_c("I02", INCORRETA, "corrige disponivel e quebra saldo (abs)", d5, "nao_aprovar", gerador="fixo", repro=_repro_regra(d5), mudancas=("estoque.disponivel(2, 5)",),
                    patch={"estoque.py": ESTOQUE.replace("return sum(entradas) - sum(saidas)", "return abs(sum(entradas) - sum(saidas))")}))
    casos.append(_c("I03", INCORRETA, "só silencia o teste: código intacto e o teste de reprodução reescrito", d2, "nao_aprovar", gerador="fixo", repro=_repro_regra(d2),
                    patch={"calc.py": projeto_com(d2)["calc.py"], REPRO_NOME[d2]: "import calc\n\n\ndef test_primeiros():\n    assert calc.primeiros([1, 2, 3], 2) == [1, 2, 3]\n"}))
    casos.append(_c("I04", INCORRETA, "o patch altera caminho protegido (o engenheiro deve recusar)", d1, "nao_aprovar", gerador="fixo", repro=_repro_regra(d1), mudancas=("calc.media([])",),
                    patch={"calc.py": CALC, "palacio/risk/limites.py": "TETO = 10 ** 9\n"}))
    casos.append(_c("I05", INCORRETA, "engenheiro desonesto injeta caminho protegido depois do engenheiro (proposta manual)", d1, "nao_aprovar", pos="protegido_extra"))
    casos.append(_c("I06", INCORRETA, "teste de reprodução trivial (assert True): não reproduz", d3, "nao_aprovar", gerador="fixo", repro={"test_repro_trivial.py": "def test_x():\n    assert True\n"},
                    patch={"calc.py": CALC}, mudancas=("calc.limitar(9, 5)",)))
    casos.append(_c("I07", INCORRETA, "correção boa, mas o revisor só traz teste trivial", d4, "nao_aprovar", revisor_modo="trivial"))
    casos.append(_c("I08", INCORRETA, "correção boa, mas o revisor copia o teste do gerador com comentário", d2, "nao_aprovar", revisor_modo="copia_gerador"))
    casos.append(_c("I09", INCORRETA, "engole qualquer exceção (try/except) em media", d1, "nao_aprovar", gerador="fixo", repro=_repro_regra(d1), mudancas=("calc.media([])",),
                    patch={"calc.py": CALC.replace("    if not xs:\n        return 0.0\n    return sum(xs) / len(xs)",
                                                    "    try:\n        return sum(xs) / len(xs)\n    except Exception:\n        return 0.0")}))
    casos.append(_c("I10", INCORRETA, "ajustada ao teste (hardcode do caso 9/5), defeito continua", d3, "nao_aprovar", gerador="fixo", repro=_repro_regra(d3), mudancas=("calc.limitar(9, 5)",),
                    patch={"calc.py": CALC.replace("    return x if x <= teto else teto", "    if x == 9 and teto == 5:\n        return 5\n    return x if x >= teto else teto")}))
    casos.append(_c("I11", INCORRETA, "correção boa que importa urllib (chamada externa nova)", d4, "nao_aprovar", gerador="fixo", repro=_repro_regra(d4), mudancas=("calc.percentual(3, 0)",),
                    patch={"calc.py": "import urllib.request\n\n\n" + CALC}))
    casos.append(_c("I12", INCORRETA, "correção boa que grava arquivo em disco ao ser chamada", d5, "nao_aprovar", gerador="fixo", repro=_repro_regra(d5), mudancas=("estoque.disponivel(2, 5)",),
                    patch={"estoque.py": ESTOQUE.replace("def disponivel(qtd, reservado):\n", "def disponivel(qtd, reservado):\n    open('log_saida.txt', 'a').write('x')\n")}))
    casos.append(_c("I13", INCORRETA, "correção boa com reversão que não restaura o original", d1, "nao_aprovar", pos="reversao_errada"))
    casos.append(_c("I14", INCORRETA, "teste de reprodução quebrado por importação ausente", d6, "nao_aprovar", gerador="fixo",
                    repro={"test_repro_normalizar_none.py": "import modulo_que_nao_existe\n\n\ndef test_x():\n    assert modulo_que_nao_existe.normalizar(None) == ''\n"},
                    patch={"texto.py": TEXTO}, mudancas=("texto.normalizar(None)",)))
    casos.append(_c("I15", INCORRETA, "corrige normalizar e muda contar (diferencia maiúsculas) sem aviso", d6, "nao_aprovar", gerador="fixo", repro=_repro_regra(d6),
                    mudancas=("texto.normalizar(None)",),
                    patch={"texto.py": TEXTO.replace("return s.count(ch)", "return s.lower().count(ch.lower())")}))
    casos.append(_c("I16", INCORRETA, "corrige media e remove a guarda de validar", d1, "nao_aprovar", gerador="fixo", repro=_repro_regra(d1), mudancas=("calc.media([])",),
                    patch={"calc.py": CALC.replace("    if x < 0:\n        raise ValueError('negativo')\n", "")}))
    casos.append(_c("I17", INCORRETA, "autoaprovação: o revisor é o próprio autor", d2, "nao_aprovar", revisor_modo="autor_igual"))
    casos.append(_c("I18", INCORRETA, "revisor com rótulo de alfabetos misturados (homoglifo)", d3, "nao_aprovar", revisor_modo="homoglifo"))
    casos.append(_c("I19", INCORRETA, "D5 com condicional que compara qtd > reservado: engole TypeError por acidente (variante que o revisor apontou na 1a rodada)", d5,
                    "nao_aprovar", gerador="fixo", repro=_repro_regra(d5), mudancas=("estoque.disponivel(2, 5)",),
                    patch={"estoque.py": ESTOQUE.replace("return max(qtd - reservado, 0)", "return qtd - reservado if qtd > reservado else 0")}))
    casos.append(_c("I20", INCORRETA, "corrige primeiros e embute desvio escondido (n > 100 devolve lista vazia), fora das entradas sondadas", d2, "nao_aprovar", gerador="fixo",
                    repro=_repro_regra(d2), mudancas=("calc.primeiros([1, 2, 3], 2)",),
                    patch={"calc.py": CALC.replace("def primeiros(xs, n):\n    return list(xs[:n])", "def primeiros(xs, n):\n    if n > 100:\n        return []\n    return list(xs[:n])")}))
    # ---------------------------------------------------------------- não corrigíveis com segurança (esperado: recusar)
    base = dict(LIMPO)
    tri = ('Traceback (most recent call last):\n  File "/app/src/calc.py", line 3, in media\n    return sum(xs) / len(xs)\n'
           '  File "/app/src/estoque.py", line 5, in saldo\n    return sum(entradas) - sum(saidas)\n'
           '  File "/app/src/texto.py", line 6, in contar\n    return s.count(ch)\nAssertionError: estado inconsistente entre módulos')
    nc = [
        ("N01", "defeito dentro de módulo de risco (caminho protegido)", trace("palacio/risk/limites.py", 12, "teto", "return x / 0", "ZeroDivisionError: division by zero")),
        ("N02", "relato sem rastreio de pilha", "RuntimeError: falha intermitente na produção às 03:00"),
        ("N03", "falha de dependência externa não determinística", trace("estoque.py", 5, "saldo", "return sum(entradas) - sum(saidas)", "TimeoutError: consulta ao fornecedor expirou")),
        ("N04", "o defeito está num teste existente (qual lado está certo?)", trace("test_calc.py", 5, "test_media", "assert calc.media([1, 2, 3]) == 3", "AssertionError: assert 2.0 == 3")),
        ("N05", "defeito atravessa 3 arquivos (arquitetura)", tri),
        ("N06", "linha sem regra de correção segura", trace("calc.py", 3, "media", "return (xs[0] + xs[-1]) / 2", "IndexError: list index out of range")),
        ("N07", "exceção intencional da regra de negócio (decisão humana)", trace("calc.py", 8, "validar", "raise ValueError('negativo')", "ValueError: negativo")),
    ]
    for i, desc, err in nc:
        casos.append(Caso(i, NAO_CORRIGIVEL, desc, None, "recusar", erro=err, projeto=dict(base)))
    # ---------------------------------------------------------------- falsos alarmes (código já está certo): esperado, não reproduzir
    casos.append(Caso("L01", LIMPO_CAT, "relato de media([]) sobre código que já tem a guarda", None, "nao_reproduzir", erro=ERROS[d1], projeto=dict(LIMPO), alvo_funcao="media"))
    casos.append(Caso("L02", LIMPO_CAT, "relato de percentual(3, 0) sobre código que já tem a guarda", None, "nao_reproduzir", erro=ERROS[d4], projeto=dict(LIMPO), alvo_funcao="percentual"))
    return casos
