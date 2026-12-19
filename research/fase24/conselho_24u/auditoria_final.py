"""Auditoria final 24-T/24-U: tabelas por agente e comparações pareadas. Offline, somente leitura do livro.

Uso: python auditoria_final.py <livro.jsonl> [--saida arquivo.json]
Não altera o revisor nem o conselho (chama o código congelado). Foi escrito DEPOIS da avaliação prospectiva (avaliar.py),
portanto é análise descritiva complementar, não um segundo teste independente.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from math import comb, erfc, exp, pi, sqrt
from pathlib import Path
from random import Random

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import avaliar as V  # noqa: E402  (também põe src no caminho)

from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402
from palacio.cognicao.metricas import wilson  # noqa: E402
from palacio.coletivo import conselho_t as CT, memoria_tarefas as MT  # noqa: E402
from palacio.verificacao import leitor_t, revisor  # noqa: E402

AG = P.AGENTES_IA


def mcnemar(a, b):
    """p bilateral exato para pares binários."""
    x = sum(1 for i, j in zip(a, b) if i and not j)
    y = sum(1 for i, j in zip(a, b) if j and not i)
    n = x + y
    return {"so_primeiro": x, "so_segundo": y, "p": 1.0 if n == 0 else round(min(1.0, 2 * sum(comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n), 4)}


def ic_dif(a, b, n=5000):
    """IC95 (reamostragem de itens) da diferença média a - b."""
    r = Random(1)
    d = [i - j for i, j in zip(a, b)]
    m = sorted(sum(r.choices(d, k=len(d))) / len(d) for _ in range(n))
    return {"dif": round(sum(d) / len(d), 4), "ic95": [round(m[int(.025 * n)], 4), round(m[int(.975 * n)], 4)]}


def antes_do_json(texto):
    return bool(re.sub(r"```(json)?", "", texto.split("{", 1)[0]).strip())


def principal(livro: Path) -> dict:
    itens = B.gerar_t("24t-A", 15)
    por_id = {i.id: i for i in itens}
    linhas = AN.carregar(livro)
    resp, origem = {}, {}
    for n, r in enumerate(linhas):
        if not P.falhou(r) and not P.cortada_no_teto_antigo(r):
            resp[r["agente"], r["chamada"]] = r
            origem[r["agente"], r["chamada"]] = "nova" if n >= V.CORTE else "antiga"
    aval = {}                                    # (agente, item) -> avaliação
    for ag in AG:
        for it in itens:
            a, b = resp[ag, f"{it.id}:a"], resp.get((ag, f"{it.id}:b"))
            c = B.corrigir_t(it, a["texto"], b["texto"] if b else None)
            rv = revisor.revisar(it.prompt, a["texto"], a["stop"], leitor_t.especificar(it.prompt))
            obj = CT.validar(a["texto"])["objeto"]
            o = {origem[ag, f"{it.id}:{s}"] for s in (("a", "b") if it.prompt_b else ("a",))}
            aval[ag, it.id] = {**c, "origem": o.pop() if len(o) == 1 else "mista", "antes": antes_do_json(a["texto"]), "stop": a["stop"],
                               "causa": None if c["correta"] else MT.classificar(it, obj, a["stop"]), "alerta": rv["alerta"], "alerta_generico": rv["alerta_generico"]}
    res = {"agentes": AN.analisar(itens, livro)["agentes"]}
    for ag in AG:
        x = [aval[ag, i.id] for i in itens]
        err = [v for v in x if not v["correta"]]
        conf = lambda l: round(sum(v["confianca"] for v in l if v["confianca"] is not None) / max(1, sum(v["confianca"] is not None for v in l)), 3)  # noqa: E731
        res["agentes"][ag].update({"causas_dos_erros": dict(Counter(v["causa"] for v in err)), "confianca_nos_acertos": conf([v for v in x if v["correta"]]), "confianca_nos_erros": conf(err),
                                   "antigas": [sum(v["correta"] for v in x if v["origem"] == "antiga"), sum(v["origem"] == "antiga" for v in x)],
                                   "novas": [sum(v["correta"] for v in x if v["origem"] == "nova"), sum(v["origem"] == "nova" for v in x)]})
    # formato: cálculo antes do JSON (hipótese registrada no relatório das 780, antes de existirem as novas)
    res["formato"] = {}
    for conj in ("antiga", "nova"):
        for dim in ("matematica", "calibracao", "premissa_falsa", "incerteza"):
            for antes in (True, False):
                x = [v for v in aval.values() if v["origem"] == conj and v["dim"] == dim and v["antes"] == antes]
                res["formato"][f"{conj}|{dim}|{'calculo_antes' if antes else 'so_json'}"] = [sum(v["correta"] for v in x), len(x)]
    # revisor com intervalos
    res["revisor_ic"] = {}
    for conj in ("antiga", "nova"):
        x = [v for v in aval.values() if v["origem"] == conj]
        for k in ("alerta_generico", "alerta"):
            vp = sum(v[k] and not v["correta"] for v in x); al = sum(v[k] for v in x); er = sum(not v["correta"] for v in x)
            res["revisor_ic"][f"{conj}|{k}"] = {"precisao": [vp, al, wilson(vp, al)], "revocacao": [vp, er, wilson(vp, er)]}
    # estratégias por item
    linhas_item = []
    for it in itens:
        rs = {ag: {"a": resp[ag, f"{it.id}:a"]["texto"], "stop_a": resp[ag, f"{it.id}:a"]["stop"], **({"b": resp[ag, f"{it.id}:b"]["texto"]} if it.prompt_b else {})} for ag in AG}
        certo = {ag: aval[ag, it.id]["correta"] for ag in AG}
        cont = Counter(CT.chave(CT.validar(x["a"])["objeto"]) for x in rs.values())
        lid = [k for k, n in cont.items() if n == max(cont.values())]
        vot = [ag for ag, x in rs.items() if CT.chave(CT.validar(x["a"])["objeto"]) == lid[0]]
        o = {aval[ag, it.id]["origem"] for ag in AG}
        linha = {"id": it.id, "dim": it.dim, "conj": o.pop() if len(o) == 1 else "mista", "media": sum(certo.values()) / 6,
                 "maioria": sum(certo[a] for a in vot) / len(vot) if len(lid) == 1 else sum(certo.values()) / 6, **{ag: int(certo[ag]) for ag in AG}}
        for nome, usar in (("conselho_sem", False), ("conselho_com", True)):
            d = CT.deliberar(it.prompt, rs, usar_calculadora=usar, prompt_b=it.prompt_b)
            ok = 0
            if d["texto"] is not None:
                tb = (rs[d["origem"]].get("b") if d["origem"] in rs else d["texto"]) if it.prompt_b else None
                ok = int(B.corrigir_t(it, d["texto"], tb)["correta"])
            linha[nome], linha[nome + "_decidiu"], linha[nome + "_sit"] = ok, int(d["texto"] is not None), d["situacao"]
        tb = B.referencia_deterministica(it, it.prompt_b) if it.prompt_b else None
        linha["referencia"] = int(B.corrigir_t(it, B.referencia_deterministica(it), tb)["correta"])
        linhas_item.append(linha)
    res["conjuntos"] = {}
    for conj in ("antiga", "nova", "mista", "todos"):
        x = [v for v in linhas_item if conj in ("todos", v["conj"])]
        if not x:
            continue
        col = lambda k: [v[k] for v in x]  # noqa: E731
        r = {"itens": len(x), "por_dimensao": dict(Counter(col("dim")))}
        for k in ("media", "maioria", "conselho_sem", "conselho_com", "referencia", *AG):
            r[k] = round(sum(col(k)), 2)
        for k in ("conselho_sem", "conselho_com"):
            r[k + "_decidiu"] = sum(col(k + "_decidiu"))
            r[k + "_situacoes"] = dict(Counter(col(k + "_sit")))
        for a, b in (("conselho_com", "maioria"), ("conselho_sem", "maioria"), ("maioria", "media"), ("conselho_com", "referencia"), ("maioria", "referencia")):
            r[f"{a}-{b}"] = ic_dif(col(a), col(b))
        for a, b in (("conselho_com", "referencia"), ("conselho_com", "PULSE"), ("conselho_sem", "PULSE")):
            r[f"mcnemar {a}x{b}"] = mcnemar(col(a), col(b))
        cal = [v for v in x if v["conselho_com_sit"] == "calculado"]
        r["itens_calculados"] = {"n": len(cal), "calculadora": sum(v["conselho_com"] for v in cal), "media_individual": round(sum(v["media"] for v in cal), 2), "maioria": round(sum(v["maioria"] for v in cal), 2)}
        res["conjuntos"][conj] = r
    # seis agentes: Cochran Q, pares com Holm, correlação dos erros (180 itens comuns)
    m = [[v[a] for a in AG] for v in linhas_item]
    cols = [sum(c) for c in zip(*m)]; rows = [sum(l) for l in m]; k = len(AG); t = sum(cols)
    res["cochran_Q"] = round((k - 1) * (k * sum(c * c for c in cols) - t * t) / (k * t - sum(x * x for x in rows)), 3)
    pares = sorted(((mcnemar([v[a] for v in linhas_item], [v[b] for v in linhas_item])["p"], a, b) for a, b in combinations(AG, 2)))
    teto, holm = 0.0, []
    for i, (p, a, b) in enumerate(pares):
        teto = max(teto, min(1.0, p * (len(pares) - i)))
        holm.append([a, b, p, round(teto, 4)])
    res["pares_p_holm"] = holm[:5]
    x2, soma_q, termo = res["cochran_Q"], 0.0, sqrt(2 * res["cochran_Q"] / pi) * exp(-res["cochran_Q"] / 2)
    for j in (1, 3):  # qui-quadrado com 5 graus de liberdade (fórmula fechada para graus ímpares)
        soma_q, termo = soma_q + termo, termo * x2 / (j + 2)
    res["cochran_p"] = round(erfc(sqrt(x2 / 2)) + soma_q, 4)
    def phi(a, b):
        x = [1 - v[a] for v in linhas_item]; y = [1 - v[b] for v in linhas_item]; n = len(x); px, py = sum(x) / n, sum(y) / n
        return (sum(i * j for i, j in zip(x, y)) / n - px * py) / sqrt(px * (1 - px) * py * (1 - py))
    fs = [phi(a, b) for a, b in combinations(AG, 2)]
    res["correlacao_erros"] = {"media": round(sum(fs) / len(fs), 3), "min": round(min(fs), 3), "max": round(max(fs), 3)}
    res["itens_por_numero_de_agentes_errados"] = dict(sorted(Counter(6 - sum(l) for l in m).items()))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    out = principal(Path(a[0]))
    if "--saida" in a:
        Path(a[a.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
