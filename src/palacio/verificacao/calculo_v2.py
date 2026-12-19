"""Calculadora v2: a IA descreve o problema (dados + passos com operações permitidas); o Python calcula.

Não altera a calculadora congelada da 24-U (usada no teste prospectivo); só reaproveita seus conversores.
spec = {"dados": [{"nome", "valor", "unidade"}], "passos": [{"nome", "op", "args": [nomes]}], "resultado": nome, "casas": 2, "faltam": []}
Os passos só referem NOMES (nunca números soltos): todo número usado precisa estar em `dados` e, portanto, pode ser conferido no enunciado.
Nada é executado como código. Cada conta é feita em Decimal e repetida em Fraction.

Limite: isto confere números, unidades e contas. NÃO detecta a escolha errada da operação.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from fractions import Fraction

from palacio.verificacao.calculadora import Falta, Inconsistente, Invalido, numero

UNIDADES = {"BRL": "BRL", "un": "un", "adim": "adim", "%": "fracao", "bps": "fracao", "fracao": "fracao"}
ESCALA = {"%": Decimal("0.01"), "bps": Decimal("0.0001")}
MAX_ITENS = 40
_NOME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,39}")


def _mesmo_tipo(tipos, op):
    if len(set(tipos)) != 1:
        raise Invalido(f"{op}: unidades incompatíveis ({', '.join(tipos)})")
    return tipos[0]


def _produto(a: str, b: str) -> str:
    if a == "adim":
        return b
    if b == "adim":
        return a
    if a == "fracao":
        return b
    if b == "fracao":
        return a
    if {a, b} == {"BRL", "un"}:
        return "BRL"
    raise Invalido(f"multiplicação sem sentido: {a} × {b}")


def _quociente(a: str, b: str) -> str:
    if a == b:
        return "adim"
    if b in ("adim", "fracao"):
        return a
    if a == "BRL" and b == "un":
        return "BRL"
    raise Invalido(f"divisão sem sentido: {a} ÷ {b}")


def _aplicar(op: str, v: list, t: list, nomes: list):
    """Devolve (valor, tipo)."""
    aridade = {"subtracao": 2, "divisao": 2, "percentual_de": 2, "acrescer": 2, "descontar": 2, "variacao_percentual": 2}
    if op in aridade and len(v) != aridade[op]:
        raise Invalido(f"{op}: esperados {aridade[op]} argumentos")
    if not v:
        raise Falta(f"{op}: sem argumentos")
    if op == "soma":
        return sum(v[1:], v[0]), _mesmo_tipo(t, op)
    if op == "subtracao":
        return v[0] - v[1], _mesmo_tipo(t, op)
    if op == "multiplicacao":
        r, tipo = v[0], t[0]
        for x, u in zip(v[1:], t[1:]):
            r, tipo = r * x, _produto(tipo, u)
        return r, tipo
    if op == "divisao":
        if v[1] == 0:
            raise Invalido("divisão por zero")
        return v[0] / v[1], _quociente(t[0], t[1])
    if op in ("percentual_de", "acrescer", "descontar"):
        ip, ix = (0, 1) if op == "percentual_de" else (1, 0)
        if t[ip] != "fracao":
            raise Invalido(f"{op}: o percentual precisa estar em %, bps ou fração")
        if op == "percentual_de":
            return v[ix] * v[ip], t[ix]
        return (v[ix] * (1 + v[ip]) if op == "acrescer" else v[ix] * (1 - v[ip])), t[ix]
    if op == "variacao_percentual":
        _mesmo_tipo(t, op)
        if v[0] == 0:
            raise Invalido("variação sobre zero")
        return (v[1] - v[0]) / v[0], "fracao"
    if op in ("minimo", "maximo", "rotulo_menor", "rotulo_maior"):
        _mesmo_tipo(t, op)
        alvo = min(v) if op in ("minimo", "rotulo_menor") else max(v)
        if op in ("minimo", "maximo"):
            return alvo, t[0]
        if v.count(alvo) > 1:
            raise Inconsistente(f"{op}: empate")
        return nomes[v.index(alvo)], "rotulo"
    if op == "exigir_decrescente":
        _mesmo_tipo(t, op)
        return ("OK" if all(b < a for a, b in zip(v, v[1:])) else "PREMISSA_FALSA"), "rotulo"
    raise Invalido(f"operação não permitida: {op}")


def _rodar(spec: dict, N) -> tuple:
    dados, passos = spec.get("dados"), spec.get("passos")
    if not isinstance(dados, list) or not isinstance(passos, list) or len(dados) > MAX_ITENS or len(passos) > MAX_ITENS:
        raise Invalido("'dados' e 'passos' precisam ser listas pequenas")
    if spec.get("faltam"):
        raise Falta("; ".join(map(str, spec["faltam"]))[:200])
    env: dict = {}
    for d in dados:
        nome, un = str(d.get("nome", "")), d.get("unidade")
        if not _NOME.fullmatch(nome) or un not in UNIDADES:
            raise Invalido(f"dado mal formado: {nome!r} ({un})")
        v = numero(d.get("valor")) * ESCALA.get(un, Decimal(1))
        if nome in env and env[nome] != (N(v), UNIDADES[un]):
            raise Inconsistente(f"dois valores diferentes para '{nome}'")
        env[nome] = (N(v), UNIDADES[un])
    bloqueio = None
    for p in passos:
        nome, args = str(p.get("nome", "")), p.get("args")
        if not _NOME.fullmatch(nome) or nome in env or not isinstance(args, list) or len(args) > MAX_ITENS:
            raise Invalido(f"passo mal formado ou nome repetido: {nome!r}")
        faltando = [a for a in args if a not in env]
        if faltando:
            raise Falta(f"sem valor para {faltando}")
        if any(env[a][1] == "rotulo" for a in args):
            raise Invalido("rótulo não entra em conta")
        v, t = _aplicar(p.get("op"), [env[a][0] for a in args], [env[a][1] for a in args], args)
        if v == "PREMISSA_FALSA":
            bloqueio = v
        env[nome] = (v, t)
    if bloqueio:
        return bloqueio, "rotulo"
    if spec.get("resultado") not in env:
        raise Falta("resultado não definido")
    return env[spec["resultado"]]


def _dec(f):
    return Decimal(f.numerator) / Decimal(f.denominator) if isinstance(f, Fraction) else f


def calcular(spec) -> dict:
    """Nunca levanta exceção por entrada ruim."""
    try:
        if not isinstance(spec, dict):
            raise Invalido("especificação ausente")
        casas = spec.get("casas", 2)
        if not isinstance(casas, int) or isinstance(casas, bool) or not 0 <= casas <= 8:
            raise Invalido("casas fora de 0..8")
        with localcontext() as ctx:
            ctx.prec = 34
            v, tipo = _rodar(spec, lambda d: d)
            w, _ = _rodar(spec, Fraction)
            if isinstance(v, str):
                if v != w:
                    raise Inconsistente("as duas formulações divergem")
                return {"status": "ok", "valor": v, "unidade": "rotulo"}
            if abs(v - _dec(w)) > Decimal("1e-18"):
                raise Inconsistente("as duas formulações divergem")
            if tipo == "fracao":
                v, tipo = v * 100, "%"
            modo = ROUND_HALF_EVEN if spec.get("arredondamento") == "par" else ROUND_HALF_UP
            return {"status": "ok", "valor": v.quantize(Decimal(1).scaleb(-casas), modo), "exato": str(v), "unidade": tipo}
    except Falta as e:
        return {"status": "dados_insuficientes", "motivo": str(e)}
    except Inconsistente as e:
        return {"status": "inconsistente", "motivo": str(e)}
    except (Invalido, InvalidOperation, ZeroDivisionError, OverflowError, TypeError, AttributeError, KeyError) as e:
        return {"status": "invalido", "motivo": str(e) or type(e).__name__}


def conferir_fonte(spec: dict, enunciado: str) -> list[str]:
    """Problemas de leitura: número que não está no enunciado, ou unidade diferente da escrita."""
    texto = enunciado.replace("−", "-")
    achados: dict[Decimal, set] = {}
    for m in re.finditer(r"(R\$\s*)?(?<![\w.,])(-?\d+(?:\.\d{3})*(?:,\d+)?|-?\d+\.\d+)\s*(%|bps)?", texto):
        bruto = m.group(2)
        try:
            v = numero(bruto if "," in bruto or re.fullmatch(r"-?\d+\.\d{1,2}", bruto) else bruto.replace(".", ""))
        except (Falta, Invalido):
            continue
        achados.setdefault(abs(v), set()).add("BRL" if m.group(1) else m.group(3) or "")
    problemas = []
    for d in (spec or {}).get("dados", []) if isinstance(spec, dict) else []:
        try:
            v, un = abs(numero(d.get("valor"))), d.get("unidade")
        except (Falta, Invalido, AttributeError):
            problemas.append(f"valor ilegível: {d!r}"[:120]); continue
        if v not in achados:
            problemas.append(f"'{d.get('nome')}': o número {d.get('valor')} não está no enunciado")
        elif un in ("%", "bps", "BRL") and un not in achados[v]:
            problemas.append(f"'{d.get('nome')}': unidade {un} não é a escrita no enunciado")
        elif un in ("un", "adim") and achados[v] <= {"%", "bps", "BRL"}:
            problemas.append(f"'{d.get('nome')}': o enunciado escreve esse número em {'/'.join(sorted(achados[v]))}")
    return problemas
