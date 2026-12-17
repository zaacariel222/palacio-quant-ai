"""Central de alertas (Telegram, EXPERIMENTAL) e relatório diário (Fase 24-N).

O transporte é injetado: nos testes é um mock; nada é enviado de verdade. Agrupa, deduplica, limita a taxa, remove segredos e
não permite que a falha do canal derrube o sistema. Telegram nunca recebe comandos: só envia (restrição permanente do projeto).
"""
from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable

from palacio.resiliencia import monitor as M

CATEGORIAS = ("agente_indisponivel", "agente_recuperado", "erro_critico", "dados_invalidos", "orcamento_proximo",
              "api_indisponivel", "banco_indisponivel", "backup_falhou", "ciclo_perdido", "modo_seguro")
IMEDIATAS = {"erro_critico", "modo_seguro", "banco_indisponivel", "backup_falhou"}
SEGREDO = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|\b\d{8,10}:[A-Za-z0-9_-]{30,}|(?i:token|senha|password|chave|key|secret)\s*[=:]\s*\S+)")


@dataclass
class Alertas:
    enviar: Callable[[str], None]
    clock: Callable[[], float] = time.time
    silencio_s: float = 1800.0       # mesma (categoria, chave) não repete dentro deste prazo
    janela_s: float = 300.0          # alertas não imediatos esperam a janela para sair agrupados
    max_por_hora: int = 12
    max_fila: int = 50
    _ultimo: dict = field(default_factory=dict)
    _pendentes: list = field(default_factory=list)
    _janela_desde: float | None = None
    _enviadas: deque = field(default_factory=deque)
    fila_falha: deque = field(default_factory=deque)
    enviados: int = 0
    suprimidos: int = 0
    descartados: int = 0
    falhas_canal: int = 0

    def emitir(self, categoria: str, chave: str, texto: str) -> bool:
        assert categoria in CATEGORIAS, categoria
        t = self.clock()
        if t - self._ultimo.get((categoria, chave), -1e18) < self.silencio_s:
            self.suprimidos += 1
            return False
        self._ultimo[(categoria, chave)] = t
        item = (categoria, chave, SEGREDO.sub("[oculto]", texto)[:300])
        if categoria in IMEDIATAS:
            self._despachar([item])
        else:
            if not self._pendentes:
                self._janela_desde = t
            self._pendentes.append(item)
        return True

    def ciclo(self) -> None:
        """Chamado a cada ciclo: fecha a janela de agrupamento e reenvia a fila do canal que caiu."""
        t = self.clock()
        if self._pendentes and self._janela_desde is not None and t - self._janela_desde >= self.janela_s:
            lote, self._pendentes, self._janela_desde = self._pendentes, [], None
            self._despachar(lote)
        while self.fila_falha and self._pode_enviar():
            msg = self.fila_falha[0]
            if not self._tentar(msg):
                break
            self.fila_falha.popleft()

    def _pode_enviar(self) -> bool:
        t = self.clock()
        while self._enviadas and t - self._enviadas[0] > 3600:
            self._enviadas.popleft()
        return len(self._enviadas) < self.max_por_hora

    def _tentar(self, msg: str) -> bool:
        try:
            self.enviar(msg)
        except Exception:  # noqa: BLE001  canal fora: nunca derruba o sistema
            self.falhas_canal += 1
            return False
        self._enviadas.append(self.clock())
        self.enviados += 1
        return True

    def _despachar(self, itens: list) -> None:
        por_cat: dict[str, list[str]] = {}
        for cat, chave, texto in itens:
            por_cat.setdefault(cat, []).append(texto)
        linhas = [f"[{cat}] ({len(v)}) " + " | ".join(v[:5]) + (f" … +{len(v) - 5}" if len(v) > 5 else "") for cat, v in por_cat.items()]
        msg = "PALÁCIO: " + "\n".join(linhas)
        if not self._pode_enviar() or not self._tentar(msg):
            if self._pode_enviar() is False and not any(c in IMEDIATAS for c in por_cat):
                self.suprimidos += 1
                return
            if len(self.fila_falha) >= self.max_fila:
                self.fila_falha.popleft()
                self.descartados += 1
            self.fila_falha.append(msg)


# ---------------------------------------------------------------- relatório diário
def _luz(v) -> str:
    return "⚪ NÃO VERIFICADO" if v is None else ("🟢" if v else "🔴")


def relatorio_diario(central: M.Central, infra: dict, *, tokens_hoje: int, custo_usd_estimado: float | None,
                     recuperadas: int, pendentes: int, ciclos_perdidos: int, operacao_real_bloqueada: bool | None,
                     integridade_verificada: bool | None, experimentos: dict | None = None, hora: str = "08:00") -> str:
    """Renderiza SÓ o que foi verificado: dado ausente aparece como NÃO VERIFICADO, nunca como verde."""
    col = central.coletivo()
    c = col["contagem"]
    saudaveis = c[M.HEALTHY] + c[M.IDLE] + c[M.RUNNING]
    ind = sum(c[e] for e in (M.OFFLINE, M.BLOCKED, M.UNKNOWN))
    topo = {"SAUDAVEL": "🟢 Sistema operacional", "DEGRADADO": "🟡 Sistema degradado", "NAO_CONFIAVEL": "🔴 Sistema NÃO confiável (modo seguro)"}[col["nivel"]]
    est = lambda a: _luz(central.estado(a) in (M.HEALTHY, M.IDLE, M.RUNNING))  # noqa: E731
    L = [f"🏛️ PALÁCIO QUANT AI\nRELATÓRIO OPERACIONAL — {hora}", "", topo, "",
         f"Agentes saudáveis/ociosos/executando: {saudaveis}/24", f"Agentes indisponíveis/bloqueados/desconhecidos: {ind}",
         f"Agentes degradados/recuperando: {c[M.DEGRADED] + c[M.RECOVERING]}",
         f"Falhas críticas pendentes: {len(col['criticos_com_problema'])}", f"Ciclos perdidos: {ciclos_perdidos}",
         f"Falhas recuperadas: {recuperadas} · pendentes: {pendentes}",
         f"Tokens hoje: {tokens_hoje} · custo estimado: " + ("NÃO VERIFICADO" if custo_usd_estimado is None else f"US$ {custo_usd_estimado:.3f}"),
         f"Disponibilidade OBSERVADA (24 agentes): {col['disponibilidade_observada']:.1%}", "", "INFRAESTRUTURA"]
    for nome in ("VPS", "Banco de dados", "Anthropic", "Telegram", "Backup"):
        L.append(f"{_luz(infra.get(nome))} {nome}")
    L += ["", "INTELIGÊNCIA"] + [f"{est(a)} {a}" for a in ("ORACLE", "SENTINEL", "PULSE")]
    L.append("🧪 Conselho Mega Brain: experimental, só simulação")
    if experimentos:
        L += ["", "EXPERIMENTOS"] + [f"• {k}: {v}" for k, v in experimentos.items()]
    L += ["", "SEGURANÇA",
          "🔒 Operação real bloqueada" if operacao_real_bloqueada else ("⚠️ Operação real NÃO confirmada como bloqueada" if operacao_real_bloqueada is False else "⚪ Bloqueio de operação real NÃO VERIFICADO"),
          "🟢 Integridade verificada" if integridade_verificada else ("🔴 Integridade com problema" if integridade_verificada is False else "⚪ Integridade NÃO VERIFICADA")]
    if col["problemas"]:
        L += ["", "PROBLEMAS: " + ", ".join(f"{a}={s}" for a, s in col["problemas"].items())]
    return "\n".join(L)
