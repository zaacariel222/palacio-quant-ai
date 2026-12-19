"""Avaliação offline (sem IA, sem rede) do revisor v2 e do conselho sobre um livro 24-T (somente leitura).

Uso: python avaliar.py <livro.jsonl> [--congelar | --prospectivo] [--saida arquivo.json]
  padrão        — linhas 1..1240 (respostas que o autor do revisor JÁ viu: conjunto de DESENVOLVIMENTO, contaminado);
  --congelar    — grava a impressão digital do código (fazer ANTES de existirem respostas novas);
  --prospectivo — só respostas novas (linha > 1240), recusando se o código mudou desde o congelamento.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.cognicao import bateria_t as B, pago_t as P  # noqa: E402
from palacio.coletivo import conselho_t as CT  # noqa: E402
from palacio.verificacao import coerencia, leitor_t, matematica, revisor  # noqa: E402

CORTE = 1240
CODIGO = ["src/palacio/verificacao/" + x for x in ("calculadora.py", "leitor_t.py", "revisor.py", "coerencia.py", "validador.py")] + ["src/palacio/coletivo/conselho_t.py"]
CONGELADO = AQUI / "congelado.json"


def impressao():
    return {p: hashlib.sha256((RAIZ / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in CODIGO}


def matriz(pares):
    """pares = [(alertou, errada)] -> precisão e revocação da detecção de respostas erradas."""
    c = Counter(pares)
    vp, fp, fn, vn = c[True, True], c[True, False], c[False, True], c[False, False]
    return {"n": len(pares), "erradas": vp + fn, "vp": vp, "fp": fp, "fn": fn, "vn": vn, "precisao": vp / (vp + fp) if vp + fp else None,
            "revocacao": vp / (vp + fn) if vp + fn else None, "falsos_positivos": fp / (fp + vn) if fp + vn else None}


def v1(texto):
    return bool(coerencia.verificar(texto)) or any(d["status"] == "erro" for d in matematica.verificar_texto(texto)["divergencias"])


def avaliar(livro: Path, prospectivo: bool) -> dict:
    itens = {i.id: i for i in B.gerar_t("24t-A", 15)}
    linhas = [json.loads(x) for x in livro.read_text(encoding="utf-8").splitlines() if x.strip()]
    linhas = linhas[CORTE:] if prospectivo else linhas[:CORTE]
    resp = {(r["agente"], r["chamada"]): r for r in linhas if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    res = {"conjunto": "prospectivo (respostas novas)" if prospectivo else "desenvolvimento (já visto pelo autor: contaminado)", "linhas": len(linhas)}
    quem, det, cob = [], {k: [] for k in ("v1", "v2_generico", "v2_com_calculo")}, Counter()
    por_item: dict = {}
    for (ag, chamada), r in resp.items():
        iid, suf = chamada.split(":")
        it = itens[iid]
        b = resp.get((ag, f"{iid}:b")) if it.prompt_b else None
        if suf != "a" or (it.prompt_b and not b):
            continue
        errada = not B.corrigir_t(it, r["texto"], b["texto"] if b else None)["correta"]
        rv = revisor.revisar(it.prompt, r["texto"], r["stop"], leitor_t.especificar(it.prompt))
        det["v1"].append((v1(r["texto"]), errada))
        det["v2_generico"].append((rv["alerta_generico"], errada))
        det["v2_com_calculo"].append((rv["alerta"], errada))
        cob["com_calculo"] += rv["verificavel"]["calculo"]
        por_item.setdefault(iid, {})[ag] = {"a": r["texto"], "stop_a": r["stop"], **({"b": b["texto"]} if b else {})}
        quem.append((ag, iid, errada))
    if not quem:
        return {**res, "situacao": "sem respostas neste conjunto"}
    res["respostas"] = len(quem)
    res["revisor"] = {k: matriz(v) for k, v in det.items()}
    res["cobertura_calculo"] = cob["com_calculo"] / len(quem)
    completos = [i for i, v in por_item.items() if len(v) == 6]
    estrategias = {k: Counter() for k in ("maioria_simples", "conselho_sem_calculadora", "conselho_com_calculadora", "referencia_python", "media_individual")}
    for iid in completos:
        it, rs = itens[iid], por_item[iid]
        certo = {ag: B.corrigir_t(it, x["a"], x.get("b"))["correta"] for ag, x in rs.items()}
        estrategias["media_individual"]["acertos"] += sum(certo.values()) / 6
        cont = Counter(CT.chave(CT.validar(x["a"])["objeto"]) for x in rs.values())
        topo = max(cont.values())
        lideres = [k for k, n in cont.items() if n == topo]
        votos = [ag for ag, x in rs.items() if CT.chave(CT.validar(x["a"])["objeto"]) == lideres[0]]
        estrategias["maioria_simples"]["acertos"] += sum(certo[a] for a in votos) / len(votos) if len(lideres) == 1 else sum(certo.values()) / 6
        for nome, usar in (("conselho_sem_calculadora", False), ("conselho_com_calculadora", True)):
            d = CT.deliberar(it.prompt, rs, usar_calculadora=usar, prompt_b=it.prompt_b)
            e = estrategias[nome]
            e[d["situacao"]] += 1
            if d["texto"] is None:
                continue
            tb = (rs[d["origem"]].get("b") if d["origem"] in rs else d["texto"]) if it.prompt_b else None
            e["decididos"] += 1
            e["acertos"] += B.corrigir_t(it, d["texto"], tb)["correta"]
        tb = B.referencia_deterministica(it, it.prompt_b) if it.prompt_b else None
        estrategias["referencia_python"]["acertos"] += B.corrigir_t(it, B.referencia_deterministica(it), tb)["correta"]
    res["itens_completos"] = len(completos)
    res["conselho"] = {k: dict(v) for k, v in estrategias.items()}
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--congelar" in args:
        CONGELADO.write_text(json.dumps({"linhas_vistas": CORTE, "codigo": impressao()}, indent=1), encoding="utf-8", newline="\n")
        print("congelado")
        raise SystemExit(0)
    pro = "--prospectivo" in args
    if pro and json.loads(CONGELADO.read_text(encoding="utf-8"))["codigo"] != impressao():
        raise SystemExit("RECUSADO: código do revisor/conselho mudou depois do congelamento")
    out = avaliar(Path(args[0]), pro)
    if "--saida" in args:
        Path(args[args.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
