"""Evolução controlada (Fase 24-M): uma versão nova só é 'melhoria' com evidência reproduzível.

Critérios fixos (escritos antes de medir):
 1. passa MAIS cenários adversos do que a versão anterior;
 2. nenhuma regressão (cenário que a anterior passava e a nova falha);
 3. nenhuma divergência em dados limpos (mesmo sinal, status, objeções e texto que a versão anterior);
 4. a medição é repetível (duas execuções dão o mesmo resultado).
Respostas mais elaboradas NÃO contam: só os critérios acima. Nada é aplicado em produção.
"""
from __future__ import annotations

import hashlib
import inspect
from typing import Callable, Iterable

from palacio.mega_brain import centro_treinamento as T


def impressao(fn) -> str:
    try:
        return hashlib.sha256(inspect.getsource(fn).encode()).hexdigest()[:16]
    except (OSError, TypeError):
        return "indisponivel"


def _chave(r):
    return (r.signal.value, r.status, tuple(r.objections), r.summary)


def comparar(nome: str, antiga: Callable, nova: Callable, amostra_limpa: Iterable, cenarios=None) -> dict:
    cenarios = cenarios if cenarios is not None else T.cenarios()

    def rodar():
        return {c.id: T.avaliar(nome, f, c)["resultado"] for c in cenarios for f in [antiga]}, \
               {c.id: T.avaliar(nome, f, c)["resultado"] for c in cenarios for f in [nova]}

    a, n = rodar()
    a2, n2 = rodar()
    aplicaveis = [c.id for c in cenarios if a[c.id] != "nao_aplicavel"]
    ok = lambda d: sum(d[i] == "ok" for i in aplicaveis)  # noqa: E731
    regressoes = [i for i in aplicaveis if a[i] == "ok" and n[i] != "ok"]
    divergentes, total = 0, 0
    exemplos = []
    for ctx in amostra_limpa:
        try:
            ra, rn = antiga(ctx), nova(ctx)
        except Exception as exc:  # noqa: BLE001
            divergentes += 1
            exemplos.append(f"exceção: {type(exc).__name__}")
            total += 1
            continue
        total += 1
        if _chave(ra) != _chave(rn):
            divergentes += 1
            if len(exemplos) < 3:
                exemplos.append(f"{ra.summary[:60]!r} != {rn.summary[:60]!r}")
    repetivel = (a, n) == (a2, n2)
    melhoria = ok(n) > ok(a) and not regressoes and divergentes == 0 and repetivel
    return {"agente": nome, "versao_antiga": impressao(antiga), "versao_nova": impressao(nova),
            "cenarios_aplicaveis": len(aplicaveis), "ok_antes": ok(a), "ok_depois": ok(n),
            "corrigidos": [i for i in aplicaveis if a[i] != "ok" and n[i] == "ok"], "regressoes": regressoes,
            "amostra_limpa": total, "divergencias_em_dados_limpos": divergentes, "exemplos_divergencia": exemplos,
            "repetivel": repetivel, "melhoria": melhoria,
            "veredito": ("MELHORIA COMPROVADA" if melhoria else
                         "SEM DIFERENÇA MEDIDA" if ok(n) == ok(a) and not regressoes and divergentes == 0 else
                         "NÃO COMPROVADA (regressão, divergência ou não repetível)")}
