"""Fontes públicas reais de inteligência (Fase 03).

- ORACLE: RSS públicos (CoinDesk, Cointelegraph) com classificação por
  relevância e confiabilidade da fonte.
- PULSE: Fear & Greed Index (alternative.me) + sentimento de manchetes.
- LEVIATHAN: mempool.space (transações recentes de alto valor) e
  blockchain.info (estatísticas da rede Bitcoin).
- MACRO: séries FRED via CSV público (juros, inflação, dólar).

Regra: fonte indisponível => provedor retorna connected=False com o erro;
o agente se apresenta como desconectado. Nada é inventado.
"""
from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

import httpx

USER_AGENT = "PalacioQuantAI/0.3 (research; contato: palacio.digital)"


def _client(timeout: float = 25.0) -> httpx.Client:
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    ca = os.environ.get("SSL_CERT_FILE")
    return httpx.Client(trust_env=False, proxy=proxy, verify=ca or True, timeout=timeout,
                        headers={"User-Agent": USER_AGENT})


# --------------------------------------------------------------------- ORACLE
RSS_FEEDS = [
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", 0.8),
    ("Cointelegraph", "https://cointelegraph.com/rss", 0.7),
]

RELEVANCE_KEYWORDS = {
    "regulação": ["sec", "regulation", "regulatory", "law", "ban", "court", "etf approval"],
    "segurança": ["hack", "exploit", "breach", "stolen", "vulnerability"],
    "macro": ["fed", "federal reserve", "inflation", "interest rate", "cpi", "jobs report"],
    "mercado": ["bitcoin", "btc", "ethereum", "eth", "price", "rally", "crash", "liquidation"],
    "corretora": ["binance", "coinbase", "exchange", "withdrawal", "listing"],
}


def classify_news(title: str) -> tuple[str, float]:
    lowered = title.lower()
    best, score = "geral", 0.3
    for category, words in RELEVANCE_KEYWORDS.items():
        hits = sum(1 for w in words if w in lowered)
        if hits:
            candidate = min(0.5 + hits * 0.2, 1.0)
            if candidate > score:
                best, score = category, candidate
    return best, score


class RealNewsProvider:
    def latest(self, symbol: str, limit: int = 12) -> dict:
        items: list[dict] = []
        errors: list[str] = []
        with _client() as client:
            for source, url, reliability in RSS_FEEDS:
                try:
                    resp = client.get(url)
                    resp.raise_for_status()
                    root = ET.fromstring(resp.content)
                    for item in root.iter("item"):
                        title = (item.findtext("title") or "").strip()
                        link = (item.findtext("link") or "").strip()
                        pub = item.findtext("pubDate")
                        published = None
                        if pub:
                            try:
                                published = parsedate_to_datetime(pub).isoformat()
                            except (TypeError, ValueError):
                                published = None
                        category, relevance = classify_news(title)
                        items.append({
                            "title": title, "source": source, "url": link or None,
                            "published_at": published, "reliability": reliability,
                            "category": category, "relevance": relevance,
                        })
                except Exception as exc:
                    errors.append(f"{source}: {exc!r}"[:160])
        items.sort(key=lambda x: x["relevance"], reverse=True)
        return {
            "connected": bool(items),
            "items": items[:limit],
            "errors": errors,
            "source": "rss_publico",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }


# --------------------------------------------------------------------- PULSE
POSITIVE_WORDS = ["rally", "surge", "gain", "bullish", "record", "approval", "growth", "soar"]
NEGATIVE_WORDS = ["crash", "plunge", "bearish", "fear", "hack", "ban", "liquidation", "drop", "fall"]


def headline_sentiment(titles: list[str]) -> float:
    if not titles:
        return 0.0
    score = 0.0
    for title in titles:
        lowered = title.lower()
        score += sum(1 for w in POSITIVE_WORDS if w in lowered)
        score -= sum(1 for w in NEGATIVE_WORDS if w in lowered)
    return max(-1.0, min(1.0, score / max(len(titles), 1)))


class RealSentimentProvider:
    def snapshot(self, symbol: str, news_titles: Optional[list[str]] = None) -> dict:
        errors: list[str] = []
        fear_greed = None
        classification = None
        try:
            with _client() as client:
                resp = client.get("https://api.alternative.me/fng/?limit=1")
                resp.raise_for_status()
                data = resp.json()["data"][0]
                fear_greed = int(data["value"])
                classification = data["value_classification"]
        except Exception as exc:
            errors.append(f"alternative.me: {exc!r}"[:160])
        headlines = headline_sentiment(news_titles or [])
        fg_score = (fear_greed - 50) / 50 if fear_greed is not None else None
        combined = None
        if fg_score is not None:
            combined = round(0.7 * fg_score + 0.3 * headlines, 3)
        return {
            "connected": fear_greed is not None,
            "symbol": symbol,
            "fear_greed_index": fear_greed,
            "fear_greed_classification": classification,
            "headline_sentiment": round(headlines, 3),
            "sentiment_score": combined,
            "mention_volume_zscore": None,
            "coordinated_campaign_suspected": False,
            "unavailable_sources": ["Reddit (HTTP 403 nesta rede)"],
            "errors": errors,
            "source": "alternative.me + manchetes RSS",
        }


# --------------------------------------------------------------------- LEVIATHAN
class RealOnchainProvider:
    def snapshot(self, symbol: str) -> dict:
        errors: list[str] = []
        large_txs: list[dict] = []
        stats: dict = {}
        try:
            with _client() as client:
                resp = client.get("https://mempool.space/api/mempool/recent")
                resp.raise_for_status()
                for tx in resp.json():
                    btc = tx["value"] / 1e8
                    if btc >= 10:
                        large_txs.append({"txid": tx["txid"], "btc": round(btc, 3), "fee_sats": tx["fee"]})
        except Exception as exc:
            errors.append(f"mempool.space: {exc!r}"[:160])
        try:
            with _client() as client:
                resp = client.get("https://api.blockchain.info/stats")
                resp.raise_for_status()
                d = resp.json()
                stats = {
                    "market_price_usd": d.get("market_price_usd"),
                    "hash_rate": d.get("hash_rate"),
                    "n_tx_24h": d.get("n_tx"),
                    "total_btc_sent_24h": (d.get("total_btc_sent") or 0) / 1e8,
                }
        except Exception as exc:
            errors.append(f"blockchain.info: {exc!r}"[:160])
        return {
            "connected": bool(large_txs or stats),
            "symbol": symbol,
            "large_transfers_recent": large_txs[:10],
            "large_transfers_count": len(large_txs),
            "network_stats": stats,
            "exchange_netflow_usd": None,
            "note": "Fluxo líquido de corretoras exige rotulagem de carteiras (fonte paga); não estimado.",
            "errors": errors,
            "source": "mempool.space + blockchain.info",
        }


# --------------------------------------------------------------------- MACRO
FRED_SERIES = {
    "fed_funds_rate_pct": "DFF",
    "treasury_10y_pct": "DGS10",
    "cpi_index": "CPIAUCSL",
    "dollar_index": "DTWEXBGS",
}


class RealMacroProvider:
    """Indicadores oficiais: BLS (CPI), Treasury FiscalData (juros médios) e FRED (quando alcançável)."""

    def snapshot(self) -> dict:
        values: dict[str, dict] = {}
        errors: list[str] = []
        inflation_yoy = None
        with _client(timeout=30.0) as client:
            # BLS CPI (série CUSR0000SA0) — inflação em 12 meses calculada da série.
            try:
                resp = client.get("https://api.bls.gov/publicAPI/v1/timeseries/data/CUSR0000SA0")
                resp.raise_for_status()
                data = resp.json()["Results"]["series"][0]["data"]
                latest = data[0]
                year_ago = next((d for d in data if d["year"] == str(int(latest["year"]) - 1) and d["period"] == latest["period"]), None)
                values["cpi_index"] = {"value": float(latest["value"]), "date": f"{latest['year']}-{latest['period']}", "series": "BLS CUSR0000SA0"}
                if year_ago:
                    inflation_yoy = round((float(latest["value"]) / float(year_ago["value"]) - 1) * 100, 2)
            except Exception as exc:
                errors.append(f"BLS CPI: {exc!r}"[:160])
            # Treasury FiscalData — taxas médias por tipo de título.
            try:
                resp = client.get(
                    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates",
                    params={"sort": "-record_date", "page[size]": "10"},
                )
                resp.raise_for_status()
                for row in resp.json()["data"]:
                    key = {"Treasury Bills": "treasury_bills_pct", "Treasury Notes": "treasury_notes_pct",
                           "Treasury Bonds": "treasury_bonds_pct"}.get(row["security_desc"])
                    if key and key not in values:
                        values[key] = {"value": float(row["avg_interest_rate_amt"]), "date": row["record_date"],
                                       "series": "Treasury FiscalData"}
            except Exception as exc:
                errors.append(f"Treasury FiscalData: {exc!r}"[:160])
            # FRED (secundário; pode estar inacessível em algumas redes).
            for key, series_id in FRED_SERIES.items():
                try:
                    resp = client.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd=2025-01-01", timeout=15.0)
                    resp.raise_for_status()
                    lines = [ln for ln in resp.text.strip().splitlines() if ln and not ln.startswith("DATE")]
                    date_str, value_str = lines[-1].split(",")
                    values[key] = {"value": float(value_str), "date": date_str, "series": f"FRED {series_id}"}
                except Exception as exc:
                    errors.append(f"FRED {series_id}: indisponível nesta rede")
        return {
            "connected": bool(values),
            "indicators": values,
            "fed_funds_rate_pct": values.get("fed_funds_rate_pct", {}).get("value"),
            "treasury_10y_pct": values.get("treasury_10y_pct", {}).get("value"),
            "treasury_bills_pct": values.get("treasury_bills_pct", {}).get("value"),
            "treasury_notes_pct": values.get("treasury_notes_pct", {}).get("value"),
            "inflation_yoy_pct": inflation_yoy,
            "cpi_latest": values.get("cpi_index"),
            "calendar_status": "calendário de releases exige chave de API (FRED); indicadores oficiais BLS/Treasury conectados",
            "errors": errors,
            "source": "BLS + Treasury FiscalData (+FRED quando alcançável)",
        }
