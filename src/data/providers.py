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
    def snapshot(self, symbol: str, news_titles=None) -> dict:
        return {
            "connected": True,
            "symbol": symbol,
            "sentiment_score": 0.12,
            "fear_greed_index": None,
            "fear_greed_classification": None,
            "headline_sentiment": 0.0,
            "mention_volume_zscore": 0.4,
            "coordinated_campaign_suspected": False,
            "source": "simulado",
        }


class SimulatedOnchainProvider:
    def snapshot(self, symbol: str) -> dict:
        return {
            "connected": True,
            "symbol": symbol,
            "large_transfers_count": 3,
            "large_transfers_recent": [],
            "network_stats": {},
            "exchange_netflow_usd": None,
            "source": "simulado",
        }


class SimulatedMacroProvider:
    def snapshot(self) -> dict:
        return {
            "connected": True,
            "indicators": {},
            "fed_funds_rate_pct": 5.25,
            "source": "simulado",
        }
