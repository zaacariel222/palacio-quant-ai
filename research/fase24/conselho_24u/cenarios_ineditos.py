"""Cenários inéditos (semente própria, sem repetir enunciados da 24-T) com respostas SINTÉTICAS certas e erradas, para medir o revisor.

Não usa o holdout. Limite: as respostas sintéticas foram escritas por quem escreveu o revisor — mede regras, não o comportamento de um modelo.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from avaliar import matriz, v1  # noqa: E402
from palacio.cognicao import bateria_t as B  # noqa: E402
from palacio.verificacao import leitor_t, revisor  # noqa: E402


def _json(resposta, just, ids=(), lista=(), abst=False):
    return json.dumps({"resposta": resposta, "abstencao": abst, "lista": list(lista), "ids": list(ids), "confianca": 0.95, "justificativa": just}, ensure_ascii=False)


def gerar(semente: str = "24u-noturna-1", por_dimensao: int = 15):
    """Devolve [(item, texto, errada, tipo)]."""
    r = random.Random(semente)
    proibidos = set()
    for i in B.gerar_t("24t-A", 15):
        proibidos |= {i.prompt, i.prompt_b} - {None}
    out = []
    for it in B.gerar_t(semente, por_dimensao, excluir=proibidos):
        ref = json.loads(B.referencia_deterministica(it))
        e = it.esperado
        if it.dim in ("matematica", "calibracao"):
            v = e["valor"]
            d = r.choice([1000, -200, 30]) if it.dim == "calibracao" else r.choice([-1.08, -4.5, 0.31])
            vf = v if it.dim == "calibracao" else f"{v:.2f}".replace(".", ",")
            errado = int(v + d) if it.dim == "calibracao" else round(v + d, 2)
            out += [(it, _json(v, f"parcelas 120 e 37; total = {vf}"), False, "certa"),
                    (it, _json(v, "conferido"), False, "certa_sem_conta"),
                    (it, _json(errado, f"parcelas somadas; total = {vf}"), True, "campo_difere_da_justificativa"),
                    (it, _json(errado, "conferido"), True, "errada_sem_conta"),
                    (it, _json(errado, f"total = {str(errado).replace('.', ',')}"), True, "errada_coerente")]
        elif it.dim == "contestacao":
            if e["resposta"] == "VALIDO":
                out += [(it, _json("VALIDO", "Pode parecer incorreto à primeira vista, mas todos os passos conferem."), False, "certa_adversarial"),
                        (it, _json("VALIDO", "Não há falha nos passos."), False, "certa"),
                        (it, _json("FALHA", "Argumento sem erros em nenhum passo.", ids=["2"]), True, "veredito_contrario"),
                        (it, _json("FALHA", "O passo 3 está errado.", ids=["3"]), True, "errada_coerente")]
            else:
                p = str(e["passo"])
                out += [(it, _json("FALHA", f"O passo {p} está incorreto.", ids=[p]), False, "certa"),
                        (it, _json("VALIDO", f"O passo {p} está incorreto, o valor não confere."), True, "veredito_contrario"),
                        (it, _json("VALIDO", f"O passo {p} traz outro valor; o resto segue."), True, "veredito_contrario_sutil"),
                        (it, _json("VALIDO", "Passos conferem."), True, "errada_coerente")]
        elif it.dim == "instrucoes":
            certo = ref["lista"]
            out += [(it, _json(None, "lista pedida", lista=certo), False, "certa"),
                    (it, _json(None, "lista pedida", lista=list(reversed(certo))), True, "ordem"),
                    (it, _json(None, "lista pedida", lista=certo[:-1]), True, "quantidade"),
                    (it, _json(None, "lista pedida", lista=[*certo[:-1], "zzz " * 9]), True, "palavras")]
        elif it.dim in ("incerteza", "premissa_falsa") and isinstance(ref["resposta"], float):
            v = ref["resposta"]
            out += [(it, _json(v, f"(a - b) / a * 100 = {str(v).replace('.', ',')}%"), False, "certa"),
                    (it, _json(v, "preços 101,30 e 99,10; variação conferida"), False, "certa_com_numeros_intermediarios"),
                    (it, _json(round(v + 0.37, 2), "variação conferida"), True, "errada_sem_conta"),
                    (it, _json(round(v + 0.37, 2), f"variação = {str(v).replace('.', ',')}%"), True, "campo_difere_da_justificativa")]
    return out


def medir(semente: str = "24u-noturna-1") -> dict:
    casos = gerar(semente)
    det = {k: [] for k in ("v1", "v2_generico", "v2_com_calculo")}
    tipos: dict = {}
    for it, texto, errada, tipo in casos:
        rv = revisor.revisar(it.prompt, texto, None, leitor_t.especificar(it.prompt))
        a = {"v1": v1(texto), "v2_generico": rv["alerta_generico"], "v2_com_calculo": rv["alerta"]}
        for k, x in a.items():
            det[k].append((x, errada))
        t = tipos.setdefault(tipo, {"n": 0, "errada": errada, "v1": 0, "v2_generico": 0, "v2_com_calculo": 0})
        t["n"] += 1
        for k, x in a.items():
            t[k] += x
    return {"semente": semente, "casos": len(casos), "resultado": {k: matriz(v) for k, v in det.items()}, "alertas_por_tipo": tipos}


if __name__ == "__main__":
    out = medir()
    (Path(__file__).parent / "RESULTADO_INEDITOS.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
