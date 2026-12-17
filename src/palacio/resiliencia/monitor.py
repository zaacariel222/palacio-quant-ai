"""Central de saúde individual e coletiva dos 24 agentes (Fase 24-N).

Princípios:
- O estado nasce de EXECUÇÕES observadas (início/fim, sucesso, erro, qualidade), nunca de "o processo está ligado".
- Agente sob demanda sem tarefa prevista é IDLE, não defeituoso.
- Sem nenhuma observação de um agente que deveria rodar: UNKNOWN (nunca HEALTHY por omissão).
- Estados: HEALTHY IDLE RUNNING DEGRADED RECOVERING BLOCKED OFFLINE UNKNOWN.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable

HEALTHY, IDLE, RUNNING, DEGRADED, RECOVERING, BLOCKED, OFFLINE, UNKNOWN = (
    "HEALTHY", "IDLE", "RUNNING", "DEGRADED", "RECOVERING", "BLOCKED", "OFFLINE", "UNKNOWN")
ESTADOS = (HEALTHY, IDLE, RUNNING, DEGRADED, RECOVERING, BLOCKED, OFFLINE, UNKNOWN)

# Execução por ciclo do pipeline (≈ 2 reuniões/hora na produção observada em 14–17/12/2026: 162 em ≈ 80 h).
# Parâmetro configurável; não é afirmação sobre o agendador real.
CICLO_S = 1800.0


@dataclass(frozen=True)
class Perfil:
    tipo: str                     # "ciclo" (agendado a cada ciclo) | "oportunidade" (sob demanda) 
    intervalo_s: float | None     # frequência esperada; None = sem agenda
    dependencias: tuple[str, ...]
    critico: bool = False         # falha torna o sistema não confiável (patrimônio, integridade, supervisão, risco)
    usa_ia: bool = False


def _p(tipo, deps, critico=False, ia=False):
    return Perfil(tipo, CICLO_S if tipo == "ciclo" else None, tuple(deps), critico, ia)


INVENTARIO: dict[str, Perfil] = {
    "ATLAS": _p("ciclo", ["dados_mercado"]), "VISION": _p("ciclo", ["dados_mercado"]),
    "TREND": _p("ciclo", ["dados_mercado"]), "VOLUME": _p("ciclo", ["dados_mercado"]),
    "FLOW": _p("ciclo", ["dados_mercado"]), "LEVELS": _p("ciclo", ["dados_mercado"]),
    "EINSTEIN": _p("ciclo", ["dados_mercado"]), "CHRONOS": _p("ciclo", ["dados_mercado"]),
    "MULTIVERSE": _p("ciclo", ["dados_mercado"]), "NEURAL": _p("ciclo", ["dados_mercado"]),
    "LEVIATHAN": _p("ciclo", ["fonte_onchain"]), "MACRO": _p("ciclo", ["fonte_macro"]),
    "ORACLE": _p("ciclo", ["noticias", "api_ia"], ia=True), "PULSE": _p("ciclo", ["noticias", "api_ia"], ia=True),
    "SENTINEL": _p("ciclo", ["dados_mercado"], critico=True),
    "GUARDIAN": _p("ciclo", ["banco", "dados_mercado"], critico=True),
    "CAPITAL": _p("ciclo", ["banco", "dados_mercado"], critico=True),
    "SHIELD": _p("ciclo", ["banco", "dados_mercado"], critico=True),
    "EXECUTOR": _p("ciclo", ["banco"], critico=True), "AUDITOR": _p("ciclo", ["banco"], critico=True),
    "SUPERVISOR": _p("oportunidade", ["api_ia"], ia=True), "CHALLENGER": _p("oportunidade", ["api_ia"], ia=True),
    "STRATEGIST": _p("oportunidade", ["api_ia"], ia=True), "MAGNUS": _p("oportunidade", ["api_ia"], ia=True),
}
assert len(INVENTARIO) == 24


@dataclass
class Registro:
    agente: str
    ultima_execucao: float | None = None
    ultimo_sucesso: float | None = None
    ultimo_erro: float | None = None
    ultimo_erro_texto: str | None = None
    erros_consecutivos: int = 0
    duracao_ms: float | None = None
    tokens_hoje: int = 0
    qualidade: str | None = None          # status da última resposta: ok | sem_dados | erro | formato_invalido ...
    executando_desde: float | None = None
    recuperando: bool = False
    execucoes: int = 0
    falhas: int = 0


@dataclass
class Central:
    clock: Callable[[], float] = time.time
    tolerancia: float = 1.5               # atraso aceitável, em múltiplos do intervalo, antes de DEGRADED
    limite_erros: int = 3                 # erros consecutivos para DEGRADED
    timeout_execucao_s: float = 600.0     # execução "em andamento" há mais que isso = travada (DEGRADED)
    registros: dict[str, Registro] = field(default_factory=lambda: {a: Registro(a) for a in INVENTARIO})
    dependencias: dict[str, bool] = field(default_factory=dict)       # nome -> disponível (True) / indisponível
    bloqueados: set[str] = field(default_factory=set)                  # disjuntor aberto / isolado
    historico: deque = field(default_factory=lambda: deque(maxlen=1000))      # limitado: sem crescimento ilimitado

    # ---- entradas (observações)
    def inicio(self, agente: str) -> None:
        r = self.registros[agente]
        r.executando_desde = self.clock()

    def fim(self, agente: str, ok: bool, duracao_ms: float = 0.0, tokens: int = 0, qualidade: str = "ok",
            erro: str | None = None) -> None:
        r, t = self.registros[agente], self.clock()
        r.ultima_execucao, r.duracao_ms, r.executando_desde = t, duracao_ms, None
        r.tokens_hoje += max(0, int(tokens))
        r.qualidade, r.execucoes = qualidade, r.execucoes + 1
        if ok and qualidade == "ok":
            r.ultimo_sucesso, r.erros_consecutivos, r.recuperando = t, 0, False
        else:
            r.ultimo_erro, r.ultimo_erro_texto = t, (erro or qualidade)[:200]
            r.erros_consecutivos += 1
            r.falhas += 1

    def dependencia(self, nome: str, disponivel: bool) -> None:
        if self.dependencias.get(nome, True) != disponivel:
            self.historico.append({"t": self.clock(), "dependencia": nome, "disponivel": disponivel})
        self.dependencias[nome] = disponivel

    def recuperando(self, agente: str, valor: bool = True) -> None:
        self.registros[agente].recuperando = valor

    def isolar(self, agente: str, valor: bool = True) -> None:
        (self.bloqueados.add if valor else self.bloqueados.discard)(agente)

    def virar_dia(self) -> None:
        for r in self.registros.values():
            r.tokens_hoje = 0

    # ---- classificação
    def indisponiveis(self, agente: str) -> list[str]:
        return [d for d in INVENTARIO[agente].dependencias if not self.dependencias.get(d, True)]

    def proxima_execucao(self, agente: str) -> float | None:
        p, r = INVENTARIO[agente], self.registros[agente]
        if p.intervalo_s is None or r.ultima_execucao is None:
            return None
        return r.ultima_execucao + p.intervalo_s

    def estado(self, agente: str) -> str:
        p, r, agora = INVENTARIO[agente], self.registros[agente], self.clock()
        if agente in self.bloqueados or self.indisponiveis(agente):
            return BLOCKED
        if r.recuperando:
            return RECOVERING
        if r.executando_desde is not None:
            return DEGRADED if agora - r.executando_desde > self.timeout_execucao_s else RUNNING
        if p.tipo == "oportunidade":
            if r.ultima_execucao is None:
                return IDLE                    # nunca foi chamado: não há tarefa prevista, não é defeito
            if r.erros_consecutivos >= self.limite_erros or r.qualidade not in ("ok", None):
                return DEGRADED
            return IDLE if r.ultimo_sucesso is not None else DEGRADED
        if r.ultima_execucao is None:
            return UNKNOWN                     # deveria rodar e nada foi observado
        atraso = agora - (r.ultima_execucao + p.intervalo_s)
        if atraso > 3 * p.intervalo_s:
            return OFFLINE
        if atraso > (self.tolerancia - 1) * p.intervalo_s or r.erros_consecutivos >= self.limite_erros:
            return DEGRADED
        if r.qualidade not in ("ok", None) or r.ultimo_sucesso is None or r.ultimo_sucesso < r.ultima_execucao:
            return DEGRADED
        return HEALTHY

    def ficha(self, agente: str) -> dict:
        r, p = self.registros[agente], INVENTARIO[agente]
        return {"agente": agente, "tipo": p.tipo, "estado": self.estado(agente), "ultima_execucao": r.ultima_execucao,
                "ultimo_sucesso": r.ultimo_sucesso, "ultimo_erro": r.ultimo_erro, "ultimo_erro_texto": r.ultimo_erro_texto,
                "erros_consecutivos": r.erros_consecutivos, "duracao_ms": r.duracao_ms,
                "proxima_execucao_esperada": self.proxima_execucao(agente), "dependencias_indisponiveis": self.indisponiveis(agente),
                "tokens_hoje": r.tokens_hoje, "em_recuperacao": r.recuperando, "qualidade_ultima_resposta": r.qualidade,
                "critico": p.critico}

    def painel(self) -> dict[str, dict]:
        return {a: self.ficha(a) for a in INVENTARIO}

    def coletivo(self) -> dict:
        est = {a: self.estado(a) for a in INVENTARIO}
        contagem = {e: sum(1 for v in est.values() if v == e) for e in ESTADOS}
        ruins = {a: s for a, s in est.items() if s in (DEGRADED, BLOCKED, OFFLINE, UNKNOWN, RECOVERING)}
        criticos_ruins = [a for a in ruins if INVENTARIO[a].critico]
        if criticos_ruins:
            nivel = "NAO_CONFIAVEL"
        elif ruins:
            nivel = "DEGRADADO"
        else:
            nivel = "SAUDAVEL"
        return {"nivel": nivel, "contagem": contagem, "problemas": ruins, "criticos_com_problema": criticos_ruins,
                "permitir_novas_entradas": nivel == "SAUDAVEL",
                "disponibilidade_observada": round(sum(1 for v in est.values() if v in (HEALTHY, IDLE, RUNNING)) / 24, 4)}
