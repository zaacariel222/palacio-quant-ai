"""ORACLE/PULSE blindados (Fase 24-N): envolve `mega_brain.oracle_otimizado.OracleOtimizado` com
validação de entrada, orçamento diário E mensal, estado degradado explícito, respostas malformadas e recuperação após falha transitória.

Regras: nunca fabrica análise; nunca apresenta análise antiga como atual (cada resposta diz a idade); nunca contorna limite.
Nenhuma chamada de rede aqui: o analisador é injetado (nos testes, simulado).
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from palacio.mega_brain.oracle_otimizado import OracleOtimizado, OrcamentoDistribuido
from palacio.resiliencia.recuperacao import ErroTransitorio, ErroPermanente, Disjuntor

OK, DEGRADADO, SEM_DADOS = "OK", "DEGRADADO", "SEM_DADOS"


def itens_validos(itens) -> tuple[list[dict], list[str]]:
    """Mantém só manchetes com título e data ISO válidas; devolve também os motivos de descarte."""
    bons, motivos = [], []
    if not isinstance(itens, list):
        return [], ["entrada não é lista"]
    for i in itens:
        if not isinstance(i, dict) or not str(i.get("title", "")).strip():
            motivos.append("manchete sem título")
            continue
        try:
            datetime.fromisoformat(i["published_at"])
        except (KeyError, ValueError, TypeError):
            motivos.append("data de publicação inválida")
            continue
        bons.append(i)
    return bons, motivos


def analise_bem_formada(r) -> bool:
    return isinstance(r, dict) and isinstance(r.get("summary"), str) and r["summary"].strip() != "" \
        and r.get("signal") in ("BUY", "SELL", "WAIT") and isinstance(r.get("uncertainties", []), (list, tuple))


@dataclass
class OrcamentoMensal:
    tokens_mes: int
    clock: Callable[[], float] = time.time
    _mes: str | None = None
    usados: int = 0

    def _virar(self):
        m = datetime.fromtimestamp(self.clock(), timezone.utc).strftime("%Y-%m")
        if m != self._mes:
            self._mes, self.usados = m, 0

    def pode(self, estimativa: int) -> bool:
        self._virar()
        return self.usados + estimativa <= self.tokens_mes

    def registrar(self, tokens: int) -> None:
        self._virar()
        self.usados += max(0, int(tokens))

    def exportar(self) -> dict:
        self._virar()
        return {"mes": self._mes, "usados": self.usados}

    def importar(self, e: dict) -> None:
        self._virar()
        if e.get("mes") == self._mes:
            self.usados = int(e["usados"])


@dataclass
class OracleBlindado:
    nucleo: OracleOtimizado
    mensal: OrcamentoMensal
    consumo_por_agente: dict = field(default_factory=lambda: {"ORACLE": 0, "PULSE": 0})
    estado: str = SEM_DADOS
    motivo: str = "nenhuma atualização ainda"
    ultima_atualizacao_ok: float | None = None
    descartes: list = field(default_factory=list)
    _trava: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)

    def atualizar(self, itens, agora: float | None = None) -> dict:
        with self._trava:            # 24-P: serializa a contabilização (sem isso, duas threads somavam o mesmo gasto duas vezes)
            return self._atualizar(itens, agora)

    def _atualizar(self, itens, agora: float | None = None) -> dict:
        bons, motivos = itens_validos(itens)
        self.descartes = motivos
        if not bons:
            self.estado, self.motivo = SEM_DADOS, "sem manchetes válidas" + (f" ({'; '.join(sorted(set(motivos)))})" if motivos else "")
            return self.situacao(agora)
        m0 = dict(self.nucleo.metricas)
        if not self.mensal.pode(self.nucleo.estimativa.lote(min(len(bons), self.nucleo.max_itens))):
            self.estado, self.motivo = DEGRADADO, "orçamento mensal esgotado: sem nova chamada; nada fabricado"
            return self.situacao(agora)
        try:
            r = self.nucleo.atualizar(bons)
        except Exception as exc:  # noqa: BLE001
            self.estado, self.motivo = DEGRADADO, f"falha ao atualizar ({type(exc).__name__}); nada fabricado"
            return self.situacao(agora)
        gasto = self.nucleo.metricas["tokens"] - m0["tokens"]
        if gasto > 0:
            self.mensal.registrar(gasto)
            self.consumo_por_agente["ORACLE"] += gasto
        motivo = r.get("motivo")
        if motivo:
            self.estado, self.motivo = DEGRADADO, f"{motivo}; análises por regras, não apresentadas como IA"
        else:
            self.estado, self.motivo, self.ultima_atualizacao_ok = OK, "análises em dia", agora
        return self.situacao(agora)

    def situacao(self, agora: float | None = None) -> dict:
        idade = None if self.ultima_atualizacao_ok is None or agora is None else agora - self.ultima_atualizacao_ok
        return {"estado": self.estado, "motivo": self.motivo, "idade_da_ultima_atualizacao_ok_s": idade,
                "descartes": len(self.descartes), "consumo_por_agente": dict(self.consumo_por_agente),
                "mes": self.mensal.exportar()}
