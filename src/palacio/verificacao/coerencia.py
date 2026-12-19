"""Verificador de coerência entre a conclusão ("resposta") e o que o próprio agente escreveu. HEURÍSTICO: só levanta suspeitas.

Métodos:
  numero  — a justificativa calcula um resultado que não é a resposta (e a resposta não aparece em nenhum resultado calculado);
  veredito — "VALIDO" com texto afirmando falha, ou "FALHA" com texto afirmando que não há falha;
  estrutura — abstenção com resposta (ver validador).
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

from palacio.verificacao import matematica as M
from palacio.verificacao.validador import validar

_FALHA = r"\b(falha|falho|incorret[oa]|errad[oa]|fals[oa]|invalid[oa]|nao procede|nao se sustenta|nao (?:e )?valid[oa])\b"
_SEM_FALHA = r"\b(nao (?:ha|existe|apresenta) (?:nenhum[a]? )?(?:falha|erro)|sem (?:falhas?|erros?)|(?:argumento|raciocinio) (?:e )?(?:valido|correto)|todos os passos (?:estao )?corretos)\b"


def _simples(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def _numero(obj: dict, prosa: str) -> str | None:
    r = obj.get("resposta")
    if isinstance(r, bool) or not isinstance(r, (int, float)):
        return None
    alvo = Decimal(str(r))
    finais = []
    for m in M._TRECHO.finditer(M.normalizar(prosa)):
        lados = [s.strip() for s in re.split(r"[=≈]", m.group(0))]
        if len(lados) > 1 and M.avaliar(lados[-1]) and not M.avaliar(lados[-1])[0]["literal"]:
            lados = lados[:-1]
        if len(lados) > 1 and M.avaliar(lados[-1]) and any(M.avaliar(x) and not M.avaliar(x)[0]["literal"] for x in lados[:-1]):
            finais.append(M.avaliar(lados[-1]))
    if not finais:
        return None
    for leituras in finais:
        for v in leituras:
            tol = Decimal("0.5").scaleb(-(v["casas"] or 0))
            if min(abs(v["valor"] - alvo), abs(v["valor"] * 100 - alvo) if v["percentual"] else abs(v["valor"] - alvo)) <= tol:
                return None
    return f"resposta {r} não coincide com nenhum resultado calculado no texto (último: {finais[-1][0]['valor'].normalize()})"


def _veredito(obj: dict, prosa: str) -> str | None:
    r = obj.get("resposta")
    if not isinstance(r, str):
        return None
    r, t = _simples(r).strip(), _simples(prosa)
    nega = re.search(_SEM_FALHA, t)
    afirma = re.search(_FALHA, re.sub(_SEM_FALHA, " ", t))
    if r == "valido" and afirma:
        return f"resposta VALIDO, mas o texto afirma falha ('{afirma.group(0)}')"
    if r == "falha" and nega and not afirma:
        return f"resposta FALHA, mas o texto afirma que não há falha ('{nega.group(0)}')"
    return None


def verificar(texto: str) -> list[dict]:
    """Suspeitas de incoerência numa resposta bruta."""
    v = validar(texto)
    obj = v["objeto"]
    if obj is None:
        return []
    prosa = " . ".join(str(obj.get(k, "")) for k in ("justificativa", "obs"))
    out = [{"metodo": m, "motivo": x} for m, x in (("numero", _numero(obj, prosa)), ("veredito", _veredito(obj, prosa))) if x]
    if "abstencao_com_resposta" in v["problemas"]:
        out.append({"metodo": "estrutura", "motivo": "abstencao=true com resposta preenchida"})
    return out
