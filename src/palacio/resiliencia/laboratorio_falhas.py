"""Laboratório de falhas (Fase 24-N): simulação ACELERADA e local, com relógio simulado e componentes reais da resiliência.

Nada toca a VPS, a rede, o Telegram ou a Anthropic. TEMPO SIMULADO NÃO É DISPONIBILIDADE OBSERVADA: os números daqui provam que a lógica
se comporta nos cenários cobertos; não provam 99,9 % em operação real.
"""
from __future__ import annotations

import random
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from palacio.resiliencia import monitor as M
from palacio.resiliencia.alertas import Alertas
from palacio.resiliencia.recuperacao import (Checkpoint, Disjuntor, ErroTransitorio, Esgotado, Idempotencia, com_retentativas)

CICLO = M.CICLO_S
TIPOS = ("internet", "api_ia", "timeout", "banco", "reinicio", "arquivo_incompleto", "dados_invalidos", "tokens",
         "resposta_malformada", "execucao_duplicada", "falha_simultanea", "telegram")
DEPS_POR_TIPO = {"internet": ("dados_mercado", "noticias", "api_ia", "fonte_onchain", "fonte_macro"), "api_ia": ("api_ia",),
                 "banco": ("banco",)}


@dataclass(frozen=True)
class Falha:
    tipo: str
    inicio: int            # ciclo
    fim: int               # ciclo (exclusivo)
    alvos: tuple[str, ...] = ()


@dataclass
class Resultado:
    ciclos: int
    tempo_simulado_s: float
    execucoes: int = 0
    duplicados: int = 0
    perdidos_sem_explicacao: int = 0
    bloqueios_por_dependencia: int = 0
    decisoes: int = 0
    decisoes_com_dado_invalido: int = 0
    decisoes_bloqueadas: int = 0
    perda_de_estado: int = 0
    max_retentativas: int = 0
    retentativas_totais: int = 0
    alertas_enviados: int = 0
    alertas_suprimidos: int = 0
    alertas_descartados: int = 0
    recuperacoes: list = field(default_factory=list)       # {falha, detectada_em_s, recuperada_em_s}
    nao_recuperadas: list = field(default_factory=list)
    estado_final_saudavel: bool = False
    disponibilidade_simulada: float = 0.0
    aviso: str = "TEMPO SIMULADO: não é disponibilidade observada; 99,9 % só se prova com monitoramento real."

    def resumo(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if k not in ("recuperacoes", "nao_recuperadas")} | {
            "recuperacoes": len(self.recuperacoes), "nao_recuperadas": len(self.nao_recuperadas),
            "tempo_medio_recuperacao_s": (sum(r["recuperada_em_s"] - r["falha_terminou_s"] for r in self.recuperacoes) / len(self.recuperacoes)
                                          if self.recuperacoes else None),
            "tempo_medio_deteccao_s": (sum(r["detectada_em_s"] - r["falha_comecou_s"] for r in self.recuperacoes) / len(self.recuperacoes)
                                       if self.recuperacoes else None)}


class Simulacao:
    def __init__(self, dias: float, falhas: list[Falha], seed: int = 24, pasta: Path | None = None, oportunidade_a_cada: int = 20):
        self.ciclos = int(dias * 86400 / CICLO)
        self.falhas, self.rng, self.op = falhas, random.Random(seed), oportunidade_a_cada
        self.t = 0.0
        self.pasta = Path(pasta) if pasta else Path(tempfile.mkdtemp(prefix="sim24n_"))
        self.cp = Checkpoint(self.pasta / "estado.json", fsync=False)
        self.idem = Idempotencia(self.cp)
        self.res = Resultado(self.ciclos, self.ciclos * CICLO)
        self.execs: dict[tuple[int, str], int] = {}
        self.enviadas: list[str] = []
        self.telegram_fora = False
        self._novo_processo()
        self.dormidas: list[float] = []

    # -- "processo" que pode ser reiniciado
    def _novo_processo(self):
        if hasattr(self, "alertas"):
            self._acum = tuple(a + b for a, b in zip(getattr(self, "_acum", (0, 0, 0)), (self.alertas.enviados, self.alertas.suprimidos, self.alertas.descartados)))
        self.central = M.Central(clock=lambda: self.t, timeout_execucao_s=CICLO)
        self.alertas = Alertas(self._enviar, clock=lambda: self.t, silencio_s=3600, janela_s=CICLO, max_por_hora=12)
        self.disj = {d: Disjuntor(limite=3, base_s=CICLO, teto_s=4 * CICLO, clock=lambda: self.t) for d in ("api_ia", "banco")}
        self._antes: dict[str, str] = {}

    def _enviar(self, msg):
        if self.telegram_fora:
            raise ConnectionError("telegram fora")
        self.enviadas.append(msg)

    def _ativas(self, n):
        return [f for f in self.falhas if f.inicio <= n < f.fim]

    def _tipo(self, n, tipo):
        return any(f.tipo == tipo for f in self._ativas(n))

    # -- um agente
    def _executar(self, n: int, agente: str, ativas: list[Falha]) -> str:
        perfil = M.INVENTARIO[agente]
        alvo_simult = any(f.tipo == "falha_simultanea" and (not f.alvos or agente in f.alvos) for f in ativas)
        transit = any(f.tipo == "timeout" for f in ativas) and perfil.usa_ia

        self.execs[(n, agente)] = self.execs.get((n, agente), 0) + 1          # processamento (não conta retentativas)

        def tentativa():
            if alvo_simult:
                raise RuntimeError("falha simultânea simulada")
            if transit and len(self._log) < 2:                   # passa na 3ª tentativa
                self._log.append(1)
                raise ErroTransitorio("timeout simulado")
            if perfil.usa_ia and any(f.tipo == "tokens" for f in ativas):
                return "tokens"
            if perfil.usa_ia and any(f.tipo == "resposta_malformada" for f in ativas):
                return "formato_invalido"
            if agente == "SENTINEL" and any(f.tipo == "dados_invalidos" for f in ativas):
                return "dados_invalidos"
            return "ok"

        self._log: list = []
        self.central.inicio(agente)
        log: list = []
        try:
            r = com_retentativas(tentativa, tentativas=3, base_s=5, teto_s=30, dormir=lambda s: self.dormidas.append(s),
                                 rng=self.rng, log=log)
        except Esgotado as e:
            r = "erro"
        except Exception as e:  # noqa: BLE001
            r = "erro"
        self.res.retentativas_totais += max(0, len(log))
        self.res.max_retentativas = max(self.res.max_retentativas, len(log) + (1 if log else 0))
        if r == "ok":
            self.central.fim(agente, True, 5.0, tokens=0)
        else:
            self.central.fim(agente, False, 5.0, qualidade=r, erro=r)
        return r

    def _ciclo(self, n: int, reinicia_no_meio: bool = False):
        ativas = self._ativas(n)
        self.telegram_fora = any(f.tipo == "telegram" for f in ativas)
        for dep in ("dados_mercado", "noticias", "api_ia", "fonte_onchain", "fonte_macro", "banco"):
            fora = any(dep in DEPS_POR_TIPO.get(f.tipo, ()) for f in ativas)
            self.central.dependencia(dep, not fora)
        agentes = list(M.INVENTARIO)
        dup = any(f.tipo == "execucao_duplicada" for f in ativas)
        for rodada in range(2 if dup else 1):                 # o agendador dispara o mesmo ciclo duas vezes
            for i, a in enumerate(agentes):
                if reinicia_no_meio and rodada == 0 and i == 10:
                    return "caiu"
                perfil = M.INVENTARIO[a]
                if perfil.tipo == "oportunidade" and n % self.op != 0:
                    continue
                if self.central.indisponiveis(a):
                    if rodada == 0:
                        self.res.bloqueios_por_dependencia += 1
                    continue
                chave = f"{n}:{a}"
                r = self.idem.uma_vez(chave, lambda a=a: self._executar(n, a, ativas))
                if chave in self.idem.vistas and self.central.registros[a].ultima_execucao is None:
                    self.central.fim(a, r == "ok", 0.0, qualidade=r, erro=r)    # restaurado do checkpoint
        # decisão simulada: só com sistema confiável e SENTINEL íntegro
        col = self.central.coletivo()
        sent_ok = self.central.registros["SENTINEL"].qualidade == "ok" and self.central.estado("SENTINEL") == M.HEALTHY
        dados_ruins = any(f.tipo in ("dados_invalidos", "internet") for f in ativas)
        if n % 2 == 0:
            if col["permitir_novas_entradas"] and sent_ok:
                self.res.decisoes += 1
                self.res.decisoes_com_dado_invalido += int(dados_ruins)
            else:
                self.res.decisoes_bloqueadas += 1
        self._alertar(col)
        self.alertas.ciclo()
        return "ok"

    def _alertar(self, col):
        for a in M.INVENTARIO:
            e = self.central.estado(a)
            antes = self._antes.get(a)
            if e in (M.OFFLINE, M.BLOCKED, M.DEGRADED, M.UNKNOWN) and antes != e:
                self.alertas.emitir("agente_indisponivel", f"{a}:{e}", f"{a} {e}")
            if e in (M.HEALTHY, M.IDLE) and antes in (M.OFFLINE, M.BLOCKED, M.DEGRADED, M.UNKNOWN):
                self.alertas.emitir("agente_recuperado", a, f"{a} recuperado")
            self._antes[a] = e
        if col["nivel"] == "NAO_CONFIAVEL":
            self.alertas.emitir("modo_seguro", "geral", "sistema em modo seguro: " + ", ".join(col["criticos_com_problema"]))

    def rodar(self) -> Resultado:
        pendentes = {id(f): f for f in self.falhas}
        detectada: dict[int, float] = {}
        reinicios = {f.inicio: f for f in self.falhas if f.tipo == "reinicio"}
        corromper = {f.inicio for f in self.falhas if f.tipo == "arquivo_incompleto"}
        saudavel_tempo = 0
        for n in range(self.ciclos):
            self.t = n * CICLO
            if n in corromper:                                  # arquivo incompleto: truncado no meio
                self.cp.caminho.write_text('{"sha256": "x", "estado": "{\\"vistas\\": {', encoding="utf-8")
                antes = set(self.idem.vistas)
                self.idem = Idempotencia(self.cp)               # reabertura lê o .bak se o principal está corrompido
                self.res.perda_de_estado += max(0, len(antes - set(self.idem.vistas)) - 1)  # o .bak está 1 gravação atrás: tolera 1 chave
            if n in reinicios:
                if self._ciclo(n, reinicia_no_meio=True) == "caiu":
                    antes = dict(self.idem.vistas)              # estado em memória no instante da queda
                    self._novo_processo()
                    self.idem = Idempotencia(self.cp)
                    self.res.perda_de_estado += len([k for k in antes if k not in self.idem.vistas])
                    self._ciclo(n)                              # reprocessa o ciclo interrompido
            else:
                self._ciclo(n)
            self.t = n * CICLO + CICLO / 2
            col = self.central.coletivo()
            saudavel_tempo += col["disponibilidade_observada"] if col["nivel"] != "NAO_CONFIAVEL" else 0
            for f in self.falhas:
                if f.inicio <= n < f.fim and id(f) not in detectada and f.tipo not in ("execucao_duplicada", "telegram", "arquivo_incompleto"):
                    if col["nivel"] != "SAUDAVEL" or any(self.central.estado(a) not in (M.HEALTHY, M.IDLE) for a in M.INVENTARIO):
                        detectada[id(f)] = self.t
                elif n >= f.fim and id(f) in pendentes and f.tipo not in ("execucao_duplicada", "telegram", "arquivo_incompleto", "reinicio"):
                    if col["nivel"] == "SAUDAVEL" and all(self.central.estado(a) in (M.HEALTHY, M.IDLE) for a in M.INVENTARIO):
                        self.res.recuperacoes.append({"falha": f.tipo, "falha_comecou_s": f.inicio * CICLO,
                                                      "detectada_em_s": detectada.get(id(f), f.inicio * CICLO),
                                                      "falha_terminou_s": f.fim * CICLO, "recuperada_em_s": self.t})
                        pendentes.pop(id(f))
        self.res.nao_recuperadas = [f.tipo for f in pendentes.values() if f.fim <= self.ciclos and f.tipo not in
                                    ("execucao_duplicada", "telegram", "arquivo_incompleto", "reinicio")]
        self.res.execucoes = sum(self.execs.values())
        self.res.duplicados = sum(1 for v in self.execs.values() if v > 1)
        esperados = {(n, a) for n in range(self.ciclos) for a, p in M.INVENTARIO.items() if p.tipo == "ciclo"}
        bloqueados_por_dep = set()
        for n in range(self.ciclos):
            for a in M.INVENTARIO:
                if M.INVENTARIO[a].tipo == "ciclo" and any(d in DEPS_POR_TIPO.get(f.tipo, ()) for f in self._ativas(n) for d in M.INVENTARIO[a].dependencias):
                    bloqueados_por_dep.add((n, a))
        self.res.perdidos_sem_explicacao = len(esperados - set(self.execs) - bloqueados_por_dep)
        acum = getattr(self, "_acum", (0, 0, 0))
        self.res.alertas_enviados = acum[0] + self.alertas.enviados
        self.res.alertas_suprimidos = acum[1] + self.alertas.suprimidos
        self.res.alertas_descartados = acum[2] + self.alertas.descartados
        self.res.estado_final_saudavel = self.central.coletivo()["nivel"] == "SAUDAVEL"
        self.res.disponibilidade_simulada = round(saudavel_tempo / max(1, self.ciclos), 4)
        return self.res
