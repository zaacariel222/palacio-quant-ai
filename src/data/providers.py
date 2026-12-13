"""Provedores de notícias, sentimento, on-chain e macro.

As implementações padrão são simuladas e rotuladas como tal; conectores
reais devem implementar as mesmas interfaces e registrar fontes reais.
Nenhum agente pode tratar dado simulado como fato de mercado.
"""
from __future__ import annotations

from datetime import datetime, timezone


class SimulatedNewsProvider:
    def latest(self, symbol: str) -> list[dict]:
        return [
            {
                "title": f"[simulado] Fluxo institucional em {symbol} segue monitorado por analistas",
                "source": "fonte simulada para desenvolvimento",
                "url": None,
                "published_at": datetime.now(timezone.utc).isoformat(),
                "reliability": 0.3,
                "impact_hint": "neutro",
            }
        ]


class SimulatedSentimentProvider:
    def snapshot(self, symbol: str) -> dict:
        return {
            "symbol": symbol,
            "sentiment_score": 0.12,  # -1 (medo extremo) a +1 (euforia extrema)
            "mention_volume_zscore": 0.4,
            "coordinated_campaign_suspected": False,
            "source": "simulado",
        }


class SimulatedOnchainProvider:
    def snapshot(self, symbol: str) -> dict:
        return {
            "symbol": symbol,
            "large_transfers_24h": 3,
            "exchange_netflow_usd": -1_200_000.0,
            "concentration_top100_pct": 12.5,
            "source": "simulado",
        }


class SimulatedMacroProvider:
    def snapshot(self) -> dict:
        return {
            "fed_funds_rate_pct": 5.25,
            "inflation_yoy_pct": 3.1,
            "dxy": 104.2,
            "global_liquidity_trend": "estável",
            "source": "simulado",
        }
