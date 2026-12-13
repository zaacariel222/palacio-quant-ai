"""Fase 06 — experimento comparativo A/B/C/D (preparado; IA NÃO executada sem orçamento autorizado).

A. Estratégia matemática (posição do laboratório).
B. A + interpretação de IA.
C. A + IA + memória (lições e resultados anteriores da memória persistente).
D. A + conselho de agentes (votação determinística das famílias independentes; não usa IA).

Subordinação, garantida em código e testada:
- a IA só pode REDUZIR ou manter a posição da estratégia matemática (nunca aumentar, nunca abrir sozinha);
- o tamanho final ainda passa pelo motor de risco independente (o limite de posição é aplicado depois);
- a IA não define quantidade nem preço; responde só "manter" ou "reduzir" com justificativa.

Sem orçamento configurado (PALACIO_IA_ORCAMENTO_USD > 0 e PALACIO_IA_AUTORIZADO=sim), B e C ficam
"nao_executado". Nenhum resultado de modelo é inventado: o braço sem modelo não recebe números.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import numpy as np


class Interpreter(Protocol):
    name: str

    def review(self, context: dict) -> dict:
        """Devolve {'acao': 'manter'|'reduzir', 'fracao': 0..1, 'justificativa': str}."""


class NotAuthorized(RuntimeError):
    pass


@dataclass
class Budget:
    usd: float
    spent: float = 0.0

    @classmethod
    def from_env(cls) -> "Budget":
        if os.environ.get("PALACIO_IA_AUTORIZADO") != "sim":
            raise NotAuthorized("chamadas de IA não autorizadas (PALACIO_IA_AUTORIZADO != sim)")
        usd = float(os.environ.get("PALACIO_IA_ORCAMENTO_USD", "0") or 0)
        if usd <= 0:
            raise NotAuthorized("orçamento de IA não configurado (PALACIO_IA_ORCAMENTO_USD)")
        return cls(usd)

    def charge(self, usd: float) -> None:
        if self.spent + usd > self.usd:
            raise NotAuthorized(f"orçamento esgotado ({self.spent:.2f} de {self.usd:.2f} USD)")
        self.spent += usd


def subordinate(math_pos: np.ndarray, reviews: list[dict], max_position: float = 1.0) -> np.ndarray:
    """Aplica a revisão da IA: só reduz. Depois aplica o limite de posição (motor de risco)."""
    out = math_pos.astype(float).copy()
    for i, r in enumerate(reviews):
        if r.get("acao") == "reduzir":
            frac = min(1.0, max(0.0, float(r.get("fracao", 0.0))))
            out[i] = out[i] * frac
        # qualquer outra resposta (inclusive "aumentar" ou texto inválido) mantém a posição matemática
    return np.minimum(out, max_position)


def council(votes: list[np.ndarray], quorum: int) -> np.ndarray:
    """Braço D: conselho determinístico; comprado quando ao menos `quorum` membros votam comprado."""
    return (np.sum(votes, axis=0) >= quorum).astype(float)


def run_arm(arm: str, math_pos: np.ndarray, context_rows: list[dict], interpreter: Interpreter | None,
            memory_summary: dict | None = None) -> dict:
    if arm == "A":
        return {"braco": "A", "estado": "executado", "posicao": math_pos}
    if arm in ("B", "C"):
        if interpreter is None:
            return {"braco": arm, "estado": "nao_executado", "motivo": "nenhum modelo conectado/autorizado", "posicao": None}
        Budget.from_env()  # recusa antes de qualquer chamada se não houver autorização e orçamento
        rows = [dict(r, memoria=memory_summary) if arm == "C" else r for r in context_rows]
        reviews = [interpreter.review(r) for r in rows]
        return {"braco": arm, "estado": "executado", "modelo": interpreter.name, "posicao": subordinate(math_pos, reviews)}
    raise ValueError(arm)
