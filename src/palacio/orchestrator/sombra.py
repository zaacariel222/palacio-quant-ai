"""Modo sombra (Fase 09): o conselho de IA roda com um modelo LOCAL e gratuito, em paralelo, SEM decidir nada.

- Recebe os mesmos relatórios dos analistas da reunião oficial e repete SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS.
- O resultado vai só para o registro `sombra` do banco (auditoria e avaliação posterior); nunca para a carteira,
  o motor de risco ou a decisão oficial. Nenhuma ordem nasce daqui.
- Uma reunião por vez: se a anterior ainda roda, a nova é registrada como "ignorada (ocupada)", sem fila.
- Banco próprio para as chamadas e a memória da sombra: não consome o orçamento oficial de tokens.
"""
from __future__ import annotations

import tempfile
import threading
import time
from pathlib import Path

import yaml

from palacio.ai.gateway import Gateway
from palacio.ai.providers import Provider
from palacio.store import SHARED_MEMORY, Store

CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
CHAVES = ("agent", "status", "mode", "summary", "signal", "objections", "uncertainties")


class Sombra:
    def __init__(self, agents: dict, config_path: str | Path, url: str, modelo: str, banco: str | Path,
                 registro: Store, timeout_s: int = 240, post=None):
        cfg = yaml.safe_load(Path(config_path).read_text("utf-8"))
        cfg["limits"]["timeout_seconds"] = timeout_s
        cfg["limits"]["daily_token_budget"] = 10_000_000
        for a in CONSELHO:
            cfg["agents"][a] = {**cfg["agents"].get(a, {}), "route": [f"local:{modelo}"], "daily_tokens": 5_000_000}
        tmp = Path(tempfile.mkdtemp(prefix="sombra-")) / "models.yaml"
        tmp.write_text(yaml.safe_dump(cfg, allow_unicode=True), "utf-8")
        env = {"PALACIO_LOCAL_URL": url}
        provider = Provider("local", env) if post is None else Provider("local", env, post)
        self.modelo, self.agents, self.registro = modelo, agents, registro
        self.store = Store(banco)
        self.gateway = Gateway(tmp, self.store, providers={"local": provider})
        # Uma em execução e uma esperando (BTC e ETH da mesma hora); a terceira é recusada e registrada.
        self._ocupada = threading.BoundedSemaphore(2)
        self._executando = threading.Lock()

    def submeter(self, meeting: dict, hierarquia: dict, esperar: bool = False) -> threading.Thread | None:
        """Agenda a sombra de uma reunião oficial já gravada. Devolve a thread (para testes) ou None se ocupada."""
        if not self._ocupada.acquire(blocking=False):
            self.registro.log("sombra", {"meeting_id": meeting["id"], "symbol": meeting["symbol"], "at": meeting["at"],
                                         "situacao": "ignorada", "motivo": "fila da sombra cheia (duas reuniões pendentes)"})
            return None
        t = threading.Thread(target=self._em_fila, args=(meeting, hierarquia), name="sombra", daemon=True)
        t.start()
        if esperar:
            t.join()
        return t

    def _em_fila(self, meeting: dict, hierarquia: dict) -> None:
        with self._executando:
            self._rodar(meeting, hierarquia)

    def _rodar(self, meeting: dict, hierarquia: dict) -> None:
        try:
            relatorios = [{k: r.get(k) for k in CHAVES} for r in meeting["reports"] if r.get("agent") not in CONSELHO
                          and r.get("agent") not in ("EXECUTOR", "AUDITOR")]
            linhas = []
            for nome in CONSELHO:
                dados = {"symbol": meeting["symbol"], "has_position": meeting.get("has_position", False),
                         "shared_memory": self.store.recall(SHARED_MEMORY, 3),
                         "reports": [r for r in relatorios if r["agent"] in hierarquia[nome]]}
                t0 = time.perf_counter()
                linha = {"agente": nome}
                try:
                    resp = self.gateway.ask(nome, self.agents[nome].system_prompt, dados)
                    sinal = str(getattr(resp.signal, "value", resp.signal))
                    linha.update(ok=True, sinal=sinal, resumo=resp.summary[:400], objecoes=len(resp.objections),
                                 numeros_inventados=any("números sem origem" in u for u in resp.uncertainties))
                    relatorios.append({"agent": nome, "status": "ok", "mode": "ia-sombra", "summary": resp.summary,
                                       "signal": sinal, "objections": list(resp.objections),
                                       "uncertainties": list(resp.uncertainties)})
                    self.store.remember(nome, f"{meeting['symbol']} {meeting['at'][:16]}: {resp.summary}"[:500])
                except Exception as exc:  # fora do formato, prazo esgotado: conta como falha, o conselho da sombra segue
                    linha.update(ok=False, erro=str(exc)[:300])
                    relatorios.append({"agent": nome, "status": "erro", "summary": str(exc)[:200]})
                linha["segundos"] = round(time.perf_counter() - t0, 1)
                linhas.append(linha)
            magnus = linhas[-1]
            self.store.remember(SHARED_MEMORY, f"{meeting['symbol']} {meeting['at'][:16]}: sombra "
                                               f"{magnus.get('sinal', 'sem decisão')}")
            self.registro.log("sombra", {
                "meeting_id": meeting["id"], "symbol": meeting["symbol"], "at": meeting["at"], "modelo": self.modelo,
                "situacao": "concluida", "decisao_oficial": meeting["decision"]["action"],
                "sinal_magnus_sombra": magnus.get("sinal") if magnus.get("ok") else None,
                "validas": sum(l["ok"] for l in linhas), "chamadas": len(linhas),
                "segundos": round(sum(l["segundos"] for l in linhas), 1), "linhas": linhas})
        except Exception as exc:  # a sombra nunca derruba o serviço
            self.registro.log("sombra", {"meeting_id": meeting.get("id"), "situacao": "erro", "motivo": repr(exc)[:300]})
        finally:
            self._ocupada.release()
