"""Central de autorrecuperação (Fase 24-O) ligada a ações reais do trabalhador. EXPERIMENTAL e desligada por padrão
(`PALACIO_AUTORRECUPERACAO=1`).

Só ações reversíveis e sem efeito financeiro: testar o banco, recriar o fluxo de preços, pedir um ciclo (que não
repete decisão do mesmo candle) e destravar agente "trabalhando". Disco, memória, backup, orçamento e ordem com
resultado desconhecido NÃO têm ação automática: viram incidente para uma pessoa.
"""
from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path

from palacio.autonomo.autorrecuperacao import Autorrecuperacao, Procedimento, Sintoma

log = logging.getLogger(__name__)
INTERVALO_S = 60
REPETIR_INCIDENTE_S = 1800  # o mesmo sintoma não abre outro incidente antes disso
DISCO_MAX = 0.90
MEMORIA_MAX = 0.90


def _disco() -> float | None:
    try:
        u = shutil.disk_usage(".")
        return u.used / u.total
    except OSError:
        return None


def _memoria() -> float | None:
    """Uso em relação ao limite do contêiner (cgroup v2); None quando não dá para medir."""
    try:
        teto = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        uso = int(Path("/sys/fs/cgroup/memory.current").read_text())
        return None if teto == "max" else uso / int(teto)
    except (OSError, ValueError):
        return None


class Recuperador:
    def __init__(self, service, memoria, versao: str = "", disco=_disco, memoria_usada=_memoria, clock=time.time):
        self.svc, self.clock, self.disco, self.memoria_usada = service, clock, disco, memoria_usada
        self._vistos: dict[tuple, float] = {}
        self._proximo = 0.0
        sem_reversao = lambda s: None  # nenhuma das ações altera estado que precise ser desfeito
        self.central = Autorrecuperacao(
            memoria, [Procedimento("reconectar_dependencia", "reconectar_dependencia", 1, self._reconectar,
                                   self._reconectado, sem_reversao, 0),
                      Procedimento("reexecutar_ciclo_idempotente", "reexecutar_ciclo_idempotente", 1,
                                   self._pedir_ciclo, lambda s: True, sem_reversao, 0)],
            versao, alertar=self._alertar, clock=clock)

    def _alertar(self, texto: str) -> None:
        log.warning("autorrecuperação: %s", texto)

    def _reconectar(self, s: Sintoma) -> None:
        if s.dependencia == "banco":
            self.svc.store.db.execute("SELECT 1")
        elif s.dependencia == "dados_mercado":
            self.svc.recriar_fluxo()

    def _reconectado(self, s: Sintoma) -> bool:
        if s.dependencia == "banco":
            return self.svc.store.db.execute("SELECT 1")[0][0] == 1
        limite = self.clock() + 15
        while self.svc.stream and not self.svc.stream.healthy and self.clock() < limite:
            time.sleep(0.5)
        return bool(self.svc.stream and self.svc.stream.healthy)

    def _pedir_ciclo(self, s: Sintoma) -> None:
        self.svc.store.put("cycle_request", str(self.clock()))

    def sintomas(self) -> list[Sintoma]:
        out = []
        try:
            self.svc.store.db.execute("SELECT 1")
        except Exception as exc:  # noqa: BLE001
            return [Sintoma("trabalhador", "OFFLINE", type(exc).__name__, "banco")]
        if self.svc.stream and not self.svc.stream.healthy:
            out.append(Sintoma("fluxo", "DEGRADED", "fluxo de preços parado", "dados_mercado"))
        for simbolo, erro in dict(self.svc.errors).items():
            out.append(Sintoma(f"ciclo:{simbolo}", "DEGRADED", str(erro)[:120]))
        for a in self.svc.office.snapshot():
            if a["status"] == "error":
                out.append(Sintoma(a["name"], "DEGRADED", str(a.get("last_error") or "erro no agente")[:120]))
        for nome, valor, teto in (("disco", self.disco(), DISCO_MAX), ("memoria", self.memoria_usada(), MEMORIA_MAX)):
            if valor is not None and valor >= teto:
                out.append(Sintoma(nome, "DEGRADED", f"{nome} acima de {teto:.0%}"))
        g = self.svc.gateway
        if g.cost_ceiling and float(g.usage().get("cost_usd") or 0) >= g.cost_ceiling:
            out.append(Sintoma("orcamento", "BLOCKED", "cota diária de IA esgotada"))
        return out

    def passo(self) -> list:
        """No máximo uma vez por minuto; o mesmo sintoma é tratado no máximo a cada 30 min."""
        agora = self.clock()
        if agora < self._proximo:
            return []
        self._proximo = agora + INTERVALO_S
        feitos = []
        for s in self.sintomas():
            chave = (s.agente, s.dependencia)
            if agora - self._vistos.get(chave, -REPETIR_INCIDENTE_S) >= REPETIR_INCIDENTE_S:
                self._vistos[chave] = agora
                feitos.append(self.central.tratar(s))
        return feitos


def resumo_incidentes(caminho: Path, limite: int = 20) -> dict | None:
    """Leitura para o painel. None = nenhum registro neste servidor (não quer dizer que não houve falha)."""
    import sqlite3
    if not Path(caminho).is_file():
        return None
    db = sqlite3.connect(f"file:{Path(caminho).as_posix()}?mode=ro", uri=True)
    try:
        linhas = db.execute(
            "SELECT i.aberto_em, i.agente, i.causa, i.severidade, "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.procedimento NOT IN ('-','detectar','escalar','observar') AND t.resultado<>'recusado'), "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.resultado='ok' AND t.procedimento<>'reiniciar_processo'), "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.resultado='ok' AND t.procedimento='reiniciar_processo') "
            "FROM incidentes i ORDER BY i.id DESC LIMIT ?", (limite,)).fetchall()
    finally:
        db.close()
    itens = [{"em": em, "componente": ag, "causa": causa, "gravidade": grav, "tentativas": n,
              # reiniciar não prova que voltou: só a validação posterior conta como resolvido
              "situacao": "resolvido" if ok else "reiniciado, sem confirmação" if re else "pendente"}
             for em, ag, causa, grav, n, ok, re in linhas]
    return {"itens": itens, "pendentes": sum(i["situacao"] == "pendente" for i in itens)}
