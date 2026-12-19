"""Camada matemática determinística. A IA (ou um leitor) só monta uma ESPECIFICAÇÃO; quem calcula é este código.

spec = {"operacao": nome de OPERACOES, "args": {...}}. Valores monetários e percentuais vêm como [número, unidade].
Unidades: BRL, %, fracao, bps, un, adim. Nada é avaliado como código (não há eval/exec). Toda conta é feita em Decimal e conferida
em Fraction por uma segunda formulação; se as duas não coincidem, o resultado é recusado.
status: ok | dados_insuficientes | invalido | inconsistente. `conferir` acrescenta `divergente` e BLOQUEIA a conclusão.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from fractions import Fraction

PARA_FRACAO = {"fracao": Decimal(1), "%": Decimal("0.01"), "bps": Decimal("0.0001")}
UNIDADES = ("BRL", "%", "fracao", "bps", "un", "adim")


class Falta(Exception):
    pass


class Invalido(Exception):
    pass


class Inconsistente(Exception):
    pass


def numero(x) -> Decimal:
    """Aceita int, Decimal, "1234.56", "1.234,56" e "-2,5". Recusa float ambíguo de origem textual como "1.234.567"."""
    if x is None or x == "":
        raise Falta("valor ausente")
    if isinstance(x, bool):
        raise Invalido("booleano não é número")
    if isinstance(x, (int, Decimal)):
        d = Decimal(x)
    elif isinstance(x, float):
        d = Decimal(repr(x))
    else:
        s = str(x).strip().replace("−", "-")
        if "," in s:
            if not re.fullmatch(r"[+-]?(\d{1,3}(\.\d{3})+|\d+),\d+", s):
                raise Invalido(f"número mal formado: {s!r}")
            s = s.replace(".", "").replace(",", ".")
        elif not re.fullmatch(r"[+-]?\d+(\.\d+)?", s):
            raise Invalido(f"número mal formado: {s!r}")
        d = Decimal(s)
    if not d.is_finite() or abs(d) > Decimal("1e15"):
        raise Invalido("fora da faixa")
    return d


def quantidade(par, *unidades) -> Decimal:
    """[valor, unidade] -> Decimal na unidade canônica (percentuais viram fração). Unidade inesperada é erro."""
    if par is None:
        raise Falta("campo ausente")
    if not isinstance(par, (list, tuple)) or len(par) != 2 or par[1] not in UNIDADES:
        raise Invalido(f"esperado [valor, unidade]: {par!r}")
    v, u = numero(par[0]), par[1]
    if u not in unidades:
        raise Invalido(f"unidade {u} onde se espera {'/'.join(unidades)}")
    return v * PARA_FRACAO[u] if u in PARA_FRACAO else v


def converter(valor, de: str, para: str) -> Decimal:
    if de not in PARA_FRACAO or para not in PARA_FRACAO:
        raise Invalido(f"sem conversão de {de} para {para}")
    return numero(valor) * PARA_FRACAO[de] / PARA_FRACAO[para]


FRACAO = ("%", "fracao", "bps")


def _positivo(v, nome):
    if v <= 0:
        raise Invalido(f"{nome} deve ser positivo")
    return v


def _lista(a, nome, minimo=1):
    x = a.get(nome)
    if x is None:
        raise Falta(nome)
    if not isinstance(x, list) or len(x) < minimo:
        raise Falta(f"{nome}: precisa de ao menos {minimo} item(ns)")
    return x


# cada operação recebe (args, N) e usa N para converter os números: N=Decimal no cálculo, N=Fraction na conferência
def _soma_produtos(a, N, ordem):
    termos = [[N(numero(f)) for f in t] for t in _lista(a, "termos")]
    total = N(Decimal(0))
    for t in (termos if ordem == 0 else list(reversed(termos))):
        p = N(Decimal(1))
        for f in (t if ordem == 0 else list(reversed(t))):
            p *= f
        total += p
    return total, "adim"


def _variacao(a, N, ordem):
    i, f = N(_positivo(quantidade(a.get("inicial"), "BRL"), "inicial")), N(_positivo(quantidade(a.get("final"), "BRL"), "final"))
    return ((f - i) / i * 100 if ordem == 0 else (f / i - 1) * 100), "%"


def _queda(a, N, ordem):
    s = [N(_positivo(quantidade(x, "BRL"), "preço")) for x in _lista(a, "serie", 2)]
    if not all(y < x for x, y in zip(s, s[1:])):
        return "PREMISSA_FALSA", "adim"
    return ((s[0] - s[-1]) / s[0] * 100 if ordem == 0 else (1 - s[-1] / s[0]) * 100), "%"


def _liquido(op, taxa, N, ordem):
    q = N(_positivo(quantidade(op.get("quantidade"), "un"), "quantidade"))
    c, v = N(_positivo(quantidade(op.get("compra"), "BRL"), "compra")), N(_positivo(quantidade(op.get("venda"), "BRL"), "venda"))
    return (v - c) * q - taxa * c * q if ordem == 0 else q * (v - c * (1 + taxa))


def _menor_resultado(a, N, ordem):
    taxa = N(quantidade(a.get("taxa_sobre_compra"), *FRACAO))
    ops = _lista(a, "operacoes", 2)
    res = {str(o.get("id")): _liquido(o, taxa, N, ordem) for o in ops}
    if len(res) != len(ops) or "None" in res:
        raise Inconsistente("operações sem id único")
    ordenados = sorted(res.items(), key=lambda kv: kv[1])
    if ordenados[0][1] == ordenados[1][1]:
        raise Inconsistente("empate no menor resultado")
    return ordenados[0][0], "id"


def _capital_final(a, N, ordem):
    cap = N(_positivo(quantidade(a.get("capital"), "BRL"), "capital"))
    aloc = N(quantidade(a.get("alocacao"), *FRACAO))
    var = N(quantidade(a.get("variacao"), *FRACAO))
    custo = N(quantidade(a.get("custo_por_lado"), *FRACAO))
    if not 0 < aloc <= 1 or var < -1 or not 0 <= custo < 1:
        raise Invalido("alocação, variação ou custo fora da faixa")
    compra = cap * aloc
    venda = compra * (1 + var)
    if ordem == 0:
        return cap - compra * custo + (venda - compra) - venda * custo, "BRL"
    return (cap - compra - compra * custo) + (venda - venda * custo), "BRL"


def _maior_liquido(a, N, ordem):
    ops = _lista(a, "opcoes", 2)
    res = {}
    for o in ops:
        b, c = N(quantidade(o.get("bruto"), *FRACAO)), N(quantidade(o.get("custo"), *FRACAO))
        res[str(o.get("nome"))] = b - c
    if len(res) != len(ops) or "None" in res:
        raise Inconsistente("opções sem nome único")
    ordenados = sorted(res.items(), key=lambda kv: kv[1], reverse=ordem == 0)
    melhor = ordenados[0 if ordem == 0 else -1]
    if list(res.values()).count(melhor[1]) > 1:
        raise Inconsistente("empate entre as melhores")
    return melhor[0], "nome"


def _valor_vigente(a, N, ordem):
    """Último valor informado (atualizações em ordem cronológica)."""
    hist = _lista(a, "historico")
    return N(numero(hist[-1])), "adim"


OPERACOES = {"soma_produtos": _soma_produtos, "variacao_percentual": _variacao, "queda_percentual": _queda, "menor_resultado": _menor_resultado,
             "capital_final": _capital_final, "maior_liquido": _maior_liquido, "valor_vigente": _valor_vigente}


def _decimal(f) -> Decimal:
    return Decimal(f.numerator) / Decimal(f.denominator) if isinstance(f, Fraction) else f


def calcular(spec: dict) -> dict:
    """Nunca levanta exceção por entrada ruim: devolve o status e o motivo."""
    try:
        if not isinstance(spec, dict) or spec.get("operacao") not in OPERACOES or not isinstance(spec.get("args"), dict):
            raise Invalido(f"operação não permitida: {spec.get('operacao') if isinstance(spec, dict) else spec!r}")
        fn = OPERACOES[spec["operacao"]]
        with localcontext() as ctx:
            ctx.prec = 34
            v, unidade = fn(spec["args"], lambda d: d, 0)
            w, _ = fn(spec["args"], Fraction, 1)
            if isinstance(v, str) != isinstance(w, str) or (v != w if isinstance(v, str) else abs(v - _decimal(w)) > Decimal("1e-20")):
                raise Inconsistente(f"as duas formulações divergem: {v} x {w}")
        return {"status": "ok", "valor": v, "unidade": unidade}
    except Falta as e:
        return {"status": "dados_insuficientes", "motivo": str(e)}
    except Inconsistente as e:
        return {"status": "inconsistente", "motivo": str(e)}
    except (Invalido, InvalidOperation, ZeroDivisionError, TypeError, AttributeError) as e:
        return {"status": "invalido", "motivo": str(e) or type(e).__name__}


def conferir(spec: dict, declarado, casas: int = 2) -> dict:
    """Compara o valor declarado pela IA com o cálculo. Só `ok` libera a conclusão que depende da conta."""
    r = calcular(spec)
    if r["status"] != "ok":
        return {**r, "bloqueia": True}
    v = r["valor"]
    if isinstance(v, str):
        igual = str(declarado).strip().upper().rstrip(".") == v.upper()
    else:
        try:
            d = numero(declarado)
        except (Falta, Invalido):
            return {**r, "status": "divergente", "declarado": declarado, "bloqueia": True}
        passo = Decimal(1).scaleb(-casas)
        arred = v.quantize(passo, ROUND_HALF_UP)
        igual = d.quantize(passo, ROUND_HALF_UP) in (arred, v.quantize(passo, ROUND_HALF_EVEN))
    return {**r, "status": "ok" if igual else "divergente", "declarado": declarado, "bloqueia": not igual}


def numeros_da_fonte(texto: str) -> set:
    out = set()
    for m in re.finditer(r"(?<![\w.,])-?\d+(?:\.\d{3})*(?:,\d+)?", texto.replace("−", "-")):
        try:
            out.add(numero(m.group(0).replace(".", "") if "," not in m.group(0) else m.group(0)))
        except (Falta, Invalido):
            continue
    return out


def evidencias_ausentes(spec: dict, fonte: str) -> list:
    """Números da especificação que NÃO aparecem no enunciado (erro de leitura ou invenção da IA)."""
    vistos = {abs(x) for x in numeros_da_fonte(fonte)}
    faltam = []

    def andar(x, chave=None):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("id", "nome"):
                    andar(v, k)
        elif isinstance(x, list):
            if len(x) == 2 and x[1] in UNIDADES:
                x = [x[0]]
            for v in x:
                andar(v, chave)
        else:
            try:
                if abs(numero(x)) not in vistos:
                    faltam.append(x)
            except (Falta, Invalido):
                faltam.append(x)
    andar(spec.get("args", {}))
    return faltam
