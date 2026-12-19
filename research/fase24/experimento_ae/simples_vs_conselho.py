"""Exploratório, sem IA: nas respostas 24-T já dadas, o conselho vale o custo de seis chamadas?

Compara um agente sozinho, um agente + calculadora, um fluxo seletivo (chama os outros só quando não há cálculo e o revisor alerta)
e o conselho. As regras usam o código CONGELADO e foram escolhidas DEPOIS de ver estes dados: serve para decidir o que testar, não como prova.
Uso: python simples_vs_conselho.py <livro.jsonl> [--saida arquivo.json]
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402
from palacio.coletivo import conselho_t as CT  # noqa: E402
from palacio.verificacao import leitor_t, revisor  # noqa: E402


def principal(livro: Path) -> dict:
    itens = B.gerar_t("24t-A", 15)
    resp = {(r["agente"], r["chamada"]): r for r in AN.carregar(livro) if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    ag = P.AGENTES_IA
    soma = {a: {"sozinho": 0, "com_calculadora": 0, "seletivo": 0, "chamadas_seletivo": 0} for a in ag}
    conselho = 0
    for it in itens:
        rs = {a: {"a": resp[a, f"{it.id}:a"]["texto"], "stop_a": resp[a, f"{it.id}:a"]["stop"], **({"b": resp[a, f"{it.id}:b"]["texto"]} if it.prompt_b else {})} for a in ag}
        d = CT.deliberar(it.prompt, rs, prompt_b=it.prompt_b)
        ok_conselho = 0 if d["texto"] is None else int(B.corrigir_t(it, d["texto"], (rs[d["origem"]].get("b") if d["origem"] in rs else d["texto"]) if it.prompt_b else None)["correta"])
        conselho += ok_conselho
        tem_calc = leitor_t.especificar(it.prompt) is not None
        for a in ag:
            sozinho = int(B.corrigir_t(it, rs[a]["a"], rs[a].get("b"))["correta"])
            soma[a]["sozinho"] += sozinho
            soma[a]["com_calculadora"] += ok_conselho if tem_calc else sozinho      # com cálculo, o conselho devolve exatamente o cálculo
            rv = revisor.revisar(it.prompt, rs[a]["a"], rs[a]["stop_a"])
            incoerente = bool(it.prompt_b) and CT.chave(CT.validar(rs[a]["a"])["objeto"]) != CT.chave(CT.validar(rs[a]["b"])["objeto"])
            escala = not tem_calc and (rv["alerta_generico"] or incoerente)
            soma[a]["seletivo"] += ok_conselho if (tem_calc or escala) else sozinho
            soma[a]["chamadas_seletivo"] += (6 if escala else 1) * (2 if it.prompt_b else 1)
    n = len(itens)
    chamadas_simples = sum(2 if i.prompt_b else 1 for i in itens)
    return {"itens": n, "chamadas_um_agente": chamadas_simples, "chamadas_conselho": chamadas_simples * len(ag), "conselho_acertos": conselho,
            "por_agente_inicial": soma,
            "media": {k: round(sum(v[k] for v in soma.values()) / len(ag), 2) for k in next(iter(soma.values()))},
            "aviso": "exploratório: regras definidas depois de ver estas respostas"}


if __name__ == "__main__":
    a = sys.argv[1:]
    out = principal(Path(a[0]))
    if "--saida" in a:
        Path(a[a.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
