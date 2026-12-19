"""Dados do painel de evolução. Sem nota de inteligência: só contagens, com tamanho de amostra; sem dado = None."""
from __future__ import annotations

from collections import Counter

from palacio.coletivo.hierarquia import NIVEIS, PAPEIS
from palacio.coletivo.memoria import Memoria
from palacio.verificacao.protocolo import avaliar


def montar(mem: Memoria, ate: str, custos_usd: dict[str, float] | None = None, contagens: dict[str, dict] | None = None, repeticoes: dict[str, int] | None = None) -> list[dict]:
    custos_usd, contagens, repeticoes = custos_usd or {}, contagens or {}, repeticoes or {}
    conhecimento = mem.conhecimento(ate)
    erros = mem.erros(ate)
    origem_erro = {e["id"]: e["agente"] for e in erros}
    out = []
    for ag, p in PAPEIS.items():
        meus = [e for e in erros if e["agente"] == ag]
        meu_k = [k for k in conhecimento if origem_erro.get(k["erro"]) == ag]
        comp = avaliar(contagens.get(ag, {}), repeticoes.get(ag, 0))
        hist = mem.experiencias(ag, ate)
        out.append({"agente": ag, "nivel": p.nivel, "nome_nivel": NIVEIS[p.nivel], "especialidades": list(p.especialidades),
                    "historico": {"experiencias": len(hist), "erros": len(meus), "versoes": sorted({h["versao"] for h in hist})},
                    "competencia_funcional": None,
                    "competencia_analitica": "evidência insuficiente" if not contagens.get(ag) else ("atende" if comp["excelente"] else "não comprovada"),
                    "criterios": [{"criterio": c["criterio"], "n": c["n"], "veredito": c["veredito"]} for c in comp["criterios"]],
                    "erros_recorrentes": [{"categoria": c, "n": n} for c, n in Counter(e["categoria"] for e in meus).items() if n >= 2],
                    "licoes": [k["texto"] for k in meu_k if k["status"] == "validado"],
                    "melhorias_comprovadas": sum(k["status"] == "validado" for k in meu_k),
                    "conhecimentos_invalidados": sum(k["status"] == "invalidado" for k in meu_k),
                    "custo_usd": custos_usd.get(ag)})
    return out
