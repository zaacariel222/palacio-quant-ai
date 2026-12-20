"""CLI: python -m palacio <sync|backtest|cycle|worker|healthcheck|validate-binance|halt|resume|testnet-*>"""
import argparse
import json
import logging
import os
import signal
import sys
import threading
import time
from pathlib import Path

from palacio.vigia_trabalhador import Vigia, abrir_memoria, escalar_no_servico
from palacio.data.binance import INTERVAL_MS, SYMBOLS, BinanceClient, CandleCache, sync
from palacio.research import GRIDS, evaluate
from palacio.service import BEAT_LIMIT, JsonFormatter, Service



def configurar_logs() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler])


def run_worker(preparar=None) -> int:
    """`preparar(service)`: ponto onde um lançador experimental anexa o que o código oficial não importa."""
    service = Service()
    service.store.put("autorrecuperacao_ativa", False)
    if preparar:
        preparar(service)
    service.bus.start()
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: service.stop())
    thread = threading.Thread(target=service.run_forever, daemon=True, name="worker")
    thread.start()
    vigia = Vigia(abrir_memoria(), escalar_no_servico(service))
    while thread.is_alive():
        thread.join(timeout=5)
        if vigia.passo(service.progresso()) == "reiniciar":
            os._exit(1)  # o Docker recria o processo, que concilia antes de retomar
    return 0


def healthcheck() -> int:
    services = Service().services()
    worker = services.get("worker", {"status": "down"})
    print(json.dumps(services, ensure_ascii=False))
    # Erro da corretora não é motivo para reiniciar; silêncio do processo, sim.
    return 0 if worker["status"] != "down" and worker.get("age_seconds", BEAT_LIMIT) < BEAT_LIMIT else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="palacio", description="PALÁCIO QUANT AI (simulação)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "backtest"):
        p = commands.add_parser(name)
        p.add_argument("--symbol", choices=SYMBOLS, default="BTCUSDT")
        p.add_argument("--interval", choices=list(INTERVAL_MS), default="1h")
        p.add_argument("--db", default=None, help="padrão: DATABASE_URL ou data/market.db")
        if name == "sync":
            p.add_argument("--days", type=int, default=365)
        else:
            p.add_argument("--strategy", choices=list(GRIDS), default="sma_cross")
    for name in ("cycle", "worker", "healthcheck", "validate-binance", "halt", "resume", "telegram", "telegram-verificar", "relatorio-manha", "oportunidades"):
        p = commands.add_parser(name)
        if name == "halt":
            p.add_argument("--liquidate", action="store_true", help="encerra também as posições simuladas")
    from palacio.exchange.cli import adicionar_comandos
    adicionar_comandos(commands)
    args = parser.parse_args()

    configurar_logs()

    if args.command.startswith("testnet-"):
        from palacio.exchange.cli import executar
        return executar(args)
    if args.command == "worker":
        return run_worker()
    if args.command == "oportunidades":
        from palacio.desempenho_ia import main as oportunidades
        return oportunidades()
    if args.command == "relatorio-manha":
        from palacio.relatorio_manha import main as manha
        return manha()
    if args.command in ("telegram", "telegram-verificar"):
        from palacio.telegram_bot import main as telegram
        return telegram(verificar_so=args.command == "telegram-verificar")
    if args.command == "healthcheck":
        return healthcheck()
    if args.command == "validate-binance":
        from palacio.data.validation import validate
        out = validate()
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
        return 0 if out["ok"] else 1
    if args.command in ("sync", "backtest"):
        target = args.db or os.environ.get("DATABASE_URL") or "data/market.db"
        if "://" not in target:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
        cache = CandleCache(target)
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
            out = (service.emergency_stop(liquidate=args.liquidate) if args.command == "halt"
                   else service.resume())
    print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
