"""Central de autorrecuperação (Fase 24-O): diagnóstico determinístico, procedimentos VERDES com limites, validação, reversão e registro.

Fluxo: sintoma -> diagnóstico (causa, gravidade, dependentes) -> memória (já falhou?) -> autorização (nível) -> procedimento limitado
-> validação posterior -> (falhou? reverte) -> registro -> se não resolver: escalona (engenheiro em sandbox ou humano). Sem IA nas tarefas rotineiras."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from palacio.autonomo import niveis
from palacio.autonomo.incidentes import MemoriaIncidentes
from palacio.resiliencia import monitor as M


@dataclass(frozen=True)
class Sintoma:
    agente: str
    estado: str
    erro: str = ""
    dependencia: str | None = None
    qualidade: str | None = None


@dataclass(frozen=True)
class Diagnostico:
    causa: str
    gravidade: str                     # BAIXA | MEDIA | ALTA | CRITICA
    procedimento: str | None           # id do runbook; None = causa desconhecida
    afetados: tuple[str, ...]          # agentes que dependem do mesmo componente (NÃO são reiniciados)


def afetados_por(dependencia: str | None, agente: str) -> tuple[str, ...]:
    if not dependencia:
        return ()
    return tuple(sorted(a for a, p in M.INVENTARIO.items() if dependencia in p.dependencias and a != agente))


def diagnosticar(s: Sintoma) -> Diagnostico:
    e = (s.erro or "").lower()
    if s.dependencia:
        grave = "CRITICA" if s.dependencia in ("banco", "dados_mercado") else "MEDIA"
        return Diagnostico(f"dependencia_indisponivel:{s.dependencia}", grave, "reconectar_dependencia", afetados_por(s.dependencia, s.agente))
    if s.qualidade == "tokens" or "cota" in e or "quota" in e or "orçamento" in e:
        return Diagnostico("cota_esgotada", "MEDIA", "modo_degradado_ate_virada", ())
    if s.qualidade == "formato_invalido" or "malformad" in e or "json" in e:
        return Diagnostico("resposta_malformada", "BAIXA", "reexecutar_ciclo_idempotente", ())
    if any(m in e for m in ("timeout", "temporar", "connection", "http 5", "http 429", "overload", "sobrecarga", "falha de rede")):   # 24-P: 5xx/429 também são transitórios
        return Diagnostico("falha_transitoria", "BAIXA", "reexecutar_ciclo_idempotente", ())
    if "checkpoint" in e or "arquivo incompleto" in e or "corrompid" in e:
        return Diagnostico("estado_corrompido", "ALTA", "restaurar_checkpoint", ())
    if s.qualidade == "dados_invalidos" or "dados inv" in e:
        return Diagnostico("dados_invalidos", "ALTA", "bloquear_decisoes", ())
    return Diagnostico("causa_desconhecida", "ALTA", None, ())


@dataclass
class Procedimento:
    id: str
    operacao: str                          # chave do catálogo de níveis (precisa ser VERDE)
    max_tentativas: int
    acao: Callable[[Sintoma], None]
    validar: Callable[[Sintoma], bool]
    reverter: Callable[[Sintoma], None]
    espera_base_s: float = 30.0


@dataclass
class Resultado:
    incidente: int
    diagnostico: Diagnostico
    resolvido: bool
    escalonado: str | None                 # None | "engenheiro" | "humano"
    tentativas: int
    motivo: str
    duracao_s: float


class Autorrecuperacao:
    def __init__(self, memoria: MemoriaIncidentes, procedimentos: list[Procedimento], versao_codigo: str, *, parada=None,
                 alertar: Callable[[str], None] = lambda m: None, clock: Callable[[], float] = time.time,
                 dormir: Callable[[float], None] = lambda s: None, max_simultaneas: int = 3):
        self.mem, self.proc = memoria, {p.id: p for p in procedimentos}
        self.versao, self.parada, self.alertar, self.clock, self.dormir = versao_codigo, parada, alertar, clock, dormir
        self.max_simultaneas, self.em_recuperacao = max_simultaneas, set()
        self.isolados: set[str] = set()

    def tratar(self, s: Sintoma) -> Resultado:
        t0 = self.clock()
        d = diagnosticar(s)
        inc = self.mem.abrir(s.agente, f"{s.estado} {s.erro} {s.qualidade or ''}".strip(), d.causa, d.gravidade, self.versao)
        sig = self.mem.assinatura(s.agente, d.causa)

        def fim(ok, esc, n, motivo):
            return Resultado(inc, d, ok, esc, n, motivo, self.clock() - t0)

        if self.parada is not None and self.parada.acionada():
            self.mem.tentativa(inc, "-", "recusado", 0, "parada de emergência acionada")
            return fim(False, "humano", 0, "parada de emergência acionada: nenhuma ação autônoma")
        if d.causa == "cota_esgotada":                      # aumentar orçamento é VERMELHO: o sistema só degrada e espera a virada do dia
            self.mem.tentativa(inc, "modo_degradado_ate_virada", "recusado", 0, "cota esgotada: sem ação autônoma possível")
            self.alertar(f"{s.agente}: cota esgotada; análises por regras até a virada do dia (orçamento não será aumentado)")
            return fim(False, "aguardar_virada_do_dia", 0, "cota esgotada: modo degradado; nenhuma ação autônoma pode resolver")
        if d.procedimento is None or d.procedimento not in self.proc:
            self.mem.tentativa(inc, d.procedimento or "-", "recusado", 0, "sem procedimento conhecido")
            self.alertar(f"causa desconhecida em {s.agente}: escalonando")
            return fim(False, "engenheiro", 0, "causa desconhecida: caso para o engenheiro em sandbox (nível AMARELO)")
        p = self.proc[d.procedimento]
        try:
            niv = niveis.autorizar(p.operacao, s.agente, parada=self.parada)
            assert niv == niveis.VERDE
        except (niveis.Negado, AssertionError) as exc:
            self.mem.tentativa(inc, p.id, "recusado", 0, str(exc))
            return fim(False, "humano", 0, f"procedimento fora do nível VERDE: {exc}")
        if self.mem.falhou_antes(sig, p.id, self.versao):
            self.mem.tentativa(inc, p.id, "recusado", 0, "já falhou nas mesmas condições nesta versão")
            return fim(False, "humano", 0, "procedimento já falhou antes nas mesmas condições; não repete")
        if len(self.em_recuperacao) >= self.max_simultaneas and s.agente not in self.em_recuperacao:
            self.mem.tentativa(inc, p.id, "recusado", 0, "falhas simultâneas demais")
            self.alertar("muitas falhas simultâneas: modo seguro, sem recuperações em cascata")
            return fim(False, "humano", 0, "falhas simultâneas acima do limite: possível causa comum; intervenção humana")
        self.em_recuperacao.add(s.agente)
        self.isolados.add(s.agente)                          # isola o defeituoso; os dependentes NÃO são tocados
        try:
            for n in range(1, p.max_tentativas + 1):
                ti = self.clock()
                try:
                    p.acao(s)
                    ok = bool(p.validar(s))
                except Exception as exc:  # noqa: BLE001
                    ok, detalhe = False, f"{type(exc).__name__}"
                else:
                    detalhe = "validação posterior ok" if ok else "validação posterior falhou"
                if ok:
                    self.mem.tentativa(inc, p.id, "ok", self.clock() - ti, detalhe)
                    self.isolados.discard(s.agente)
                    return fim(True, None, n, detalhe)
                try:
                    p.reverter(s)
                    self.mem.tentativa(inc, p.id, "revertido", self.clock() - ti, detalhe)
                except Exception as exc:  # noqa: BLE001
                    self.mem.tentativa(inc, p.id, "falhou", self.clock() - ti, f"reversão falhou: {type(exc).__name__}")
                    self.alertar(f"REVERSÃO falhou em {s.agente}: intervenção humana")
                    return fim(False, "humano", n, "reversão falhou")
                if n < p.max_tentativas:
                    self.dormir(p.espera_base_s * 2 ** (n - 1))
            self.alertar(f"{s.agente}: {p.id} esgotou {p.max_tentativas} tentativas; componente permanece isolado")
            return fim(False, "humano", p.max_tentativas, "tentativas esgotadas (limite respeitado)")
        finally:
            self.em_recuperacao.discard(s.agente)
