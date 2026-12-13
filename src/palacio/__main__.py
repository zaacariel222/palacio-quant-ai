"""CLI: python -m palacio <sync|backtest|cycle|halt|resume>"""
import argparse
import json
import logging
import time

from palacio.data.binance import INTERVAL_MS, SYMBOLS, BinanceClient, CandleCache, sync
from palacio.research import GRIDS, evaluate
from palacio.service import JsonFormatter, Service


def main() -> None:
    parser = argparse.ArgumentParser(prog="palacio", description="PALÁCIO QUANT AI (simulação)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "backtest"):
        p = commands.add_parser(name)
        p.add_argument("--symbol", choices=SYMBOLS, default="BTCUSDT")
        p.add_argument("--interval", choices=list(INTERVAL_MS), default="1h")
        p.add_argument("--db", default="data/market.db")
        if name == "sync":
            p.add_argument("--days", type=int, default=365)
        else:
            p.add_argument("--strategy", choices=list(GRIDS), default="sma_cross")
    for name in ("cycle", "halt", "resume"):
        commands.add_parser(name)
    args = parser.parse_args()

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler])

    if args.command in ("sync", "backtest"):
        from pathlib import Path
        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
        cache = CandleCache(args.db)
        if args.command == "sync":
            start = int((time.time() - args.days * 86_400) * 1000)
            out = sync(BinanceClient(), cache, args.symbol, args.interval, start).model_dump()
        else:
            out = evaluate(cache.load(args.symbol, args.interval), args.interval, args.strategy)
    else:
        service = Service()
        if args.command == "cycle":
            out = service.run_once() or {"sem_novas_reunioes": True, "erros": service.errors}
        else:
            service.emergency_stop() if args.command == "halt" else service.resume()
            out = {"halted": args.command == "halt"}
    print(json.dumps(out, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
