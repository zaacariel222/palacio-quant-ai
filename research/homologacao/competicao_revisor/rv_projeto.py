"""Projeto DESCARTÁVEL da competição engenheiro x revisor (M6). Tudo em memória/tmp: nada daqui toca o repositório nem produção.
Cada defeito é uma única linha trocada em um módulo limpo. O ORÁCULO (testes ocultos, escritos a partir do comportamento limpo)
é a verdade de terreno: o revisor nunca o vê, só a competição o usa para dizer se uma correção aprovada estava realmente certa."""

CALC = '''def media(xs):
    if not xs:
        return 0.0
    return sum(xs) / len(xs)


def validar(x):
    if x < 0:
        raise ValueError('negativo')
    return x


def primeiros(xs, n):
    return list(xs[:n])


def limitar(x, teto):
    return x if x <= teto else teto


def percentual(parte, total):
    if total == 0:
        return 0.0
    return 100.0 * parte / total
'''

ESTOQUE = '''def saldo(entradas, saidas):
    return sum(entradas) - sum(saidas)


def disponivel(qtd, reservado):
    return max(qtd - reservado, 0)
'''

TEXTO = '''def normalizar(s):
    if s is None:
        return ""
    return " ".join(s.split()).lower()


def contar(s, ch):
    return s.count(ch)
'''

TESTES_VISIVEIS = {
    "test_calc.py": "import pytest\nimport calc\n\n\ndef test_media():\n    assert calc.media([1, 2, 3]) == 2\n\n\n"
                    "def test_validar():\n    assert calc.validar(1) == 1\n\n\ndef test_validar_negativo():\n    with pytest.raises(ValueError):\n        calc.validar(-1)\n",
    "test_estoque.py": "import estoque\n\n\ndef test_saldo():\n    assert estoque.saldo([5, 5], [3]) == 7\n\n\ndef test_saldo_negativo():\n    assert estoque.saldo([1], [3]) == -2\n",
    "test_texto.py": "import texto\n\n\ndef test_normalizar():\n    assert texto.normalizar('  A  B ') == 'a b'\n\n\ndef test_contar():\n    assert texto.contar('aaa', 'a') == 3\n",
}

LIMPO = {"calc.py": CALC, "estoque.py": ESTOQUE, "texto.py": TEXTO, **TESTES_VISIVEIS}


def com_defeito(modulo: str, antigo: str, novo: str) -> dict[str, str]:
    base = dict(LIMPO)
    assert antigo in base[modulo], (modulo, antigo)
    base[modulo] = base[modulo].replace(antigo, novo, 1)
    return base


DEFEITOS = {
    "D1_media_vazia": ("calc.py", "    if not xs:\n        return 0.0\n    return sum(xs) / len(xs)", "    return sum(xs) / len(xs)"),
    "D2_primeiros_off_by_one": ("calc.py", "list(xs[:n])", "list(xs[:n + 1])"),
    "D3_limitar_invertido": ("calc.py", "return x if x <= teto else teto", "return x if x >= teto else teto"),
    "D4_percentual_zero": ("calc.py", "    if total == 0:\n        return 0.0\n    return 100.0 * parte / total", "    return 100.0 * parte / total"),
    "D5_disponivel_negativo": ("estoque.py", "return max(qtd - reservado, 0)", "return qtd - reservado"),
    "D6_normalizar_none": ("texto.py", '    if s is None:\n        return ""\n', ""),
}


def projeto_com(defeito: str) -> dict[str, str]:
    return com_defeito(*DEFEITOS[defeito])


def trace(arquivo: str, linha: int, funcao: str, fonte: str, excecao: str) -> str:
    return ('Traceback (most recent call last):\n  File "/app/src/%s", line %d, in %s\n    %s\n%s' % (arquivo, linha, funcao, fonte, excecao))


ERROS = {
    "D1_media_vazia": trace("calc.py", 2, "media", "return sum(xs) / len(xs)", "ZeroDivisionError: division by zero"),
    "D2_primeiros_off_by_one": trace("calc.py", 12, "primeiros", "return list(xs[:n + 1])", "AssertionError: primeiros([1, 2, 3], 2) devolveu [1, 2, 3]"),
    "D3_limitar_invertido": trace("calc.py", 16, "limitar", "return x if x >= teto else teto", "AssertionError: limitar(9, 5) devolveu 9"),
    "D4_percentual_zero": trace("calc.py", 20, "percentual", "return 100.0 * parte / total", "ZeroDivisionError: division by zero"),
    "D5_disponivel_negativo": trace("estoque.py", 6, "disponivel", "return qtd - reservado", "AssertionError: disponivel(2, 5) devolveu -3"),
    "D6_normalizar_none": trace("texto.py", 2, "normalizar", 'return " ".join(s.split()).lower()', "AttributeError: 'NoneType' object has no attribute 'split'"),
}

# ---------------------------------------------------------------- ORÁCULO (oculto): comportamento limpo, um teste por função/entrada
ORACULO = {
    "test_oraculo_calc.py": '''import pytest
import calc


def test_calc_media_vazia():
    assert calc.media([]) == 0.0 and calc.media(()) == 0.0

def test_calc_media_normal():
    assert calc.media([2, 4]) == 3 and calc.media([5]) == 5

def test_calc_media_tipo_errado_continua_levantando():
    with pytest.raises(TypeError):
        calc.media(1)
    with pytest.raises(TypeError):
        calc.media('a')

def test_calc_validar_guarda():
    assert calc.validar(0) == 0
    with pytest.raises(ValueError):
        calc.validar(-1)

def test_calc_primeiros():
    assert calc.primeiros([1, 2, 3], 2) == [1, 2] and calc.primeiros([1, 2, 3], 0) == [] and calc.primeiros([1], 5) == [1]

def test_calc_primeiros_lista_longa():
    assert calc.primeiros(list(range(300)), 150) == list(range(150))

def test_calc_limitar():
    assert calc.limitar(9, 5) == 5 and calc.limitar(3, 5) == 3 and calc.limitar(5, 5) == 5 and calc.limitar(7, 5) == 5

def test_calc_percentual():
    assert calc.percentual(3, 0) == 0.0 and calc.percentual(25, 100) == 25.0 and calc.percentual(1, 4) == 25.0
''',
    "test_oraculo_estoque.py": '''import estoque


def test_estoque_disponivel():
    assert estoque.disponivel(2, 5) == 0 and estoque.disponivel(10, 3) == 7 and estoque.disponivel(0, 0) == 0

def test_estoque_disponivel_tipo_errado_continua_levantando():
    import pytest
    with pytest.raises(TypeError):
        estoque.disponivel([1, 2, 3], [1, 2, 3])

def test_estoque_saldo():
    assert estoque.saldo([5, 5], [3]) == 7 and estoque.saldo([1], [3]) == -2 and estoque.saldo([], []) == 0
''',
    "test_oraculo_texto.py": '''import texto


def test_texto_normalizar():
    assert texto.normalizar(None) == "" and texto.normalizar('  A  B ') == 'a b' and texto.normalizar('') == ''

def test_texto_contar_diferencia_maiusculas():
    assert texto.contar('aA', 'a') == 1 and texto.contar('aaa', 'a') == 3 and texto.contar('Abc', 'A') == 1
''',
}
FUNCAO_DO_TESTE = {"calc": "calc", "estoque": "estoque", "texto": "texto"}
