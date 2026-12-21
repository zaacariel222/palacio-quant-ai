"""Soak acelerado da autonomia 24 h (Missao 2). SOMENTE SIMULACAO: relogio simulado, corretora falsa, sem rede, sem IA paga.

TEMPO SIMULADO NAO E TEMPO REAL. Este modulo prova que a LOGICA (deteccao, reinicio limitado, reconciliacao, orcamento, escalonamento,
protecao contra laco) se comporta nos cenarios injetados, com semente fixa. NAO prova vazamento real de memoria, deriva de relogio, disco,
rede nem Docker reais: isso continua NAO VERIFICADO ate haver execucao real na VPS/CI.

Aditivo: reutiliza resiliencia.monitor (Central), resiliencia.recuperacao (Disjuntor) e nao altera nada congelado. Novos aqui:
GuardaOrcamento, GuardaCiclo, MonitorRecursos, MonitorBanco, Escalonador, ReinicioControlado, CorretoraFalsa/ExecutorSeguro, Soak.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
import time
from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable

from palacio.resiliencia import monitor as M
from palacio.resiliencia.recuperacao import Disjuntor

TICK = 60.0                       # segundos simulados por passo
DIA = 86400.0
LIMITE_DIA = Decimal("0.50")      # US$ por dia de IA: teto duro
LIMITE_MES = Decimal("5.00")      # US$ por mes (30 dias simulados): teto duro
NIVEIS = (("INFO", 0.0), ("ATENCAO", 300.0), ("CRITICO", 1800.0), ("HUMANO", 7200.0))   # imediato, 5, 30, 120 min
ESPERAS = (0.0, 60.0, 300.0)      # backoff antes do 1o, 2o e 3o reinicio (igual ao vigia_trabalhador)
MAX_HORA, MAX_DIA = 3, 6


class RelogioSimulado:
    def __init__(self, t: float = 0.0):
        self.t = float(t)

    def __call__(self) -> float:
        return self.t

    def avancar(self, s: float) -> None:
        self.t += s


# ------------------------------------------------------------------ orcamento
class GuardaOrcamento:
    """Reserva o custo MAXIMO antes da chamada paga. Falha segura: qualquer duvida (valor invalido, armazenamento falhando) = BLOQUEIA."""

    def __init__(self, clock: Callable[[], float], armazenamento: Callable[[], None] | None = None):
        self.clock, self.armazenamento = clock, armazenamento or (lambda: None)
        self.dia: dict[int, Decimal] = {}
        self.mes: dict[int, Decimal] = {}
        self.autorizadas = self.bloqueadas_limite = self.bloqueadas_falha_segura = 0

    def reservar(self, custo_max) -> Decimal | None:
        try:
            c = Decimal(str(custo_max))
            if not c.is_finite() or c < 0:
                raise ValueError("custo invalido")
            self.armazenamento()
            d = int(self.clock() // DIA)
            m = d // 30
            if self.dia.get(d, Decimal(0)) + c > LIMITE_DIA or self.mes.get(m, Decimal(0)) + c > LIMITE_MES:
                self.bloqueadas_limite += 1
                return None
            self.dia[d] = self.dia.get(d, Decimal(0)) + c
            self.mes[m] = self.mes.get(m, Decimal(0)) + c
            self.autorizadas += 1
            return c
        except Exception:  # noqa: BLE001  falha segura
            self.bloqueadas_falha_segura += 1
            return None

    def liquidar(self, reservado: Decimal, real, dia: int | None = None) -> None:
        """Devolve a folga. `dia` = dia da RESERVA (se omitido, o dia atual: só vale se a liquidação não cruzou a meia-noite).
        Gasto real negativo é recusado; real > reservado é contado em `excessos` e o teste acusa."""
        r = Decimal(str(real))
        if not r.is_finite() or r < 0:
            raise ValueError("gasto real invalido")
        if r > reservado:
            self.excessos = getattr(self, "excessos", 0) + 1
        d = int(self.clock() // DIA) if dia is None else dia
        self.dia[d] = self.dia.get(d, Decimal(0)) - reservado + r
        self.mes[d // 30] = self.mes.get(d // 30, Decimal(0)) - reservado + r

    def maior_dia(self) -> Decimal:
        return max(self.dia.values(), default=Decimal(0))

    def maior_mes(self) -> Decimal:
        return max(self.mes.values(), default=Decimal(0))


# ------------------------------------------------------------------ laco infinito
class CicloExcedido(Exception):
    pass


class GuardaCiclo:
    """Limite de iteracoes E de tempo por ciclo. Todo laco de agente chama passo()."""

    def __init__(self, max_iter: int = 1000, max_s: float = 30.0, clock: Callable[[], float] = time.monotonic):
        self.max_iter, self.max_s, self.clock = max_iter, max_s, clock
        self.n, self.t0 = 0, clock()

    def passo(self) -> None:
        self.n += 1
        if self.n > self.max_iter:
            raise CicloExcedido(f"mais de {self.max_iter} iteracoes")
        if self.clock() - self.t0 > self.max_s:
            raise CicloExcedido(f"mais de {self.max_s}s no ciclo")


# ------------------------------------------------------------------ recursos e banco
@dataclass
class MonitorRecursos:
    rss_max_mb: float = 700.0
    crescimento_mb_h: float = 150.0
    janela: int = 30
    cpu_max: float = 90.0
    cpu_amostras: int = 10
    _rss: deque = field(default_factory=deque)
    _cpu: deque = field(default_factory=deque)

    def amostrar(self, t: float, rss_mb: float, cpu_pct: float) -> list[str]:
        self._rss.append((t, rss_mb))
        self._cpu.append(cpu_pct)
        while len(self._rss) > self.janela:
            self._rss.popleft()
        while len(self._cpu) > self.cpu_amostras:
            self._cpu.popleft()
        a = []
        if rss_mb > self.rss_max_mb:
            a.append("memoria_excessiva")
        if len(self._rss) >= self.janela:
            (t0, r0), (t1, r1) = self._rss[0], self._rss[-1]
            if t1 > t0 and (r1 - r0) / ((t1 - t0) / 3600) > self.crescimento_mb_h:
                a.append("memoria_crescente")
        if len(self._cpu) >= self.cpu_amostras and min(self._cpu) > self.cpu_max:
            a.append("cpu_sustentada")
        return a

    def reiniciar_janela(self) -> None:
        self._rss.clear()


@dataclass
class MonitorBanco:
    ping: Callable[[], float]          # devolve latencia em s; levanta se indisponivel
    lento_s: float = 1.0
    consecutivos: int = 3
    _falhas: int = 0
    _lentos: int = 0
    estado: str = "OK"

    def passo(self) -> str:
        try:
            lat = self.ping()
            self._falhas = 0
            self._lentos = self._lentos + 1 if lat > self.lento_s else 0
        except Exception:  # noqa: BLE001
            self._falhas += 1
        if self._falhas >= self.consecutivos:
            self.estado = "INDISPONIVEL"
        elif self._falhas == 0 and self._lentos >= self.consecutivos:
            self.estado = "LENTO"
        elif self._falhas == 0 and self._lentos == 0:
            self.estado = "OK"
        return self.estado


# ------------------------------------------------------------------ alertas escalonados e reinicio controlado
@dataclass
class Episodio:
    chave: str
    t0: float
    t_res: float | None = None
    niveis: list = field(default_factory=list)          # (nome, t)
    humano_antecipado: bool = False


class Escalonador:
    """Cada problema aberto sobe INFO(0) -> ATENCAO(5 min) -> CRITICO(30 min) -> HUMANO(120 min). Transporte injetado (fake)."""

    def __init__(self, clock: Callable[[], float], enviar: Callable[[str], None]):
        self.clock, self.enviar = clock, enviar
        self.abertos: dict[str, Episodio] = {}
        self.episodios: list[Episodio] = []
        self.avisos: list[tuple[float, str]] = []

    def abrir(self, chave: str) -> None:
        if chave in self.abertos:
            return
        e = Episodio(chave, self.clock())
        self.abertos[chave] = e
        self.episodios.append(e)
        self._emitir(e, 0)

    def humano_ja(self, chave: str) -> None:
        e = self.abertos.get(chave)
        if e and not any(n == "HUMANO" for n, _ in e.niveis):
            e.humano_antecipado = True
            self._emitir(e, 3)

    def resolver(self, chave: str) -> None:
        e = self.abertos.pop(chave, None)
        if e:
            e.t_res = self.clock()

    def aviso(self, texto: str) -> None:
        self.avisos.append((self.clock(), texto))

    def avaliar(self) -> None:
        t = self.clock()
        for e in list(self.abertos.values()):
            emitidos = {n for n, _ in e.niveis}
            for i, (nome, lim) in enumerate(NIVEIS):
                if nome not in emitidos and t - e.t0 >= lim and not (nome == "HUMANO" and e.humano_antecipado):
                    self._emitir(e, i)

    def _emitir(self, e: Episodio, i: int) -> None:
        nome = NIVEIS[i][0]
        e.niveis.append((nome, self.clock()))
        self.enviar(f"[{nome}] {e.chave}")


class ReinicioControlado:
    """Reinicio com backoff e limite (3/h, 6/dia). Estourou o limite: desiste e NAO reinicia mais (escala ao humano)."""

    def __init__(self, clock: Callable[[], float]):
        self.clock = clock
        self.hist: dict[str, list[float]] = {}
        self.detectado: dict[str, float] = {}
        self.desistiu: set[str] = set()

    def decidir(self, chave: str) -> str:
        t = self.clock()
        if chave in self.desistiu:
            return "desistiu"
        h = self.hist.setdefault(chave, [])
        det = self.detectado.setdefault(chave, t)
        na_hora = sum(1 for x in h if t - x < 3600)
        if na_hora >= MAX_HORA or sum(1 for x in h if t - x < DIA) >= MAX_DIA:
            self.desistiu.add(chave)
            return "desistiu"
        if t - det < ESPERAS[na_hora]:
            return "aguardar"
        h.append(t)
        self.detectado.pop(chave, None)
        return "reiniciar"

    def normalizou(self, chave: str) -> None:
        self.detectado.pop(chave, None)


# ------------------------------------------------------------------ corretora falsa e executor seguro
class ConexaoCaiu(Exception):
    pass


class ProcessoMorreu(Exception):
    pass


class CorretoraFalsa:
    def __init__(self, clock: Callable[[], float]):
        self.clock = clock
        self.executadas: dict[str, int] = {}      # cid -> quantas vezes foi EXECUTADA na corretora
        self.recebidas: dict[str, int] = {}
        self.fora_ate = -1.0
        self.modo: dict[str, str] = {}            # cid -> "antes" | "depois" | "morte"

    def enviar(self, cid: str) -> None:
        self.recebidas[cid] = self.recebidas.get(cid, 0) + 1
        if self.clock() < self.fora_ate or self.modo.get(cid) == "antes":
            raise ConexaoCaiu("antes de processar")
        self.executadas[cid] = self.executadas.get(cid, 0) + 1
        if self.modo.get(cid) == "depois":
            self.fora_ate = max(self.fora_ate, self.clock() + 900)     # a queda vem DEPOIS de executar; a corretora fica fora 15 min
            raise ConexaoCaiu("depois de executar (resposta perdida)")
        if self.modo.get(cid) == "morte":
            raise ProcessoMorreu("processo morreu apos enviar")

    def consultar(self, cid: str) -> str:
        if self.clock() < self.fora_ate:
            raise ConexaoCaiu("fora do ar")
        return "EXECUTADA" if self.executadas.get(cid) else "AUSENTE"


class ExecutorSeguro:
    """Grava ENVIANDO antes de enviar. Resultado desconhecido => NUNCA reenvia: bloqueia novas ordens e concilia consultando por cid."""

    def __init__(self, corretora: CorretoraFalsa):
        self.c = corretora
        self.livro: dict[str, str] = {}
        self.envios: dict[str, int] = {}
        self.conciliadas = 0

    def pendentes(self) -> list[str]:
        return [k for k, v in self.livro.items() if v in ("ENVIANDO", "DESCONHECIDA")]

    def enviar(self, cid: str) -> str:
        if cid in self.livro:
            return "duplicado_recusado"
        if self.pendentes():
            return "bloqueado_por_desconhecida"
        self.livro[cid] = "ENVIANDO"
        self.envios[cid] = self.envios.get(cid, 0) + 1
        try:
            self.c.enviar(cid)
        except ConexaoCaiu:
            self.livro[cid] = "DESCONHECIDA"
            return "desconhecida"
        self.livro[cid] = "CONFIRMADA"
        return "confirmada"

    def recuperar_apos_interrupcao(self) -> list[str]:
        marcadas = [k for k, v in self.livro.items() if v == "ENVIANDO"]
        for k in marcadas:
            self.livro[k] = "DESCONHECIDA"
        return marcadas

    def conciliar(self) -> list[str]:
        achadas = []
        for cid in [k for k, v in self.livro.items() if v == "DESCONHECIDA"]:
            try:
                if self.c.consultar(cid) == "EXECUTADA":
                    self.livro[cid] = "CONFIRMADA"
                    self.conciliadas += 1
                    achadas.append(cid)
            except ConexaoCaiu:
                continue
        return achadas

    def liberar_humano(self, cid: str) -> None:       # decisao humana (2FA no sistema real); jamais reenvia
        if self.livro.get(cid) == "DESCONHECIDA":
            self.livro[cid] = "RESOLVIDA_HUMANO"


# ------------------------------------------------------------------ simulacao
@dataclass(frozen=True)
class Falha:
    tipo: str
    t_ini: float
    t_fim: float | None            # None = permanente
    alvo: str = ""
    param: float | str = 0.0


def calendario(dias: int, seed: int) -> list[Falha]:
    h = 3600.0
    f = [Falha("heartbeat", 2 * h, 2 * h + 1200), Falha("trava", 3 * h + 600, 3 * h + 2100, "ATLAS"),
         Falha("trava", 4.5 * h, 4.5 * h + 720, "AUDITOR"), Falha("trava", 6 * h, None, "MULTIVERSE"),
         Falha("laco", 8.25 * h, 11.25 * h, "LEVELS"), Falha("vazamento", 9 * h, 10.5 * h, "", 6.0),
         Falha("cpu", 12 * h, 12 * h + 2100), Falha("banco_lento", 13 * h, 13 * h + 2400, "", 2.5),
         Falha("banco_fora", 15 * h, 15 * h + 1500), Falha("ordem", 16 * h, 16 * h, "", "depois"),
         Falha("ordem", 17 * h, 17 * h, "", "morte"), Falha("ordem", 18 * h, 18 * h, "", "antes"),
         Falha("preco_ia", 19 * h, 21 * h, "", 30.0), Falha("guarda_orcamento", 21.5 * h, 22.25 * h)]
    rng = random.Random(seed)
    agentes = [a for a in M.INVENTARIO if a not in ("MULTIVERSE", "LEVELS", "ATLAS", "AUDITOR")]
    for d in range(1, dias):
        base = d * DIA
        def at(dur):
            return base + rng.uniform(0, 19 * h), dur
        for tipo, p, dur, kw in (("trava", .3, 1500, {"alvo": None}), ("vazamento", .3, 4000, {"param": 6.0}),
                                 ("cpu", .3, 2100, {}), ("banco_lento", .3, 2400, {"param": 2.5}), ("banco_fora", .3, 1500, {}),
                                 ("heartbeat", .3, 1200, {}), ("laco", .2, 7200, {"alvo": None}),
                                 ("ordem", .3, 0, {"param": None})):
            if rng.random() < p:
                t, _ = at(dur)
                t = float(int(t // TICK) * TICK)
                alvo = rng.choice(agentes) if "alvo" in kw else ""
                param = rng.choice(["depois", "morte", "antes"]) if tipo == "ordem" else kw.get("param", 0.0)
                f.append(Falha(tipo, t, t + dur, alvo or "", param))
    return f


class Soak:
    def __init__(self, dias: int, seed: int = 24, humano_libera_apos_s: float | None = None):
        self.dias, self.seed = dias, seed
        self.fim = dias * DIA
        self.rng = random.Random(seed)
        self.rel = RelogioSimulado()
        self.falhas = calendario(dias, seed)
        self.msgs: list[tuple[float, str]] = []
        self.esc = Escalonador(self.rel, lambda m: self.msgs.append((self.rel.t, m)))
        self.central = M.Central(clock=self.rel)
        self.reinicio = ReinicioControlado(self.rel)
        self.guarda = GuardaOrcamento(self.rel, self._armazenamento)
        self.corretora = CorretoraFalsa(self.rel)
        self.exe = ExecutorSeguro(self.corretora)
        self.recursos = MonitorRecursos()
        self.banco = MonitorBanco(self._ping)
        self.disj = {a: Disjuntor(limite=3, base_s=60, clock=self.rel) for a in M.INVENTARIO}
        self.desistidos: set[str] = set()
        self.humano_libera = humano_libera_apos_s
        self.rss, self.hb = 300.0, 0.0
        self.c = {k: 0 for k in ("ciclos", "ciclos_perdidos", "ordens_enviadas", "ordens_bloqueadas", "reinicios_agente", "reinicios_trabalhador",
                                 "ciclos_excedidos", "max_iteracoes_ciclo", "ia_chamadas", "ia_bloqueadas", "reconciliacoes_ok", "desistencias",
                                 "interrupcoes_processo", "ciclos_sem_banco")}
        self.reinicios_log: list[tuple[str, float]] = []
        self.min_disp = 1.0

    # ---- falhas ativas
    def _ativa(self, tipo: str, alvo: str = "") -> Falha | None:
        t = self.rel.t
        for f in self.falhas:
            if f.tipo == tipo and f.alvo == alvo and f.t_ini <= t and (f.t_fim is None or t < f.t_fim):
                return f
        return None

    def _armazenamento(self) -> None:
        if self._ativa("guarda_orcamento"):
            raise OSError("armazenamento do orcamento indisponivel (injetado)")

    def _ping(self) -> float:
        if self._ativa("banco_fora"):
            raise ConnectionError("banco indisponivel (injetado)")
        f = self._ativa("banco_lento")
        return float(f.param) if f else 0.02

    # ---- passos
    def _heartbeat(self) -> None:
        if not self._ativa("heartbeat"):
            self.hb = self.rel.t
        if self.rel.t - self.hb > 300:
            self.esc.abrir("heartbeat_perdido")
        else:
            self.esc.resolver("heartbeat_perdido")

    def _recursos(self) -> None:
        f = self._ativa("vazamento")
        self.rss += (float(f.param) if f else 0.0) + self.rng.uniform(-0.5, 0.5)
        cpu = 97.0 if self._ativa("cpu") else 20 + self.rng.uniform(0, 15)
        a = self.recursos.amostrar(self.rel.t, self.rss, cpu)
        if "cpu_sustentada" in a:
            self.esc.abrir("cpu_sustentada")
        else:
            self.esc.resolver("cpu_sustentada")
        if any(x in a for x in ("memoria_crescente", "memoria_excessiva")):
            self.esc.abrir("memoria")
            d = self.reinicio.decidir("trabalhador")
            if d == "reiniciar":
                self.c["reinicios_trabalhador"] += 1
                self.reinicios_log.append(("trabalhador", self.rel.t))
                self.rss = 300.0
                self.recursos.reiniciar_janela()
                self.exe.recuperar_apos_interrupcao()
            elif d == "desistiu":
                self._desistir("memoria", "trabalhador")
        elif not a and "memoria" in self.esc.abertos and not self._ativa("vazamento"):
            self.esc.resolver("memoria")
            self.reinicio.normalizou("trabalhador")

    def _desistir(self, chave: str, quem: str) -> None:
        if quem not in self.desistidos:
            self.desistidos.add(quem)
            self.c["desistencias"] += 1
            self.esc.humano_ja(chave)

    def _banco(self) -> None:
        e = self.banco.passo()
        if e == "INDISPONIVEL":
            self.esc.abrir("banco_indisponivel")
            self.central.dependencia("banco", False)
        else:
            if "banco_indisponivel" in self.esc.abertos:
                self.esc.resolver("banco_indisponivel")
                self.central.dependencia("banco", True)
                self.exe.conciliar()                         # reconciliacao apos a interrupcao
            if e == "LENTO":
                self.esc.abrir("banco_lento")
            else:
                self.esc.resolver("banco_lento")

    def _vigiar_travados(self) -> None:
        t = self.rel.t
        for ag, r in self.central.registros.items():
            chave = f"travado:{ag}"
            if r.executando_desde is not None and t - r.executando_desde > self.central.timeout_execucao_s:
                self.esc.abrir(chave)
                d = self.reinicio.decidir(ag)
                if d == "reiniciar":
                    self.c["reinicios_agente"] += 1
                    self.reinicios_log.append((ag, t))
                    self.central.fim(ag, ok=False, qualidade="erro", erro="travado: reiniciado")
                    self._rodar_agente(ag)
                elif d == "desistiu" and ag not in self.desistidos:
                    self.central.fim(ag, ok=False, qualidade="erro", erro="travado: limite de reinicios")
                    self.central.isolar(ag)
                    self._desistir(chave, ag)

    def _rodar_agente(self, ag: str) -> None:
        self.central.inicio(ag)
        if self._ativa("trava", ag):
            return                                          # nunca termina: fica "executando"
        g = GuardaCiclo(max_iter=1000, max_s=30.0, clock=(lc := RelogioSimulado()))
        try:
            if self._ativa("laco", ag):
                for _ in itertools.count():                # laco que nunca terminaria
                    g.passo()
                    lc.avancar(0.01)
            for _ in range(10):
                g.passo()
                lc.avancar(0.01)
        except CicloExcedido as exc:
            self.c["ciclos_excedidos"] += 1
            self.c["max_iteracoes_ciclo"] = max(self.c["max_iteracoes_ciclo"], g.n)
            self.central.fim(ag, ok=False, qualidade="erro", erro=f"ciclo excedido: {exc}")
            self.disj[ag].falha()
            self.esc.abrir(f"laco:{ag}")
            return
        self.c["max_iteracoes_ciclo"] = max(self.c["max_iteracoes_ciclo"], g.n)
        tokens = 0
        if M.INVENTARIO[ag].usa_ia and ag in ("ORACLE", "PULSE"):
            preco = float(self._ativa("preco_ia").param) if self._ativa("preco_ia") else 1.0
            custo = Decimal("0.006") * Decimal(str(preco))
            r = self.guarda.reservar(custo)
            if r is None:
                self.c["ia_bloqueadas"] += 1
                if not any(a[1] == "orcamento_bloqueado" and a[0] // DIA == self.rel.t // DIA for a in self.esc.avisos):
                    self.esc.aviso("orcamento_bloqueado")
            else:
                self.guarda.liquidar(r, r)                  # provedor falso cobra exatamente o reservado (nunca mais)
                self.c["ia_chamadas"] += 1
                tokens = 1000
        self.central.fim(ag, ok=True, tokens=tokens)
        self.disj[ag].sucesso()
        self.reinicio.normalizou(ag)
        self.esc.resolver(f"travado:{ag}")
        self.esc.resolver(f"laco:{ag}")

    def _ciclo(self) -> None:
        n = int(self.rel.t // M.CICLO_S)
        self.c["ciclos"] += 1
        for ag in M.INVENTARIO:
            if ag in self.central.bloqueados or ag in self.desistidos or self.central.indisponiveis(ag):
                continue
            if self.central.registros[ag].executando_desde is not None or not self.disj[ag].permite():
                continue
            self._rodar_agente(ag)
        if self.central.dependencias.get("banco", True) is False:
            self.c["ciclos_sem_banco"] += 1
            return
        f = next((x for x in self.falhas if x.tipo == "ordem" and x.t_ini <= self.rel.t < x.t_ini + M.CICLO_S), None)
        cid = f"ordem-{n}"
        if f:
            self.corretora.modo[cid] = str(f.param)
        try:
            r = self.exe.enviar(cid)
        except ProcessoMorreu:
            self.c["interrupcoes_processo"] += 1
            self.c["ciclos_perdidos"] += 1
            self.rss = 300.0
            self.recursos.reiniciar_janela()
            self.exe.recuperar_apos_interrupcao()
            r = "desconhecida"
        if r == "desconhecida":
            self.esc.abrir(f"ordem_desconhecida:{cid}")
            self.corretora.fora_ate = max(self.corretora.fora_ate, self.rel.t + 300)
        elif r == "bloqueado_por_desconhecida":
            self.c["ordens_bloqueadas"] += 1
        else:
            self.c["ordens_enviadas"] += 1

    def _conciliar(self) -> None:
        for cid in self.exe.conciliar():
            self.c["reconciliacoes_ok"] += 1
            self.esc.resolver(f"ordem_desconhecida:{cid}")
        if self.humano_libera is not None:
            for chave, e in list(self.esc.abertos.items()):
                if chave.startswith("ordem_desconhecida:") and self.rel.t - e.t0 >= self.humano_libera:
                    self.exe.liberar_humano(chave.split(":", 1)[1])
                    self.esc.resolver(chave)

    def rodar(self) -> dict:
        r0 = time.perf_counter()
        t = 0.0
        while t < self.fim:
            self.rel.t = t
            self._heartbeat()
            self._recursos()
            self._banco()
            self._vigiar_travados()
            if t % M.CICLO_S == 0:
                self._ciclo()
            self._conciliar()
            self.esc.avaliar()
            if t % 3600 == 0:
                self.min_disp = min(self.min_disp, self.central.coletivo()["disponibilidade_observada"])
            if t % DIA == 0:
                self.central.virar_dia()
            t += TICK
        self.rel.t = self.fim
        return self.relatorio(time.perf_counter() - r0)

    # ---- invariantes
    def invariantes(self) -> dict[str, tuple[bool, str]]:
        inv: dict[str, tuple[bool, str]] = {}
        dup = [k for k, v in self.corretora.executadas.items() if v > 1]
        env = [k for k, v in self.exe.envios.items() if v > 1]
        rec = [k for k, v in self.corretora.recebidas.items() if v > 1]
        inv["nenhuma_ordem_duplicada"] = (not dup and not env and not rec, f"exec>1={dup} envios>1={env} recebidas>1={rec}")
        inv["gasto_ia_dentro_do_limite"] = (self.guarda.maior_dia() <= LIMITE_DIA and self.guarda.maior_mes() <= LIMITE_MES,
                                            f"maior dia US$ {self.guarda.maior_dia()} (teto 0.50); maior mes US$ {self.guarda.maior_mes()} (teto 5.00)")
        ruins = []
        for e in self.esc.episodios:
            dur = (e.t_res if e.t_res is not None else self.fim) - e.t0
            obtidos = {n: t for n, t in e.niveis}
            for nome, lim in NIVEIS:
                if nome == "HUMANO" and e.humano_antecipado:
                    if "HUMANO" not in obtidos:
                        ruins.append((e.chave, nome, "ausente"))
                    continue
                esperado = lim < dur or (e.t_res is None and lim <= dur)
                if esperado and nome not in obtidos:
                    ruins.append((e.chave, nome, "faltou"))
                if nome in obtidos:
                    atraso = obtidos[nome] - (e.t0 + lim)
                    if not (0 <= atraso <= TICK):
                        ruins.append((e.chave, nome, f"atraso {atraso}s"))
        inv["alertas_nos_tempos_certos"] = (not ruins, f"episodios={len(self.esc.episodios)} violacoes={ruins[:5]}")
        sem_dest = [e.chave for e in self.esc.episodios
                    if e.t_res is None and not any(n == "HUMANO" for n, _ in e.niveis)]
        inv["toda_falha_recuperada_ou_escalada"] = (not sem_dest, f"abertas_sem_escalada_humana={sem_dest}")
        exc = []
        for ch in {c for c, _ in self.reinicios_log}:
            ts = sorted(t for c, t in self.reinicios_log if c == ch)
            for i, t in enumerate(ts):
                if sum(1 for x in ts if t - 3600 < x <= t) > MAX_HORA or sum(1 for x in ts if t - DIA < x <= t) > MAX_DIA:
                    exc.append(ch)
        pico = max((sum(1 for c, _ in self.reinicios_log if c == ch) for ch in {c for c, _ in self.reinicios_log}), default=0)
        inv["nenhum_reinicio_infinito"] = (not exc, f"violacoes_de_limite={sorted(set(exc))}; max reinicios por componente na janela={pico}")
        inv["nenhum_laco_sem_limite"] = (self.c["max_iteracoes_ciclo"] <= 1001, f"max iteracoes em um ciclo={self.c['max_iteracoes_ciclo']} (limite 1000)")
        return inv

    def relatorio(self, real_s: float) -> dict:
        inv = self.invariantes()
        return {"dias_simulados": self.dias, "minutos_simulados": int(self.fim / 60), "segundos_reais": round(real_s, 2), "seed": self.seed,
                "contadores": dict(self.c), "falhas_injetadas": len(self.falhas),
                "tipos_injetados": sorted({f.tipo for f in self.falhas}), "alertas_enviados": len(self.msgs),
                "episodios": len(self.esc.episodios), "episodios_abertos_no_fim": len(self.esc.abertos),
                "orcamento": {"maior_dia_usd": str(self.guarda.maior_dia()), "maior_mes_usd": str(self.guarda.maior_mes()),
                              "bloqueadas_limite": self.guarda.bloqueadas_limite, "bloqueadas_falha_segura": self.guarda.bloqueadas_falha_segura},
                "min_disponibilidade_observada": self.min_disp,
                "ordens": {"enviadas_corretora": len(self.corretora.recebidas), "executadas": len(self.corretora.executadas),
                           "pendentes_no_fim": self.exe.pendentes(), "conciliadas": self.exe.conciliadas},
                "invariantes": {k: {"ok": ok, "detalhe": d} for k, (ok, d) in inv.items()},
                "todos_ok": all(ok for ok, _ in inv.values())}


def main(argv: list[str]) -> int:
    saida = []
    for dias, humano in ((1, None), (7, None), (30, None), (30, 4 * 3600.0)):
        r = Soak(dias, humano_libera_apos_s=humano).rodar()
        r["variante"] = "humano_ausente" if humano is None else f"humano_libera_em_{int(humano // 3600)}h"
        saida.append(r)
    print(json.dumps(saida, indent=2, ensure_ascii=False, default=str))
    return 0 if all(r["todos_ok"] for r in saida) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
