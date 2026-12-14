"""Fase 06.4 — execução de ponta a ponta dos 24 agentes sobre candles REAIS (somente simulação, sem rede, sem IA paga).

Uso: python research/fase064/auditoria_agentes.py <prospectivo.sqlite do trabalhador> <saída.json>
Roda o pipeline oficial duas vezes sobre os mesmos 300 candles de 1 h fechados de BTCUSDT:
  1. sem IA (configuração atual: APIs pagas desligadas) — o MAGNUS decide WAIT e diz por quê;
  2. modo de regras (PALACIO_RULES_FALLBACK) — decisão determinística passando pelo motor de risco.
Registra, por agente: status, modo, resumo, objeções e tempo. Fontes secundárias ficam vazias de propósito
(sem rede): o resultado mostra o comportamento declarado quando elas faltam.
"""
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from palacio.agents.registry import load_agents  # noqa: E402
from palacio.ai.gateway import Gateway  # noqa: E402
from palacio.ai.providers import PROVIDERS, Provider  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.orchestrator.pipeline import Pipeline  # noqa: E402
from palacio.risk.engine import RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Quote  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402


def sem_rede(*_a, **_k):
    raise RuntimeError("chamada de rede bloqueada na auditoria")


def rodar(candles, fallback: bool):
    store = Store()
    engine = RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))
    broker = SimulatedBroker(engine, D("10000"), store=store)
    gateway = Gateway(ROOT / "config/models.yaml", store, {n: Provider(n, {}, sem_rede) for n in PROVIDERS}, max_daily_usd=0)
    pipe = Pipeline(load_agents(ROOT / "config"), gateway, broker, store, fallback)
    last = candles[-1]
    now = datetime.fromtimestamp((last.open_time + 3_600_000 + 5_000) / 1000, timezone.utc)
    q = {"BTCUSDT": Quote(symbol="BTCUSDT", price=D(str(last.close)), volatility_pct=None, observed_at=now, source="binance_rest")}
    ctx = Context(symbol="BTCUSDT", interval="1h", candles=candles, quotes=q, source="binance_rest(gravado pelo trabalhador)",
                  now=now, portfolio=broker.portfolio, limits=engine.limits)
    t0 = time.monotonic()
    m = pipe.run(ctx)
    return {"duracao_ms": round((time.monotonic() - t0) * 1000), "decisao": m["decision"]["action"],
            "motivo_wait": m["motivo_wait"], "risco_aprovou": m["risk_approved"], "ordem_simulada": bool(m["fill"]),
            "custo_ia_usd": m["ai_cost_usd"],
            "agentes": {r["agent"]: {"status": r["status"], "modo": r.get("mode"), "resumo": r["summary"][:220],
                                     "objecoes": r.get("objections", []), "sinal": r.get("signal")} for r in m["reports"]}}


def main():
    db, saida = sys.argv[1], sys.argv[2]
    con = sqlite3.connect(f"file:{Path(db).as_posix()}?mode=ro", uri=True)
    rows = con.execute("SELECT t,o,h,l,c,v FROM candles WHERE simbolo='BTCUSDT' ORDER BY t DESC LIMIT 300").fetchall()[::-1]
    candles = [Candle(open_time=t, open=o, high=h, low=l, close=c, volume=v) for t, o, h, l, c, v in rows]
    out = {"natureza": "auditoria de execução (não é medida de rentabilidade)", "ativo": "BTCUSDT", "intervalo": "1h",
           "candles": len(candles), "primeiro_utc": datetime.fromtimestamp(rows[0][0] / 1000, timezone.utc).isoformat(),
           "ultimo_utc": datetime.fromtimestamp(rows[-1][0] / 1000, timezone.utc).isoformat(),
           "sem_ia": rodar(candles, False), "modo_regras": rodar(candles, True)}
    Path(saida).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), "utf-8")
    for k in ("sem_ia", "modo_regras"):
        r = out[k]
        st = {}
        for a in r["agentes"].values():
            st[a["status"]] = st.get(a["status"], 0) + 1
        print(k, "agentes:", len(r["agentes"]), st, "decisão:", r["decisao"], "| motivo:", r["motivo_wait"], "| custo IA:", r["custo_ia_usd"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
