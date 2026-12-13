"""Serviço contínuo da PALÁCIO QUANT AI (independente do navegador).

- Consome o WebSocket da Binance (bookTicker + kline 15m).
- Dispara ciclos por evento: fechamento de candle de 15m, movimento
  relevante de preço (>1,5% desde o último ciclo) ou heartbeat horário.
  Agentes não processam sem necessidade.
- Monitora integridade: WebSocket caído ou dados velhos bloqueiam
  operações via trava do orquestrador.
- Estado persiste em SQLite (carteira, mercado, memória, auditoria):
  reiniciar não perde histórico.

Uso:  python -m service.runner [--symbol BTCUSDT] [--once]
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.binance_ws import BinanceWSClient
from events.catalog import EventType
from orchestrator.cycle import Orchestrator

PRICE_MOVE_TRIGGER_PCT = 1.5
HEARTBEAT = timedelta(hours=1)


class ContinuousService:
    def __init__(self, symbol: str = "BTCUSDT") -> None:
        self.symbol = symbol
        self.orch = Orchestrator(data_source="binance")
        self.ws = BinanceWSClient(on_message=self._on_message)
        self.orch.ws = self.ws
        self.last_cycle_at: datetime | None = None
        self.last_cycle_price: float | None = None
        self.last_extraordinary_at: datetime | None = None
        self.started_at: datetime | None = None
        self.cycles_completed = 0
        self._cycle_lock = asyncio.Lock()

    async def _on_message(self, msg: dict) -> None:
        self.orch.store.update_tick(msg)
        if msg["type"] == "kline" and msg.get("closed") and msg["symbol"] == self.symbol:
            await self._maybe_cycle("fechamento de candle 15m")
        elif msg["type"] == "book_ticker" and msg["symbol"] == self.symbol:
            mid = (msg["bid"] + msg["ask"]) / 2
            if self.last_cycle_price:
                move = abs(mid / self.last_cycle_price - 1) * 100
                if move >= PRICE_MOVE_TRIGGER_PCT:
                    await self._maybe_cycle(f"movimento de {move:.2f}%")
            if self.last_cycle_at and datetime.now(timezone.utc) - self.last_cycle_at >= HEARTBEAT:
                await self._maybe_cycle("heartbeat horário")

    def _write_status(self) -> None:
        import json
        import os
        from pathlib import Path

        status = {
            "pid": os.getpid(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_cycle_at": self.last_cycle_at.isoformat() if self.last_cycle_at else None,
            "cycles_completed": self.cycles_completed,
            "symbol": self.symbol,
            "environment": "simulation",
            "websocket_healthy": self.ws.healthy if self.ws else None,
            "integrity": self.orch.last_integrity,
        }
        path = Path("data/service_status.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")

    async def _maybe_cycle(self, trigger: str) -> None:
        if self._cycle_lock.locked():
            return
        async with self._cycle_lock:
            meeting = await asyncio.to_thread(self.orch.run_cycle, self.symbol, trigger)
            self.cycles_completed += 1
            self.last_cycle_at = datetime.now(timezone.utc)
            self._write_status()
            prices = self.orch.store.latest_tick.get(self.symbol)
            if prices and prices.get("bid"):
                self.last_cycle_price = (prices["bid"] + prices["ask"]) / 2
            print(f"[{self.last_cycle_at.isoformat()}] ciclo ({trigger}): "
                  f"{meeting.final_decision.decision.value if meeting.final_decision else 'sem decisão'}", flush=True)
            # Reunião extraordinária por gatilhos (com cooldown de 30 min).
            triggers = self.orch.evaluate_extraordinary_triggers(
                meeting, getattr(self.orch, "last_context_data", {})
            )
            now = datetime.now(timezone.utc)
            if triggers and (self.last_extraordinary_at is None or now - self.last_extraordinary_at >= timedelta(minutes=30)):
                self.last_extraordinary_at = now
                print(f"[{now.isoformat()}] reunião extraordinária: {'; '.join(triggers)}", flush=True)
                meeting = await asyncio.to_thread(
                    self.orch.run_cycle, self.symbol, f"extraordinária: {'; '.join(triggers)}"
                )
                print(f"[{datetime.now(timezone.utc).isoformat()}] extraordinária concluída: "
                      f"{meeting.final_decision.decision.value if meeting.final_decision else 'sem decisão'}", flush=True)

    async def run(self) -> None:
        self.started_at = datetime.now(timezone.utc)
        print("PALÁCIO QUANT AI — serviço contínuo iniciado (simulação, dados reais Binance).", flush=True)
        self._write_status()
        ws_task = asyncio.create_task(self.ws.run())
        await asyncio.sleep(6)  # dá tempo ao WebSocket de conectar e receber mensagens
        await self._maybe_cycle("inicialização")
        await ws_task


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--once", action="store_true", help="executa um único ciclo e sai")
    args = parser.parse_args()
    if args.once:
        orch = Orchestrator(data_source="binance")
        meeting = orch.run_cycle(args.symbol, trigger="manual")
        print(f"Decisão: {meeting.final_decision.decision.value if meeting.final_decision else '—'}")
        print(f"Justificativa: {meeting.final_decision.rationale if meeting.final_decision else '—'}")
        return
    service = ContinuousService(args.symbol)
    try:
        asyncio.run(service.run())
    except KeyboardInterrupt:
        print("Serviço encerrado.")


if __name__ == "__main__":
    main()
