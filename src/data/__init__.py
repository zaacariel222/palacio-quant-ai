"""Camada de dados da PALÁCIO QUANT AI."""
from .binance_rest import SYMBOLS, TIMEFRAMES, BinanceRestClient, RateLimiter, validate_candles
from .binance_ws import BinanceWSClient, build_stream_url, parse_message
from .market_data import BinancePublicData, SyntheticMarketData, candles_to_frame
from .market_store import MarketStore
from .providers import (
    SimulatedMacroProvider,
    SimulatedNewsProvider,
    SimulatedOnchainProvider,
    SimulatedSentimentProvider,
)

__all__ = [
    "SYMBOLS", "TIMEFRAMES", "BinanceRestClient", "RateLimiter", "validate_candles",
    "BinanceWSClient", "build_stream_url", "parse_message", "MarketStore",
    "BinancePublicData", "SyntheticMarketData", "candles_to_frame",
    "SimulatedMacroProvider", "SimulatedNewsProvider",
    "SimulatedOnchainProvider", "SimulatedSentimentProvider",
]
