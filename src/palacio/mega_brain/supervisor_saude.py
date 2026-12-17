"""[SUPERADO na 24-N por palacio.resiliencia.monitor + alertas + supervisor_independente; mantido só para preservar o trabalho e seus testes]
Supervisor de saúde 24 h (Fase 24-M): máquina de estados EXPERIMENTAL e simulável.

    VPS 24 h -> SUPERVISOR -> {24 agentes, banco, APIs de IA} -> detecção de falhas
        sem falha -> segue (NORMAL)
        com falha -> MODO_SEGURO -> RECUPERAÇÃO LIMITADA -> NOVA VALIDAÇÃO -> ALERTA

Princípios:
- Tudo é injetado (sondas, ações de recuperação, canal de alerta): este módulo não abre rede, não reinicia serviços,
  não envia mensagens e não conhece credenciais. Em produção só poderia ser ligado com autorização do fundador.
- MODO_SEGURO só RESTRINGE: bloqueia novas entradas; proteções e saídas continuam. Nunca opera, nunca altera risco.
- Recuperação limitada: no máximo `max_tentativas` por componente, com espera crescente; esgotadas, ESCALADO
  (continua seguro e alerta). Volta a NORMAL somente após `validacoes_limpas` verificações limpas seguidas.
- Alertas deduplicados (mesmo problema não repete dentro de `silencio_s`) e sem segredos.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable

NORMAL, SEGURO, RECUPERANDO, ESCALADO = "NORMAL", "MODO_SEGURO", "RECUPERANDO", "ESCALADO"
SEGREDO = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|\b\d{8,10}:[A-Za-z0-9_-]{30,}|(?i:token|senha|password|chave|key)\s*[=:]\s*\S+)")


@dataclass
class Problema:
    componente: str      # agente:NOME | banco | ia | dados
    detalhe: str


@dataclass
class Sondas:
    """Cada sonda devolve uma lista de problemas (vazia = saudável). Exceção na sonda = problema (falha fechada)."""
    agentes: Callable[[], list[Problema]]
    banco: Callable[[], list[Problema]]
    ia: Callable[[], list[Problema]]
    dados: Callable[[], list[Problema]] = lambda: []


@dataclass
class Supervisor:
    sondas: Sondas
    recuperar: Callable[[str], bool]                     # tenta recuperar um componente; True se a ação foi feita
    alertar: Callable[[str], None]                       # canal de alerta (ex.: Telegram); injetado
    clock: Callable[[], float] = time.time
    max_tentativas: int = 3
    espera_base_s: float = 60.0
    validacoes_limpas: int = 2
    silencio_s: float = 900.0
    estado: str = NORMAL
    historico: list[dict] = field(default_factory=list)
    _tentativas: dict = field(default_factory=dict)
    _proxima: dict = field(default_factory=dict)
    _limpas: int = 0
    _alertado: dict = field(default_factory=dict)

    # ---- permissões decorrentes do estado
    @property
    def permitir_novas_entradas(self) -> bool:
        return self.estado == NORMAL

    def _medir(self) -> list[Problema]:
        out: list[Problema] = []
        for nome, sonda in (("agentes", self.sondas.agentes), ("banco", self.sondas.banco),
                            ("ia", self.sondas.ia), ("dados", self.sondas.dados)):
            try:
                out.extend(sonda())
            except Exception as exc:  # noqa: BLE001  a sonda quebrou: não se sabe que está saudável
                out.append(Problema(nome, f"sonda falhou: {type(exc).__name__}"))
        return out

    def _alerta(self, chave: str, texto: str) -> None:
        agora = self.clock()
        if agora - self._alertado.get(chave, -1e18) < self.silencio_s:
            return
        self._alertado[chave] = agora
        try:
            self.alertar(SEGREDO.sub("[oculto]", texto)[:500])
        except Exception:  # noqa: BLE001  falha de alerta nunca derruba o supervisor; fica no histórico
            self.historico.append({"t": agora, "evento": "alerta_falhou", "chave": chave})

    def verificar(self) -> dict:
        agora = self.clock()
        problemas = self._medir()
        antes = self.estado
        if not problemas:
            self._limpas += 1
            if self.estado != NORMAL and self._limpas >= self.validacoes_limpas:
                self.estado, self._tentativas, self._proxima = NORMAL, {}, {}
                self._alerta("retorno", "Saúde restabelecida: operação normal retomada após validação.")
            elif self.estado == RECUPERANDO:
                self.estado = SEGURO       # ainda validando: permanece restrito
        else:
            self._limpas = 0
            if self.estado == NORMAL:
                self.estado = SEGURO
            for p in problemas:
                self._alerta(f"{p.componente}:{p.detalhe}", f"FALHA em {p.componente}: {p.detalhe}. Modo seguro: sem novas entradas.")
            esgotados = 0
            for p in problemas:
                n = self._tentativas.get(p.componente, 0)
                if n >= self.max_tentativas:
                    esgotados += 1
                    continue
                if agora < self._proxima.get(p.componente, 0):
                    continue
                self._tentativas[p.componente] = n + 1
                self._proxima[p.componente] = agora + self.espera_base_s * 2 ** n
                try:
                    feito = self.recuperar(p.componente)
                except Exception as exc:  # noqa: BLE001
                    feito = False
                    self.historico.append({"t": agora, "evento": "recuperacao_falhou", "componente": p.componente,
                                           "erro": type(exc).__name__})
                self.historico.append({"t": agora, "evento": "recuperacao", "componente": p.componente,
                                       "tentativa": n + 1, "feito": feito})
                self.estado = RECUPERANDO
            if esgotados and esgotados == len({p.componente for p in problemas}):
                self.estado = ESCALADO
                self._alerta("escalado", "Recuperação automática esgotada: intervenção humana necessária. "
                                         "Sistema permanece em modo seguro.")
        if self.estado != antes:
            self.historico.append({"t": agora, "evento": "estado", "de": antes, "para": self.estado})
        return {"estado": self.estado, "problemas": [(p.componente, p.detalhe) for p in problemas],
                "permitir_novas_entradas": self.permitir_novas_entradas}


def sonda_agentes(estados: Callable[[], dict], esperados: tuple[str, ...], max_idade_s: float,
                  clock: Callable[[], float] = time.time) -> Callable[[], list[Problema]]:
    """estados() -> {agente: {"status": str, "ts": epoch_s}}. Ausente, parado ou em erro = problema."""
    def sonda() -> list[Problema]:
        e = estados()
        out = []
        for a in esperados:
            s = e.get(a)
            if s is None:
                out.append(Problema(f"agente:{a}", "sem registro"))
            elif clock() - s["ts"] > max_idade_s:
                out.append(Problema(f"agente:{a}", "parado (sem atividade recente)"))
            elif s["status"] == "erro":
                out.append(Problema(f"agente:{a}", "em erro"))
        return out
    return sonda
