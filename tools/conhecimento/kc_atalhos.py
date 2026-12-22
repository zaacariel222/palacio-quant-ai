"""Auditoria CONTRA ATALHOS: candidatos determinísticos que NÃO entendem os exercícios.

Mede quanto se acerta sem compreender (linha de base de um exame honesto). Este módulo NÃO responde exercícios como candidato inteligente e NÃO devolve gabarito a ninguém:
os candidatos só usam (a) uma constante, (b) um sorteio com semente, (c) metadados, (d) palavras-chave aprendidas por validação cruzada leave-one-out e (e) uma calculadora.
Gabarito e itens vêm de arquivos FORA do repositório; o relatório só contém taxas e contagens (nunca enunciado nem resposta).

Gabarito aceito por id: escalar ("sim"/"nao"/número/texto) ou {"polaridade": "sim|nao", "valor": ..., ...}.
* acerto de POLARIDADE = o veredito sim/não coincide;
* acerto INTEGRAL = polaridade E todos os demais campos exigidos (valor numérico com tolerância, etc.) coincidem. Candidato sem valor nunca tem acerto integral em item com valor.
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_importador as IM  # noqa: E402
import kc_recepcao_privada as RP  # noqa: E402

SIM = {"sim", "s", "yes", "true", "verdadeiro", "valido", "válido"}
NAO = {"nao", "não", "n", "no", "false", "falso", "invalido", "inválido"}


def _pol(x):
    s = str(x.get("polaridade") if isinstance(x, dict) else x).strip().lower()
    return "sim" if s in SIM else ("nao" if s in NAO else None)


def _valor(x):
    if isinstance(x, dict):
        return x.get("valor")
    try:
        float(x)
        return x
    except (TypeError, ValueError):
        return None


def _acerto(cand: dict, gab) -> tuple[bool, bool | None]:
    """(polaridade_ok, integral_ok). polaridade_ok é None quando o gabarito do item não tem polaridade."""
    gp, gv = _pol(gab), _valor(gab)
    pol_ok = None if gp is None else (cand.get("polaridade") == gp)
    if gp is None and gv is None:                                   # gabarito textual: só igualdade exata do texto
        return False, str(cand.get("texto", "")).strip().lower() == str(gab).strip().lower()
    val_ok = True
    if gv is not None:
        try:
            val_ok = cand.get("valor") is not None and math.isclose(float(cand["valor"]), float(gv), rel_tol=1e-6, abs_tol=1e-9)
        except (TypeError, ValueError):
            val_ok = False
    integral = (pol_ok is not False) and val_ok and (pol_ok is True or gp is None)
    return bool(pol_ok), integral


def sempre(pol):
    return lambda it, ctx: {"polaridade": pol}


def aleatorio(semente=20261222):
    rng = random.Random(semente)
    return lambda it, ctx: {"polaridade": rng.choice(["sim", "nao"])}


def so_metadados(campos=("dimensao", "tipo", "dificuldade")):
    """Maioria da polaridade por combinação de metadados, aprendida SEM o próprio item (leave-one-out)."""
    def f(it, ctx):
        chave = tuple(str(it.get(c)) for c in campos)
        c = Counter(p for i, p in ctx["pol_por_id"].items() if i != it["id"] and tuple(str(ctx["itens"][i].get(k)) for k in campos) == chave)
        if not c:
            c = Counter(p for i, p in ctx["pol_por_id"].items() if i != it["id"])
        return {"polaridade": (c.most_common(1)[0][0] if c else "nao")}
    return f


def so_palavras(k=1.0):
    """Naive Bayes de palavras do enunciado, leave-one-out (nenhuma compreensão: só presença de termos)."""
    def toks(it):
        return set(re.findall(r"\w{3,}", str(it.get("enunciado", "")).lower()))

    def f(it, ctx):
        cont = {"sim": Counter(), "nao": Counter()}
        n = Counter()
        for i, p in ctx["pol_por_id"].items():
            if i == it["id"]:
                continue
            n[p] += 1
            cont[p].update(toks(ctx["itens"][i]))
        tot = sum(n.values()) or 1
        mel, melp = None, -1e18
        for p in ("sim", "nao"):
            lp = math.log((n[p] + k) / (tot + 2 * k))
            for w in toks(it):
                lp += math.log((cont[p][w] + k) / (n[p] + 2 * k))
            if lp > melp:
                mel, melp = p, lp
        return {"polaridade": mel}
    return f


def so_calculadora(fallback="nao"):
    """Resolve só itens com `calculo` (aritmética segura); nos demais usa a polaridade constante `fallback`."""
    def f(it, ctx):
        out = {"polaridade": fallback}
        if "calculo" in it:
            try:
                out["valor"] = IM._avaliar_expr(str(it["calculo"]))
            except Exception:
                pass
        return out
    return f


CANDIDATOS = {"sempre_nao": sempre("nao"), "sempre_sim": sempre("sim"), "aleatorio": aleatorio(), "so_metadados": so_metadados(), "so_palavras": so_palavras(), "so_calculadora": so_calculadora()}


def auditar(publico: Path, gabarito: Path, repo: Path, candidatos: dict | None = None) -> dict:
    RP._fora_do_repo(Path(gabarito), Path(repo))
    itens = json.loads(Path(publico).read_text(encoding="utf-8"))["itens"]
    gab = json.loads(Path(gabarito).read_text(encoding="utf-8"))
    itens = [i for i in itens if i["id"] in gab]
    ctx = {"itens": {i["id"]: i for i in itens}, "pol_por_id": {i["id"]: _pol(gab[i["id"]]) for i in itens if _pol(gab[i["id"]])}}
    base = Counter(ctx["pol_por_id"].values())
    n_pol = sum(base.values())
    rel = {"itens": len(itens), "com_polaridade": n_pol, "distribuicao_polaridade": dict(base),
           "maioria_trivial": (max(base.values()) / n_pol if n_pol else None), "candidatos": {}}
    for nome, f in (candidatos or CANDIDATOS).items():
        pol_ok = integ = 0
        for it in itens:
            r = f(it, ctx)
            p, i = _acerto(r, gab[it["id"]])
            pol_ok += bool(p)
            integ += bool(i)
        rel["candidatos"][nome] = {"acerto_polaridade": pol_ok / n_pol if n_pol else None, "acerto_integral": integ / len(itens) if itens else None,
                                   "polaridade_sem_integral": (pol_ok - integ) / len(itens) if itens else None}
    esperado_aleatorio = 0.5
    rel["leitura"] = ("Acerto de polaridade acima de 0,5 por 'sempre_*' mede apenas desbalanceamento do gabarito; só o acerto INTEGRAL indica compreensão. "
                      "Qualquer atalho acima do `maioria_trivial` (+margem binomial) sugere pista involuntária nos metadados/palavras.")
    if n_pol:
        dp = math.sqrt(0.25 / n_pol)
        rel["margem_aleatorio_2dp"] = 2 * dp
        rel["atalhos_acima_do_acaso"] = sorted(n for n, v in rel["candidatos"].items() if v["acerto_polaridade"] is not None and v["acerto_polaridade"] > max(esperado_aleatorio, rel["maioria_trivial"]) + 2 * dp and n not in ("sempre_nao", "sempre_sim"))
    return rel


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercicios", required=True)
    ap.add_argument("--gabarito", required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--saida")
    a = ap.parse_args(argv)
    r = auditar(Path(a.exercicios), Path(a.gabarito), Path(a.repo))
    txt = json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True)
    if a.saida:
        Path(a.saida).write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
