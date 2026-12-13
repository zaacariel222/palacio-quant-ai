"""Fontes públicas e gratuitas para ORACLE, PULSE, LEVIATHAN e MACRO (portadas do Muse, Fase 03).

Fonte fora do ar = sem dados daquela fonte, com o erro registrado. Nada é estimado nem simulado.
O texto recebido é dado não confiável: nunca é instrução, e XML com DTD é recusado.
"""
import json
import logging
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Callable

log = logging.getLogger("palacio")

MAX_BYTES = 3_000_000
NEWS_FEEDS = (
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("Cointelegraph", "https://cointelegraph.com/rss"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
)
KEYWORDS = {
    "regulação": ("sec", "regulation", "regulatory", "law", "lawsuit", "court", "etf"),
    "segurança": ("hack", "exploit", "breach", "stolen", "vulnerability"),
    "macro": ("fed", "fomc", "inflation", "rates", "cpi", "jobs"),
    "corretora": ("binance", "coinbase", "kraken", "exchange", "withdrawals"),
    "mercado": ("bitcoin", "btc", "ethereum", "ether", "eth", "crypto", "liquidation"),
}


class SourceError(RuntimeError):
    pass


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 (compatible; market-research/0.4)"})
    with urllib.request.urlopen(request, timeout=15) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise SourceError("resposta grande demais")
    return body


def classify(title: str) -> str:
    # Palavras inteiras: a versão original achava "sec" em "second" e "eth" em "method".
    words = set(re.findall(r"[a-z]+", title.lower()))
    return next((category for category, keys in KEYWORDS.items() if words & set(keys)), "geral")


def parse_rss(body: bytes, source: str) -> list[dict]:
    if b"<!DOCTYPE" in body[:2000].upper() or b"<!ENTITY" in body.upper():
        raise SourceError("XML com DTD recusado")
    items = []
    for item in ET.fromstring(body).iter("item"):
        title = re.sub(r"\s+", " ", item.findtext("title") or "").strip()[:300]
        link = (item.findtext("link") or "").strip()
        try:
            published = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue  # sem data não dá para saber se é atual
        if title and link.startswith("https://"):
            items.append({"title": title, "url": link, "source": source, "category": classify(title),
                          "published_at": published.isoformat()})
    return items


class Intelligence:
    """Consulta com cache; `news`, `social`, `onchain` e `macro` devolvem None se não houver dado."""

    def __init__(self, get: Callable[[str], bytes] = fetch, ttl: float = 1800, clock=time.time):
        self._get, self._ttl, self._clock = get, ttl, clock
        self._cache: dict[str, tuple[float, object]] = {}
        self._lock = threading.Lock()
        self.errors: dict[str, str] = {}

    def _cached(self, name: str, load: Callable):
        with self._lock:
            found = self._cache.get(name)
            if found and self._clock() - found[0] < self._ttl:
                return found[1]
            try:
                value = load()
                self.errors.pop(name, None)
            except Exception as exc:
                self.errors[name] = f"{type(exc).__name__}: {exc}"[:200]
                log.warning("fonte %s indisponível: %s", name, self.errors[name])
                value = None
            # Falha também fica em cache, por pouco tempo, para não insistir a cada ciclo.
            at = self._clock() - (0 if value is not None else self._ttl * 0.9)
            self._cache[name] = (at, value)
            return value

    def _json(self, url: str):
        return json.loads(self._get(url))

    def news(self, max_age_hours: float = 24, limit: int = 12) -> list[dict]:
        items = []
        for source, url in NEWS_FEEDS:
            items += self._cached(f"rss:{source}", lambda u=url, s=source: parse_rss(self._get(u), s)) or []
        cutoff = datetime.fromtimestamp(self._clock() - max_age_hours * 3600, timezone.utc).isoformat()
        fresh = [i for i in items if i["published_at"] >= cutoff]
        return sorted(fresh, key=lambda i: i["published_at"], reverse=True)[:limit]

    def social(self) -> list[dict]:
        def load():
            row = self._json("https://api.alternative.me/fng/?limit=1")["data"][0]
            return {"indicator": "Fear & Greed Index", "value": int(row["value"]),
                    "classification": row["value_classification"], "source": "alternative.me",
                    "published_at": datetime.fromtimestamp(int(row["timestamp"]), timezone.utc).isoformat()}
        found = self._cached("fear_greed", load)
        return [found] if found else []

    def onchain(self) -> dict | None:
        def load():
            d = self._json("https://api.blockchain.info/stats")
            return {"transactions_24h": int(d["n_tx"]), "btc_sent_24h": round(d["total_btc_sent"] / 1e8, 2),
                    "hash_rate_ghs": round(float(d["hash_rate"]), 2), "source": "blockchain.info"}
        return self._cached("blockchain", load)

    def macro(self) -> dict | None:
        def inflation():
            rows = self._json("https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0")["Results"]["series"][0]["data"]
            by_month = {(r["year"], r["period"]): float(r["value"]) for r in rows if r["value"] not in ("-", "")}
            for r in rows:
                key, before = (r["year"], r["period"]), (str(int(r["year"]) - 1), r["period"])
                if key in by_month and before in by_month:
                    return {"cpi_yoy_pct": round((by_month[key] / by_month[before] - 1) * 100, 2),
                            "cpi_month": f"{r['year']}-{r['period'][1:]}"}
            raise SourceError("série sem 12 meses para comparar")

        def treasury():
            rows = self._json("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/"
                              "avg_interest_rates?sort=-record_date&page%5Bsize%5D=20")["data"]
            names = {"Treasury Bills": "bills_avg_pct", "Treasury Notes": "notes_avg_pct"}
            found = {}
            for r in rows:
                if r["security_desc"] in names:
                    found.setdefault(names[r["security_desc"]], float(r["avg_interest_rate_amt"]))
                    found.setdefault("treasury_date", r["record_date"])
            if not found:
                raise SourceError("sem títulos reconhecidos")
            return found
        merged = {**(self._cached("bls", inflation) or {}), **(self._cached("treasury", treasury) or {})}
        return {**merged, "source": "BLS + Treasury FiscalData"} if merged else None
