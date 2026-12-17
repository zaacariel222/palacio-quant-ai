"""Supervisor independente (Fase 24-N): avalia sinais de saúde que o próprio pipeline NÃO consegue ver.

Proposta complementar à supervisão existente da VPS; roda em processo separado quando (e se) for autorizado. Aqui é só lógica pura:
as sondas são injetadas e as de máquina local (disco/memória) são somente leitura. Não instala nada, não contrata nada.
Monitoramento externo (fora da VPS): ver docs/fase-24n/PLANO_DE_IMPLANTACAO.md — modelo "heartbeat" (a VPS envia um sinal; se parar, alguém de fora avisa).
"""
from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass, field
from typing import Callable

from palacio.resiliencia import monitor as M


@dataclass(frozen=True)
class Achado:
    codigo: str
    gravidade: str            # INFO | ATENCAO | CRITICO
    detalhe: str


@dataclass
class Sondas:
    disco_usado: Callable[[], float | None]                      # fração 0..1; None = não foi possível medir
    memoria_usada: Callable[[], float | None]
    backup_idade_s: Callable[[], float | None]
    fila_pendente: Callable[[], int | None]
    conexoes_falhando: Callable[[], int | None]                  # dependências com falha de conexão
    heartbeats_monitores: Callable[[], dict[str, float]]         # nome do monitor -> último batimento (epoch)


@dataclass
class Limites:
    disco: float = 0.85
    memoria: float = 0.90
    backup_max_s: float = 26 * 3600
    fila_max: int = 100
    monitor_mudo_s: float = 900
    erros_repetidos: int = 5
    indisponibilidade_longa_s: float = 3600
    saida_identica: int = 6


@dataclass
class Independente:
    central: M.Central
    sondas: Sondas
    limites: Limites = field(default_factory=Limites)
    ciclos_esperados: Callable[[], int] = lambda: 0
    ciclos_concluidos: Callable[[], int] = lambda: 0
    saidas_recentes: Callable[[], dict[str, list[str]]] = lambda: {}
    clock: Callable[[], float] = time.time
    _fora_desde: dict = field(default_factory=dict)

    def verificar(self) -> list[Achado]:
        a: list[Achado] = []
        t, L = self.clock(), self.limites
        for ag, r in self.central.registros.items():
            e = self.central.estado(ag)
            if r.executando_desde is not None and t - r.executando_desde > self.central.timeout_execucao_s:
                a.append(Achado("processo_travado", "CRITICO", f"{ag} em execução há {t - r.executando_desde:.0f}s"))
            if r.erros_consecutivos >= L.erros_repetidos:
                a.append(Achado("erro_repetitivo", "ATENCAO", f"{ag}: {r.erros_consecutivos} erros seguidos ({r.ultimo_erro_texto})"))
            if e in (M.OFFLINE, M.BLOCKED, M.UNKNOWN):
                self._fora_desde.setdefault(ag, t)
                if t - self._fora_desde[ag] > L.indisponibilidade_longa_s:
                    a.append(Achado("indisponibilidade_prolongada", "CRITICO", f"{ag} {e} há {(t - self._fora_desde[ag]) / 3600:.1f} h"))
            else:
                self._fora_desde.pop(ag, None)
        for ag, saidas in self.saidas_recentes().items():
            if len(saidas) >= L.saida_identica and len(set(saidas[-L.saida_identica:])) == 1 and self.central.estado(ag) == M.HEALTHY:
                a.append(Achado("agente_silenciosamente_defeituoso", "ATENCAO", f"{ag} 'saudável' mas com a mesma saída {L.saida_identica}× seguidas"))
        perdidos = self.ciclos_esperados() - self.ciclos_concluidos()
        if perdidos > 1:
            a.append(Achado("ciclos_perdidos", "CRITICO", f"{perdidos} ciclos esperados e não concluídos"))
        for nome, sonda, lim, fmt in (("disco", self.sondas.disco_usado, L.disco, "{:.0%}"), ("memoria", self.sondas.memoria_usada, L.memoria, "{:.0%}")):
            v = sonda()
            if v is None:
                a.append(Achado(f"{nome}_nao_verificado", "ATENCAO", f"{nome}: sonda sem resposta (NÃO VERIFICADO)"))
            elif v >= lim:
                a.append(Achado(f"{nome}_excessivo", "CRITICO", f"{nome} em {fmt.format(v)}"))
        b = self.sondas.backup_idade_s()
        if b is None or b > L.backup_max_s:
            a.append(Achado("backup_falhou", "CRITICO", "backup ausente ou velho" if b is None else f"último backup há {b / 3600:.1f} h"))
        f = self.sondas.fila_pendente()
        if f is not None and f > L.fila_max:
            a.append(Achado("fila_acumulada", "ATENCAO", f"{f} itens pendentes"))
        c = self.sondas.conexoes_falhando()
        if c:
            a.append(Achado("falha_de_conexao", "ATENCAO", f"{c} dependência(s) sem conexão"))
        for nome, ts in self.sondas.heartbeats_monitores().items():
            if t - ts > L.monitor_mudo_s:
                a.append(Achado("monitor_mudo", "CRITICO", f"monitor '{nome}' sem batimento há {(t - ts) / 60:.0f} min"))
        if not self.sondas.heartbeats_monitores():
            a.append(Achado("monitor_mudo", "CRITICO", "nenhum batimento de monitor registrado (o vigia dos vigias está cego)"))
        return a


def sondas_locais(caminho_disco: str = "/") -> tuple[Callable[[], float | None], Callable[[], float | None]]:
    """Sondas SOMENTE LEITURA da máquina onde rodam. Sem /proc/meminfo (Windows) a memória é NÃO VERIFICADA (None)."""
    def disco() -> float | None:
        try:
            u = shutil.disk_usage(caminho_disco)
            return u.used / u.total
        except OSError:
            return None

    def memoria() -> float | None:
        try:
            info = dict(l.split(":", 1) for l in open("/proc/meminfo", encoding="utf-8").read().splitlines() if ":" in l)
            tot, disp = (int(info[k].split()[0]) for k in ("MemTotal", "MemAvailable"))
            return 1 - disp / tot
        except (OSError, KeyError, ValueError):
            return None
    return disco, memoria
