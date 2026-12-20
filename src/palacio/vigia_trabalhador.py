"""Trabalhador vivo que parou de trabalhar: detectar, reiniciar com limite e registrar.

O processo só se encerra (o Docker o recria); nenhuma ordem é reenviada daqui. O que estava em voo fica gravado antes
do envio e é conciliado na volta (ordem sem resposta continua bloqueada até confirmação segura).

Limites: no máximo 3 reinícios por hora e 6 por dia, com espera crescente. Estourado o limite, o processo NÃO se
reinicia mais (evita ciclo infinito): registra, bloqueia compras e pede uma pessoa.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from pathlib import Path
from typing import Callable

from palacio.autonomo.incidentes import MemoriaIncidentes

log = logging.getLogger(__name__)
# segundos sem progresso. O ciclo principal mantém o prazo antigo; a thread do stop-loss tem prazo curto.
PRAZOS = {"ciclo": 900, "vigilancia": 300}
ESPERAS = (0, 60, 300)  # antes do 1º, 2º e 3º reinício na mesma hora
MAX_HORA, MAX_DIA = len(ESPERAS), 6
AGENTE, CAUSA = "trabalhador", "sem_progresso"


def caminho_incidentes(env=None) -> Path:
    return Path((os.environ if env is None else env).get("PALACIO_INCIDENTES_DB") or "data/incidentes.db")


def abrir_memoria(env=None, clock=time.time) -> MemoriaIncidentes:
    try:
        caminho = caminho_incidentes(env)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        return MemoriaIncidentes(caminho, clock)
    except Exception:  # sem disco não há histórico, mas o vigia continua
        log.exception("não foi possível abrir o registro de incidentes; usando memória (o limite não sobrevive)")
        return MemoriaIncidentes(":memory:", clock)


class Vigia:
    def __init__(self, memoria: MemoriaIncidentes, escalar: Callable[[str], None], versao: str = "",
                 clock=time.time, monotonico=time.monotonic):
        self.mem, self.escalar, self.versao, self.clock, self.monotonico = memoria, escalar, versao, clock, monotonico
        self.detectado: float | None = None
        self.incidente: int | None = None
        self.desistiu = False
        self._avisado = 0.0

    def reinicios(self, janela_s: float) -> int:
        return self.mem.db.execute("SELECT COUNT(*) FROM tentativas WHERE procedimento='reiniciar_processo' AND "
                                   "resultado='ok' AND em>?", (self.clock() - janela_s,)).fetchone()[0]

    def _anotar(self, procedimento: str, resultado: str, detalhe: str) -> None:
        try:
            if self.incidente is None:
                self.incidente = self.mem.abrir(AGENTE, detalhe, CAUSA, "CRITICA", self.versao)
            self.mem.tentativa(self.incidente, procedimento, resultado, 0, detalhe)
        except Exception:
            log.exception("falha ao registrar o incidente")

    def passo(self, progresso: dict[str, float]) -> str:
        """`progresso`: nome -> instante monotônico do último avanço. Devolve ok | aguardar | reiniciar | desistiu."""
        agora = self.monotonico()
        parados = sorted(n for n, t in progresso.items() if agora - t > PRAZOS[n])
        if not parados:
            if self.detectado is not None:  # voltou sozinho durante a espera
                self._anotar("observar", "ok", "voltou a progredir")
                self.detectado = self.incidente = None
            return "ok"
        motivo = "sem progresso: " + ", ".join(parados)
        if self.detectado is None:
            self.detectado = agora
            self._anotar("detectar", "recusado", motivo)
        na_hora = self.reinicios(3600)
        if self.desistiu or na_hora >= MAX_HORA or self.reinicios(86_400) >= MAX_DIA:
            if not self.desistiu or agora - self._avisado >= 900:
                self._avisado = agora
                texto = f"Trabalhador {motivo}. Limite de reinícios atingido: precisa de uma pessoa."
                self._anotar("escalar", "falhou", texto)
                log.critical(texto)
                self.escalar(texto)
            self.desistiu = True
            return "desistiu"
        if agora - self.detectado < ESPERAS[na_hora]:
            return "aguardar"
        self._anotar("reiniciar_processo", "ok", motivo)
        log.critical("trabalhador %s; encerrando para reinício automático (%d na última hora)", motivo, na_hora + 1)
        return "reiniciar"


def escalar_no_servico(service) -> Callable[[str], None]:
    """Bloqueia compras e deixa o aviso onde o painel e o Telegram leem. Em thread: o travado pode ser o banco."""
    def gravar(texto: str) -> None:
        try:
            service.store.put("halt", True)
            service.store.beat("vigia", "error", texto)
        except Exception:
            log.exception("não foi possível gravar a escalada no banco")

    def escalar(texto: str) -> None:
        threading.Thread(target=gravar, args=(texto,), daemon=True, name="escalada").start()
    return escalar
