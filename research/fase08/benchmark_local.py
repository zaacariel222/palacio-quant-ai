"""Fase 08 — benchmark ISOLADO de um modelo local (servidor compatível com OpenAI, ex.: Ollama) nos 4 agentes do conselho.

Reproduz as etapas SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS do pipeline oficial sobre reuniões REAIS gravadas
(relatórios dos 20 analistas), usando o mesmo Gateway, os mesmos prompts e o mesmo formato de resposta.
Banco temporário em memória: nada é gravado no banco de produção, nenhuma ordem é criada.
Mede: latência por chamada, tokens, respostas fora do formato, números inventados (sem origem nos dados), sinal.
Uso: PALACIO_LOCAL_URL=http://ollama:11434/v1/chat/completions python -m research.fase08.benchmark_local MODELO reunioes.jsonl SAIDA.json
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import yaml

from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.ai.providers import Provider
from palacio.orchestrator.pipeline import HIERARCHY
from palacio.store import SHARED_MEMORY, Store

ROOT = Path(__file__).resolve().parents[2]
CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
CHAVES = ("agent", "status", "mode", "summary", "signal", "objections", "uncertainties")


def gateway_local(modelo: str, store: Store, timeout_s: int, post=None) -> Gateway:
    cfg = yaml.safe_load((ROOT / "config/models.yaml").read_text("utf-8"))
    cfg["limits"]["timeout_seconds"] = timeout_s
    for a in CONSELHO:
        cfg["agents"][a]["route"] = [f"local:{modelo}"]
    tmp = Path(tempfile.mkdtemp()) / "models.yaml"
    tmp.write_text(yaml.safe_dump(cfg, allow_unicode=True), "utf-8")
    prov = Provider("local") if post is None else Provider("local", {"PALACIO_LOCAL_URL": "http://teste"}, post)
    return Gateway(tmp, store, providers={"local": prov})


def rodar(modelo: str, reunioes: list[dict], timeout_s: int = 600, post=None) -> dict:
    store = Store(":memory:")
    gw = gateway_local(modelo, store, timeout_s, post)
    agentes = load_agents(ROOT / "config")
    linhas = []
    for m in reunioes:
        relatorios = [{k: r.get(k) for k in CHAVES} for r in m["reports"] if r.get("agent") not in CONSELHO]
        for nome in CONSELHO:
            dados = {"symbol": m["symbol"], "has_position": False, "shared_memory": store.recall(SHARED_MEMORY, 3),
                     "reports": [r for r in relatorios if r["agent"] in HIERARCHY[nome]]}
            t0 = time.perf_counter()
            l = {"reuniao": m["cycle_id"], "ativo": m["symbol"], "agente": nome}
            try:
                resp = gw.ask(nome, agentes[nome].system_prompt, dados)
                l.update(ok=True, sinal=str(resp.signal.value if hasattr(resp.signal, "value") else resp.signal),
                         resumo=resp.summary[:400], objecoes=len(resp.objections),
                         numeros_inventados=any("números sem origem" in u for u in resp.uncertainties))
                relatorios.append({"agent": nome, "status": "ok", "mode": "ia", "summary": resp.summary,
                                   "signal": l["sinal"], "objections": list(resp.objections), "uncertainties": list(resp.uncertainties)})
            except Exception as exc:   # fora do formato, tempo esgotado etc.: conta como falha, o conselho segue
                l.update(ok=False, erro=str(exc)[:300])
                relatorios.append({"agent": nome, "status": "erro", "summary": str(exc)[:200]})
            l["segundos"] = round(time.perf_counter() - t0, 1)
            linhas.append(l)
    chamadas = store.db.execute("SELECT status, tokens FROM ai_calls")
    ok = [l for l in linhas if l["ok"]]
    return {
        "modelo": modelo, "reunioes": len(reunioes), "chamadas": len(linhas),
        "validas": len(ok), "taxa_validas": round(len(ok) / max(1, len(linhas)), 3),
        "numeros_inventados": sum(l.get("numeros_inventados", False) for l in ok),
        "segundos_media": round(sum(l["segundos"] for l in linhas) / max(1, len(linhas)), 1),
        "segundos_max": max((l["segundos"] for l in linhas), default=0),
        "tokens_total": sum(t or 0 for _, t in chamadas),
        "sinais_magnus": [l.get("sinal") for l in linhas if l["agente"] == "MAGNUS"],
        "linhas": linhas,
    }


if __name__ == "__main__":
    modelo, arq, saida = sys.argv[1:4]
    reunioes = [json.loads(x) for x in open(arq, encoding="utf-8") if x.strip().startswith("{")]
    r = rodar(modelo, reunioes)
    Path(saida).write_text(json.dumps(r, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "linhas"}, ensure_ascii=False))
