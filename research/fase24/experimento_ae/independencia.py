"""Sem IA: onde os seis agentes erram juntos (respostas 24-T). Uso: python independencia.py <livro.jsonl> [--saida arquivo.json]"""
import json
import sys
from collections import Counter
from itertools import combinations
from math import sqrt
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402
from palacio.coletivo import conselho_t as CT  # noqa: E402
from palacio.verificacao import leitor_t  # noqa: E402


def phi_medio(m: list) -> float | None:
    fs = []
    for a, b in combinations(range(6), 2):
        x, y = [l[a] for l in m], [l[b] for l in m]
        n, px, py = len(m), sum(x) / len(m), sum(y) / len(m)
        den = sqrt(px * (1 - px) * py * (1 - py))
        if den:
            fs.append((sum(i * j for i, j in zip(x, y)) / n - px * py) / den)
    return round(sum(fs) / len(fs), 3) if fs else None


def principal(livro: Path) -> dict:
    itens = B.gerar_t("24t-A", 15)
    resp = {(r["agente"], r["chamada"]): r for r in AN.carregar(livro) if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    linhas = []
    for it in itens:
        erros, chaves = [], []
        for a in P.AGENTES_IA:
            x, y = resp[a, f"{it.id}:a"], resp.get((a, f"{it.id}:b"))
            erros.append(1 - int(B.corrigir_t(it, x["texto"], y["texto"] if y else None)["correta"]))
            chaves.append(CT.chave(CT.validar(x["texto"])["objeto"]))
        errados = Counter(k for k, e in zip(chaves, erros) if e and k is not None)
        linhas.append({"dim": it.dim, "calc": leitor_t.especificar(it.prompt) is not None, "erros": erros, "unanime": len(set(chaves)) == 1,
                       "mesmo_erro": max(errados.values(), default=0), "n": sum(erros)})
    geral = [l["erros"] for l in linhas]
    r = phi_medio(geral)
    return {"correlacao_media": r, "agentes_efetivos_aproximados": round(6 / (1 + 5 * r), 2),
            "por_dimensao": {d: {"erros": sum(l["n"] for l in linhas if l["dim"] == d), "itens_com_2_ou_mais_errando": sum(l["n"] >= 2 for l in linhas if l["dim"] == d),
                                 "correlacao": phi_medio([l["erros"] for l in linhas if l["dim"] == d])} for d in B.DIMENSOES_T},
            "correlacao_nos_itens_sem_calculo": phi_medio([l["erros"] for l in linhas if not l["calc"]]),
            "erros_que_a_calculadora_alcanca": sum(l["n"] for l in linhas if l["calc"]), "erros_total": sum(l["n"] for l in linhas),
            "mesma_resposta_errada_em_3_ou_mais": sum(l["mesmo_erro"] >= 3 for l in linhas),
            "unanimidades": sum(l["unanime"] for l in linhas), "unanimidades_erradas": sum(l["unanime"] and l["n"] == 6 for l in linhas)}


if __name__ == "__main__":
    a = sys.argv[1:]
    out = principal(Path(a[0]))
    if "--saida" in a:
        Path(a[a.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
