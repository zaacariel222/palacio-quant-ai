"""Métricas reproduzíveis: acerto com intervalo de Wilson, Brier e ECE (calibração), McNemar exato pareado e correção de Holm."""
import math
from collections import defaultdict


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def brier(res: list[dict]) -> float | None:
    v = [(r["confianca"] - r["correta"]) ** 2 for r in res if r["confianca"] is not None]
    return round(sum(v) / len(v), 4) if v else None


def ece(res: list[dict], bins: int = 10) -> float | None:
    v = [r for r in res if r["confianca"] is not None]
    if not v:
        return None
    b = defaultdict(list)
    for r in v:
        b[min(bins - 1, int(r["confianca"] * bins))].append(r)
    return round(sum(len(x) / len(v) * abs(sum(r["confianca"] for r in x) / len(x) - sum(r["correta"] for r in x) / len(x)) for x in b.values()), 4)


def mcnemar_exato(a: list[bool], b: list[bool]) -> float:
    """p bilateral exato; só os pares discordantes contam."""
    n01 = sum(1 for x, y in zip(a, b) if x and not y)
    n10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = n01 + n10
    if n == 0:
        return 1.0
    k = min(n01, n10)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return round(min(1.0, 2 * p), 6)


def holm(ps: dict[str, float]) -> dict[str, float]:
    ordem = sorted(ps.items(), key=lambda kv: kv[1])
    m, out, maxp = len(ordem), {}, 0.0
    for i, (k, p) in enumerate(ordem):
        maxp = max(maxp, min(1.0, (m - i) * p))
        out[k] = round(maxp, 6)
    return out


def resumo(res: list[dict]) -> dict:
    por = defaultdict(list)
    for r in res:
        por[r["dimensao"]].append(r)
    out = {}
    for d, x in sorted(por.items()):
        k = sum(r["correta"] for r in x)
        out[d] = {"n": len(x), "acertos": k, "taxa": round(k / len(x), 4), "ic95": wilson(k, len(x)), "alucinacoes": sum(r["alucinou"] for r in x), "json_invalido": sum(not r["valida"] for r in x)}
    todos = [r for r in res]
    out["_geral"] = {"n": len(todos), "taxa": round(sum(r["correta"] for r in todos) / len(todos), 4), "brier": brier(todos), "ece": ece(todos),
                     "alucinacoes": sum(r["alucinou"] for r in todos), "json_invalido": sum(not r["valida"] for r in todos)}
    return out
