"""Análise EXPLORATÓRIA, só leitura, de um livro 24-T com os verificadores 24-U. Imprime apenas agregados (nenhuma resposta bruta).

Uso: python research/fase24/verificacao_24u/analisar_livro.py <caminho de uma CÓPIA do livro>
Não chama API, não grava no livro, carrega só o conjunto de avaliação "24t-A" (nunca o holdout). Os corretores oficiais são usados sem alteração.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402
from palacio.verificacao import calibracao, coerencia, independencia, matematica, validador  # noqa: E402


def chave_resposta(obj):
    if obj is None:
        return "(inválida)"
    return json.dumps([obj.get("resposta"), obj.get("lista") if obj.get("resposta") is None else None, obj.get("ids") if obj.get("resposta") == "FALHA" else None,
                       obj.get("abstencao")], ensure_ascii=False)


def main(livro: Path) -> dict:
    itens = B.gerar_t("24t-A", 15)
    linhas = [r for r in AN.carregar(livro) if not P.cortada_no_teto_antigo(r) and not r["status"].startswith("erro")]
    corr = AN.corrigir_livro(itens, linhas)
    correta = {(a, r["id"]): r["correta"] for a, rs in corr.items() for r in rs}
    estrut, mat, coer = Counter(), Counter(), Counter()
    cruz = {"com_alerta": Counter(), "sem_alerta": Counter()}
    registros, confs = [], []
    for r in linhas:
        ag, item = r["agente"], r["item"]
        if (ag, item) not in correta:
            continue
        v = validador.validar(r["texto"], r["stop"])
        estrut.update(p.split(":")[0] for p in v["problemas"])
        m = matematica.verificar_texto(r["texto"])
        mat["respostas_com_conta_verificavel"] += bool(m["verificadas"])
        mat["contas_verificadas"] += m["verificadas"]
        mat.update(d["status"] for d in m["divergencias"])
        c = coerencia.verificar(r["texto"])
        coer.update(x["metodo"] for x in c)
        alerta = bool(c) or any(d["status"] == "erro" for d in m["divergencias"])
        cruz["com_alerta" if alerta else "sem_alerta"]["certas" if correta[(ag, item)] else "erradas"] += 1
        if r["chamada"].endswith(":a"):
            registros.append({"agente": ag, "item": item, "resposta": chave_resposta(v["objeto"]), "correta": correta[(ag, item)]})
            if v["objeto"] and isinstance(v["objeto"].get("confianca"), (int, float)):
                confs.append({"agente": ag, "item": item, "confianca": v["objeto"]["confianca"], "correta": correta[(ag, item)]})
    ind = independencia.analisar(registros)
    ind.pop("pares_detalhe", None)
    return {"respostas": len(registros), "estrutura": estrut, "matematica": mat, "coerencia": coer, "alerta_x_nota_oficial": cruz,
            "calibracao": {"todos": calibracao.analisar(confs), **{a: calibracao.analisar([x for x in confs if x["agente"] == a]) for a in sorted(corr)}},
            "independencia": ind}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), ensure_ascii=False, indent=1, default=str))
