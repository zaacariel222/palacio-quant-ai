"""Demonstração com dados SINTÉTICOS (passeio aleatório). Não representa o mercado."""
import argparse
import random
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from palacio.orchestrator.cycle import Candle, run_cycle  # noqa: E402
from palacio.risk.engine import RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import utcnow  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--steps", type=int, default=500)
    args.add_argument("--seed", type=int, default=7)
    args.add_argument("--db", default=":memory:")
    opts = args.parse_args()

    rng = random.Random(opts.seed)
    broker = SimulatedBroker(RiskEngine(load_limits(ROOT / "config/risk_limits.yaml")), Decimal("10000"))
    store = Store(opts.db)
    candles, price, clock = [], 100.0, utcnow()
    decisions: dict[str, int] = {}
    blocked = 0
    for _ in range(opts.steps):
        price *= 1 + rng.gauss(0.0003, 0.01)
        candles.append(Candle(high=price * 1.005, low=price * 0.995, close=price,
                              volume=rng.uniform(50, 150)))
        clock += timedelta(hours=1)
        meeting = run_cycle("BTCUSDT", candles[-200:], clock, f"sintetico:seed={opts.seed}",
                            broker, store, clock)
        decisions[meeting.decision.action] = decisions.get(meeting.decision.action, 0) + 1
        blocked += meeting.risk_approved is False

    p = broker.portfolio
    equity = p.cash + p.positions.get("BTCUSDT", Decimal(0)) * Decimal(str(round(price, 2)))
    print("DADOS SINTÉTICOS - não é resultado de mercado")
    print(f"ciclos={opts.steps} decisões={ {str(k): v for k, v in decisions.items()} }")
    print(f"execuções={len(broker.fills)} bloqueios_de_risco={blocked}")
    print(f"patrimônio final={equity:.2f} (inicial 10000.00)")
    print(f"auditoria íntegra={store.verify_audit()}")


if __name__ == "__main__":
    main()
