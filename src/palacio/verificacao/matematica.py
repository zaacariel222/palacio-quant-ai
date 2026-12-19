"""Verificador matemático: confere igualdades escritas em texto livre ("A × B = C = D"). Sem eval(), sem rede, com Decimal.

Princípio: só acusa o que consegue calcular. Trecho que não é uma expressão legível vira "não verificável", nunca erro.
"""
from __future__ import annotations

import ast
import itertools
import re
from decimal import Decimal, DivisionByZero, InvalidOperation

_NUM = r"\d+(?:[.,]\d+)*"
_TRECHO = re.compile(rf"(?:{_NUM}|[-+*/()%=≈ \t])+")
_MILHAR = re.compile(r"^[1-9]\d{0,2}(?:\.\d{3})+$")


def normalizar(texto: str) -> str:
    t = texto.replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    t = re.sub(r"R\$\s?", "", t)
    t = re.sub(r"(?<=\d)\s+x\s+(?=\d)", " * ", t)
    t = re.sub(r"%\s*de\s+(?=[\d(])", "% * ", t)
    return re.sub(r"[.,;:](?=\s|$)", " | ", t)                       # pontuação de frase separa trechos


def leituras(num: str) -> list[tuple[Decimal, int]]:
    """Valores possíveis de um número escrito (pt-BR ou en) com as casas decimais. "1.234" é ambíguo: devolve as duas leituras."""
    if "," in num:
        if num.count(",") > 1:
            return []
        inteiro, frac = num.replace(".", "").split(",")
        return [(Decimal(f"{inteiro}.{frac}"), len(frac))]
    if _MILHAR.match(num):
        out = [(Decimal(num.replace(".", "")), 0)]
        if num.count(".") == 1:
            out.append((Decimal(num), 3))
        return out
    if num.count(".") > 1:
        return []
    return [(Decimal(num), len(num.split(".")[1]) if "." in num else 0)]


def _calc(no):
    if isinstance(no, ast.Expression):
        return _calc(no.body)
    if isinstance(no, ast.Name):
        raise ValueError
    if isinstance(no, ast.Constant):
        return Decimal(str(no.value))
    if isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.UAdd, ast.USub)):
        v = _calc(no.operand)
        return -v if isinstance(no.op, ast.USub) else v
    if isinstance(no, ast.BinOp):
        a, b = _calc(no.left), _calc(no.right)
        if isinstance(no.op, ast.Add):
            return a + b
        if isinstance(no.op, ast.Sub):
            return a - b
        if isinstance(no.op, ast.Mult):
            return a * b
        if isinstance(no.op, ast.Div):
            return a / b
    raise ValueError("expressão não permitida")


def avaliar(expr: str) -> list[dict]:
    """Todas as leituras de uma expressão: [{valor, casas, literal, percentual}]. Lista vazia = não verificável."""
    expr = expr.strip()
    if not expr or len(expr) > 300:
        return []
    nums = re.findall(_NUM, expr)
    opcoes = [leituras(n) for n in nums]
    if not nums or any(not o for o in opcoes) or len(list(itertools.product(*opcoes))) > 16:
        return []
    literal = bool(re.fullmatch(rf"[-+ ]*{_NUM}\s*%?", expr))
    out = []
    for combo in itertools.product(*opcoes):
        it = iter(combo)
        py = re.sub(_NUM, lambda _: format(next(it)[0], "f"), expr)
        py = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", py)
        if "%" in py or "**" in py or "//" in py:
            return []
        try:
            valor = _calc(ast.parse(py, mode="eval"))
        except (SyntaxError, ValueError, InvalidOperation, DivisionByZero, ZeroDivisionError, RecursionError):
            return []
        casas = combo[0][1] + (2 if expr.endswith("%") else 0) if literal else None
        out.append({"valor": valor, "casas": casas, "literal": literal, "percentual": literal and expr.endswith("%")})
    return out


def _comparar(a: dict, b: dict) -> tuple[str, Decimal]:
    """Compara dois lados de uma igualdade. ok | arredondamento | erro, e a diferença absoluta."""
    pares = [(a["valor"], b["valor"])]
    if a["percentual"]:                                             # "(x-y)/y * 100 = -44,25%": o % pode ser só o rótulo
        pares.append((a["valor"] * 100, b["valor"]))
    if b["percentual"]:
        pares.append((a["valor"], b["valor"] * 100))
    casas = [x["casas"] for x in (a, b) if x["casas"] is not None]
    unidade = Decimal(1).scaleb(-min(casas)) if casas else Decimal("0.000001")
    x, y = min(pares, key=lambda p: abs(p[0] - p[1]))
    dif = abs(x - y)
    if dif <= unidade * Decimal("0.5000001") + Decimal("1e-9"):
        return "ok", dif
    # só há "arredondamento" se a conta não for exata nas casas mostradas: 2 + 2 = 5 é erro, 10 / 3 = 3,34 é arredondamento
    exata = any(lado["casas"] is None and lado["valor"] == lado["valor"].quantize(unidade) for lado in (a, b))
    return ("arredondamento" if casas and not exata and dif <= unidade * Decimal("1.0000001") else "erro"), dif


def _tipo(expr: str) -> str:
    if "%" in expr:
        return "percentual"
    if "*" in expr or "/" in expr:
        return "produto/divisão"
    return "soma/subtração"


def verificar_texto(texto: str) -> dict:
    """Confere todas as cadeias de igualdade do texto."""
    achados, verificadas, nao_verificaveis = [], 0, 0
    for m in _TRECHO.finditer(normalizar(texto or "")):
        trecho = m.group(0).strip()
        if not re.search(r"[=≈]", trecho):
            continue
        lados = [s.strip() for s in re.split(r"[=≈]", trecho)]
        for esq, dir_ in zip(lados, lados[1:]):
            ea, eb = avaliar(esq), avaliar(dir_)
            if not ea or not eb or (ea[0]["literal"] and eb[0]["literal"]):
                nao_verificaveis += 1
                continue
            verificadas += 1
            resultados = [_comparar(a, b) for a in ea for b in eb]
            status, dif = min(resultados, key=lambda r: ({"ok": 0, "arredondamento": 1, "erro": 2}[r[0]], r[1]))
            if status != "ok":
                conta, dito = (esq, dir_) if not ea[0]["literal"] else (dir_, esq)
                achados.append({"status": status, "tipo": _tipo(conta + dito), "expressao": conta, "escrito": dito,
                                "calculado": str((ea if conta == esq else eb)[0]["valor"].quantize(Decimal("0.000001")).normalize()), "diferenca": str(dif.normalize())})
    return {"verificadas": verificadas, "nao_verificaveis": nao_verificaveis, "divergencias": achados}
