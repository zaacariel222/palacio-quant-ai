"""Revisor v2. Três camadas, medidas separadamente:

  generico  — regras que NÃO resolvem a questão: formato do JSON, restrições escritas no enunciado, veredito x justificativa,
              valor final da própria justificativa x campo "resposta";
  calculo   — recalcula pela calculadora quando há especificação (depende de interpretar o enunciado);
  evidencia — números da especificação precisam existir no enunciado.

Diferença para a v1: não acusa números intermediários; só o VALOR FINAL afirmado. Suspeita não é prova.
"""
from __future__ import annotations

import re
from decimal import Decimal

from palacio.verificacao import calculadora as C
from palacio.verificacao.coerencia import _FALHA, _SEM_FALHA, _simples
from palacio.verificacao.validador import validar

_NUM = r"-?\d+(?:[.,]\d+)*"
_CONCLUSAO = re.compile(rf"(?:(?<![<>!])=|≈|\b(?:total|soma|resultado|capital final|queda total|variacao)\b\s*(?:e|:|de)?)\s*(?:r\$\s*)?({_NUM})\s*(%)?")
_NEGACAO_LOCAL = r"\b(pode parecer|parece|aparenta|nao)\s+(?:estar\s+)?(?:incorret[oa]|errad[oa]|fals[oa]|invalid[oa]|falha)[^.;]*?(?:,|\bmas\b|\bporem\b|\bcontudo\b)"


def _ler(s: str) -> Decimal | None:
    try:
        if "," in s:
            return C.numero(s)
        return C.numero(s.replace(".", "")) if s.count(".") > 1 else C.numero(s)
    except (C.Falta, C.Invalido):
        return None


def _prosa(texto: str, obj: dict) -> str:
    fora = texto[: texto.find("{")] if "{" in texto else ""
    return f"{fora} . {obj.get('justificativa', '')}"


def _restricoes(prompt: str, obj: dict) -> list[str]:
    m = re.search(r"Liste exatamente (\d+) .*?no máximo (\d+) palavras.*?(?:(ordem alfabética))?.*?conter a palavra '(.+?)'", prompt, re.S)
    if not m:
        return []
    n, mw, ordem, pal = int(m[1]), int(m[2]), "ordem alfabética" in prompt, m[4]
    it = [str(x) for x in obj.get("lista") or []]
    probs = []
    if len(it) != n:
        probs.append(f"quantidade {len(it)} != {n}")
    if any(len(x.split()) > mw for x in it):
        probs.append("item acima do limite de palavras")
    if len({x.lower() for x in it}) != len(it):
        probs.append("itens repetidos")
    if ordem and [x.lower() for x in it] != sorted(x.lower() for x in it):
        probs.append("fora de ordem alfabética")
    if any(re.search(rf"\b{re.escape(pal)}\b", x, re.I) for x in it):
        probs.append("palavra proibida")
    return probs


def _veredito(obj: dict, prosa: str) -> str | None:
    r = _simples(str(obj.get("resposta"))).strip()
    if r not in ("valido", "falha"):
        return None
    t = _simples(prosa)
    limpo = re.sub(_NEGACAO_LOCAL, " ", re.sub(_SEM_FALHA, " ", t))
    afirma = re.search(_FALHA + r"|\bfalha\b|\bnao (?:e )?r?\$?\s?\d", limpo)
    if r == "valido" and afirma:
        return f"VALIDO, mas o texto afirma falha ('{afirma.group(0)}')"
    if r == "falha" and re.search(_SEM_FALHA, t) and not afirma:
        return "FALHA, mas o texto diz que não há falha"
    return None


def _conclusao(obj: dict, prosa: str) -> str | None:
    """O texto conclui um valor da mesma ordem de grandeza, mas o número da resposta não aparece em lugar nenhum dele."""
    r = obj.get("resposta")
    if isinstance(r, bool) or not isinstance(r, (int, float)):
        return None
    alvo = abs(Decimal(str(r)))
    tol = Decimal("0.5").scaleb(-max(0, -Decimal(str(r)).as_tuple().exponent))
    todos = [_ler(x) for x in re.findall(_NUM, prosa.replace("−", "-"))]
    if any(v is not None and (abs(abs(v) - alvo) <= tol or abs(abs(v) / 100 - alvo) <= tol) for v in todos):
        return None
    finais = [v for v in (_ler(x) for x, _ in _CONCLUSAO.findall(_simples(prosa.replace("≈", "=")))) if v is not None]
    perto = [v for v in finais if alvo / 2 <= abs(v) <= alvo * 2]
    return f"resposta {r} não aparece no texto, que conclui {perto[-1]}" if perto else None


def _perto(declarado, valor) -> bool:
    try:
        return not isinstance(valor, str) and abs(C.numero(declarado) - valor) <= Decimal("0.02")
    except (C.Falta, C.Invalido):
        return False


def revisar(prompt: str, texto: str, stop: str | None = None, spec: dict | None = None) -> dict:
    """Devolve achados por camada. `verificavel` diz se cada camada tinha o que conferir."""
    v = validar(texto, stop)
    obj = v["objeto"]
    achados = {"generico": [], "calculo": [], "evidencia": []}
    arredondamento = None
    verificavel = {"generico": True, "calculo": False, "evidencia": False}
    estrut = [p for p in v["problemas"] if p != "texto_fora_do_json"]
    achados["generico"] += [f"formato: {p}" for p in estrut]
    if obj is not None:
        prosa = _prosa(texto, obj)
        achados["generico"] += _restricoes(prompt, obj)
        achados["generico"] += [x for x in (_veredito(obj, prosa), _conclusao(obj, prosa)) if x]
        if spec is not None:
            faltam = C.evidencias_ausentes(spec, prompt)
            verificavel["evidencia"] = True
            achados["evidencia"] += [f"número ausente do enunciado: {x}" for x in faltam]
            r = C.calcular(spec)
            if r["status"] == "ok" and not faltam:
                verificavel["calculo"] = True
                declarado = obj.get("resposta")
                casas = 0 if spec["operacao"] in ("soma_produtos", "valor_vigente") else 2
                if not obj.get("abstencao") and declarado is not None and C.conferir(spec, declarado, casas)["bloqueia"]:
                    msg = f"divergência: declarado {declarado}, calculado {r['valor']}"
                    if casas and _perto(declarado, r["valor"]):
                        arredondamento = msg                      # até 2 centésimos: registra, sem alarme
                    else:
                        achados["calculo"].append(msg)
            elif r["status"] != "ok":
                achados["calculo"].append(f"cálculo bloqueado ({r['status']}): {r['motivo']}")
    return {"arredondamento": arredondamento, "achados": achados, "verificavel": verificavel, "alerta_generico": bool(achados["generico"]), "alerta": any(achados.values())}
