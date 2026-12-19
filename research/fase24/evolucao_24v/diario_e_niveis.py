"""24-V, sem IA: (1) popula o diário com os erros reais da 24-T; (2) mede o que cada nível da hierarquia acrescenta.

python diario_e_niveis.py <livro_pago_t.jsonl> [--saida arquivo.json]
O banco do diário fica em memória: nenhuma resposta vai para o repositório.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402
from palacio.coletivo import conselho_t as CT, diario, memoria_tarefas as MT  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402
from palacio.verificacao import calculadora as CALC, leitor_t, revisor  # noqa: E402

CONTESTADORES = ("CHALLENGER", "SUPERVISOR")
NIVEIS = ("1 especialista", "2 + verificação", "3 + contestação", "4 + conselho", "5 + veto de risco", "6 + auditoria")


def historicos(linhas: list, itens: list) -> dict:
    mem = Memoria()
    MT.construir(mem, linhas, itens)
    out = {}
    for ag in P.AGENTES_IA:
        for cat in sorted({e["categoria"] for e in mem.erros("9999", ag)}):
            diario.propor_licao(mem, ag, cat, MT.LICOES[cat][0], "2026-12-19T00:00:00", "2027-12-31")
        h = diario.historico(mem, ag, "9999")
        out[ag] = {"erros": len(h["erros"]), "reincidentes": h["reincidentes"], "licoes_em_hipotese": len([x for x in h["licoes"] if x["status"] == "hipotese"]),
                   "licoes_que_chegam_a_decisao": len(diario.licoes_para_decisao(mem, ag, "2026-12-20")), "evidencias_de_melhoria": len(h["evidencias_de_melhoria"])}
    return out


def _calculo(it) -> str | None:
    spec = leitor_t.especificar(it.prompt)
    if not spec:
        return None
    c = CALC.calcular(spec)
    if c["status"] != "ok" or CALC.evidencias_ausentes(spec, it.prompt):
        return None
    v = c["valor"]
    v = v if isinstance(v, str) else int(v) if spec["operacao"] == "menor_resultado" or v == int(v) else float(round(v, 2))
    return json.dumps({"resposta": v, "abstencao": False, "lista": [], "ids": [], "confianca": 1.0, "justificativa": "calculado"})


def niveis(linhas: list, itens: list) -> dict:
    resp = {(r["agente"], r["chamada"]): r for r in linhas if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    acum = {n: {"acertos": 0, "chamadas": 0, "corrigidos": 0, "estragados": 0} for n in NIVEIS}
    for ag in P.AGENTES_IA:
        for it in itens:
            r = {a: {"a": resp[a, f"{it.id}:a"]["texto"], "stop_a": resp[a, f"{it.id}:a"]["stop"], **({"b": resp[a, f"{it.id}:b"]["texto"]} if it.prompt_b else {})} for a in P.AGENTES_IA}
            vezes = 2 if it.prompt_b else 1
            nota = lambda t, b: 0 if t is None else int(B.corrigir_t(it, t, b if it.prompt_b else None)["correta"])  # noqa: E731
            texto, b, chamadas = r[ag]["a"], r[ag].get("b"), vezes
            passos = [(nota(texto, b), chamadas)]
            calc = _calculo(it)
            if calc:
                texto, b = calc, calc
            passos.append((nota(texto, b), chamadas))
            rv = revisor.revisar(it.prompt, r[ag]["a"], r[ag]["stop_a"])
            incoerente = bool(it.prompt_b) and CT.chave(CT.validar(r[ag]["a"])["objeto"]) != CT.chave(CT.validar(r[ag]["b"])["objeto"])
            escala = calc is None and (rv["alerta_generico"] or incoerente)
            for conjunto in ((ag, *[x for x in CONTESTADORES if x != ag]), P.AGENTES_IA):       # nível 3, depois nível 4
                if escala:
                    d = CT.deliberar(it.prompt, {x: r[x] for x in conjunto}, usar_calculadora=False, prompt_b=it.prompt_b)
                    t = d["texto"]
                    passos.append((nota(t, r[d["origem"]].get("b") if d["origem"] in r else t), len(conjunto) * vezes))
                else:
                    passos.append(passos[-1])
            passos += [passos[-1], passos[-1]]                  # nível 5 só bloqueia operação proibida (não há nestes itens); nível 6 não altera a resposta atual
            antes = None
            for n, (ok, ch) in zip(NIVEIS, passos):
                a = acum[n]
                a["acertos"] += ok
                a["chamadas"] += ch
                if antes is not None:
                    a["corrigidos"] += ok > antes
                    a["estragados"] += ok < antes
                antes = ok
    k = len(P.AGENTES_IA)
    return {n: {c: round(v / k, 2) for c, v in d.items()} for n, d in acum.items()}


if __name__ == "__main__":
    a = sys.argv[1:]
    linhas, itens = AN.carregar(Path(a[0])), B.gerar_t("24t-A", 15)
    out = {"aviso": "exploratório: regras escolhidas depois de ver estas respostas; valores são a média por agente inicial",
           "itens": len(itens), "niveis": niveis(linhas, itens), "diario_24t": historicos(linhas, itens)}
    if "--saida" in a:
        Path(a[a.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False))
