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

from palacio.data.fontes import next_meeting, parse_fees, parse_fomc

log = logging.getLogger("palacio")

MAX_BYTES = 3_000_000
BINANCE_CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=10&catalogId="
NEWS_FEEDS = (
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("Cointelegraph", "https://cointelegraph.com/rss"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
    # Fase 14.1: alternativas gratuitas (o CoinDesk responde 429 ao IP da VPS). Todas RSS públicas com pubDate.
    ("Decrypt", "https://decrypt.co/feed"),
    ("The Block", "https://www.theblock.co/rss.xml"),
    ("CryptoSlate", "https://cryptoslate.com/feed/"),
    ("Bitcoin Magazine", "https://bitcoinmagazine.com/.rss/full/"),
    # Fase 19: fontes OFICIAIS gratuitas (sem chave, sem cadastro), testadas a partir da VPS em 15/12.
    ("SEC", "https://www.sec.gov/news/pressreleases.rss"),
    ("CFTC", "https://www.cftc.gov/RSS/RSSGP/rssgp.xml"),
    ("Binance listagens", BINANCE_CMS + "48"),
    ("Binance deslistagens", BINANCE_CMS + "161"),
)
PARSERS = {"Binance listagens": "binance", "Binance deslistagens": "binance"}   # demais: RSS
# Confiabilidade DECLARADA da fonte (não é nota de qualidade da notícia): oficial > imprensa especializada.
# A notícia publicada por mais de uma fonte independente fica marcada como corroborada.
CONFIABILIDADE = {
    "Federal Reserve": "oficial", "SEC": "oficial", "CFTC": "oficial",
    "Binance listagens": "oficial (corretora)", "Binance deslistagens": "oficial (corretora)",
    "CoinDesk": "imprensa especializada", "The Block": "imprensa especializada", "Decrypt": "imprensa especializada",
    "Cointelegraph": "imprensa especializada", "CryptoSlate": "imprensa especializada",
    "Bitcoin Magazine": "imprensa especializada (linha editorial pró-Bitcoin)",
}
_VAZIAS = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "as", "is", "at", "by", "with", "after", "from", "its"}


def _palavras(titulo: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", titulo.lower()) if w not in _VAZIAS and len(w) > 1}


def deduplicar(itens: list[dict], limiar: float = 0.6, janela_h: float = 12) -> list[dict]:
    """Mesma notícia em fontes diferentes vira UM item (o publicado primeiro), com `fontes` e `corroborada`.
    Igual = mesma URL sem parâmetros, ou títulos com Jaccard >= limiar publicados a menos de `janela_h` horas."""
    saida: list[dict] = []
    for item in sorted(itens, key=lambda i: i["published_at"]):
        url, pal, quando = item["url"].split("?")[0].rstrip("/"), _palavras(item["title"]), datetime.fromisoformat(item["published_at"])
        for kept in saida:
            perto = abs((datetime.fromisoformat(kept["published_at"]) - quando).total_seconds()) <= janela_h * 3600
            kp = _palavras(kept["title"])
            jac = len(pal & kp) / len(pal | kp) if pal | kp else 0.0
            if url == kept["url"].split("?")[0].rstrip("/") or (perto and jac >= limiar):
                if item["source"] not in kept["fontes"]:
                    kept["fontes"].append(item["source"])
                kept["corroborada"] = len(kept["fontes"]) > 1
                break
        else:
            saida.append({**item, "fontes": [item["source"]], "corroborada": False,
                          "confiabilidade": CONFIABILIDADE.get(item["source"], "não classificada")})
    return saida
KEYWORDS = {
    "regulação": ("sec", "regulation", "regulatory", "law", "lawsuit", "court", "etf"),
    "segurança": ("hack", "exploit", "breach", "stolen", "vulnerability"),
    "macro": ("fed", "fomc", "inflation", "rates", "cpi", "jobs"),
    "corretora": ("binance", "coinbase", "kraken", "exchange", "withdrawals"),
    "mercado": ("bitcoin", "btc", "ethereum", "ether", "eth", "crypto", "liquidation"),
}
FOMC_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FEES_URL = "https://mempool.space/api/v1/fees/recommended"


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


def parse_binance(body: bytes, source: str) -> list[dict]:
    """Anúncios oficiais da Binance (JSON público do CMS): título, data de publicação em ms e código do artigo."""
    items = []
    for cat in (json.loads(body).get("data") or {}).get("catalogs") or []:
        for a in cat.get("articles") or []:
            title = re.sub(r"\s+", " ", str(a.get("title") or "")).strip()[:300]
            code, ms = str(a.get("code") or ""), a.get("releaseDate")
            if not title or not re.fullmatch(r"[0-9a-f]{16,64}", code) or not isinstance(ms, (int, float)):
                continue
            items.append({"title": title, "url": f"https://www.binance.com/en/support/announcement/detail/{code}",
                          "source": source, "category": "corretora",
                          "published_at": datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()})
    return items


def _retry_after(exc: Exception) -> float | None:
    """Segundos pedidos pelo provedor no cabeçalho Retry-After (só a forma numérica)."""
    headers = getattr(exc, "headers", None)
    valor = headers.get("Retry-After") if headers is not None else None
    try:
        return float(valor) if valor is not None else None
    except (TypeError, ValueError):
        return None


class Intelligence:
    """Consulta com cache; `news`, `social`, `onchain` e `macro` devolvem None se não houver dado."""

    def __init__(self, get: Callable[[str], bytes] = fetch, ttl: float = 1800, clock=time.time):
        self._get, self._ttl, self._clock = get, ttl, clock
        self._cache: dict[str, tuple[float, object]] = {}
        self._lock = threading.Lock()          # protege só os dicionários
        self._locks: dict[str, threading.Lock] = {}  # um por fonte: fonte lenta não bloqueia as outras
        self.errors: dict[str, str] = {}
        self._seguidas_429: dict[str, int] = {}   # Fase 18: espera crescente para quem insiste em 429
        self.retry_after: dict[str, float] = {}       # Fase 19: respeita o Retry-After do provedor
        self.proxima_tentativa: dict[str, float] = {}

    def _cached(self, name: str, load: Callable):
        with self._lock:
            per_source = self._locks.setdefault(name, threading.Lock())
        with per_source:
            with self._lock:
                found = self._cache.get(name)
            if found and self._clock() - found[0] < self._ttl:
                return found[1]
            try:
                value = load()
                with self._lock:
                    self.errors.pop(name, None)
            except Exception as exc:
                with self._lock:
                    self.errors[name] = f"{type(exc).__name__}: {exc}"[:200]
                    self.retry_after[name] = _retry_after(exc) or 0.0
                log.warning("fonte %s indisponível: %s", name, self.errors[name])
                value = None
            # Falha também fica em cache, por pouco tempo, para não insistir a cada ciclo. Limite de requisições
            # (HTTP 429) espera o TTL inteiro: insistir só prolonga o bloqueio.
            erro = self.errors.get(name, "")
            if value is not None or "429" not in erro:
                self._seguidas_429.pop(name, None)
                at = self._clock() - (0 if value is not None else self._ttl * 0.9)
            else:
                # Fase 18: 429 repetido (CoinDesk bloqueia o IP da VPS): TTL, 2×, 4× … até 12 h sem consultar.
                k = self._seguidas_429[name] = self._seguidas_429.get(name, 0) + 1
                espera = max(min(self._ttl * 2 ** (k - 1), 43200), self.retry_after.get(name) or 0.0)
                self.proxima_tentativa[name] = self._clock() + espera     # Fase 19: visível no monitor de fontes
                at = self._clock() + espera - self._ttl
            with self._lock:
                self._cache[name] = (at, value)
            return value

    def gather(self, deadline_s: float = 20.0) -> dict:
        """Fase 06.4: as quatro fontes secundárias em paralelo, com prazo TOTAL.
        Fonte que não respondeu no prazo entra vazia (registrada em errors) e o ciclo segue; ela continua
        carregando em segundo plano e fica no cache para o próximo ciclo. Nada é estimado no lugar."""
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as Late
        empty = {"news": [], "social": [], "onchain": None, "macro": None}
        pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="fonte")
        jobs = {name: pool.submit(getattr(self, name)) for name in empty}
        end, out = time.monotonic() + deadline_s, {}
        for name, job in jobs.items():
            try:
                out[name] = job.result(timeout=max(0.0, end - time.monotonic()))
            except Late:
                out[name] = empty[name]
                with self._lock:
                    self.errors[f"prazo:{name}"] = f"sem resposta em {deadline_s:g} s; ciclo seguiu sem esta fonte"
                log.warning("fonte %s sem resposta em %ss; ciclo segue sem ela", name, deadline_s)
            except Exception as exc:  # noqa: BLE001
                out[name] = empty[name]
                with self._lock:
                    self.errors[f"falha:{name}"] = f"{type(exc).__name__}: {exc}"[:200]
            else:
                with self._lock:
                    self.errors.pop(f"prazo:{name}", None)
                    self.errors.pop(f"falha:{name}", None)
        pool.shutdown(wait=False, cancel_futures=True)
        return out

    def _json(self, url: str):
        return json.loads(self._get(url))

    def news(self, max_age_hours: float = 24, limit: int = 12) -> list[dict]:
        items = []
        for source, url in NEWS_FEEDS:
            parser = parse_binance if PARSERS.get(source) == "binance" else parse_rss
            items += self._cached(f"rss:{source}", lambda u=url, s=source, f=parser: f(self._get(u), s)) or []
        agora = self._clock()
        cutoff = datetime.fromtimestamp(agora - max_age_hours * 3600, timezone.utc).isoformat()
        futuro = datetime.fromtimestamp(agora + 15 * 60, timezone.utc).isoformat()   # data no futuro = data inválida
        fresh = [{**i, "idade_min": round((agora - datetime.fromisoformat(i["published_at"]).timestamp()) / 60)}
                 for i in items if cutoff <= i["published_at"] <= futuro]
        return sorted(deduplicar(fresh), key=lambda i: i["published_at"], reverse=True)[:limit]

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
        stats = self._cached("blockchain", load)
        fees = self._cached("mempool", lambda: parse_fees(self._get(FEES_URL)))
        if not stats and not fees:
            return None
        sources = [s for s, v in (("blockchain.info", stats), ("mempool.space", fees)) if v]
        return {**(stats or {}), **(fees or {}), "source": " + ".join(sources)}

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
        def calendar():
            today = datetime.fromtimestamp(self._clock(), timezone.utc).date()
            found = next_meeting(parse_fomc(self._get(FOMC_URL)), today)
            if not found:
                raise SourceError("calendário sem reunião futura reconhecida")
            return {"fomc_proxima_inicio": found["inicio"], "fomc_proxima_fim": found["fim"],
                    "fomc_dias_ate": found["dias_ate"], "fomc_com_projecoes": found["com_projecoes"]}
        parts = (("BLS", self._cached("bls", inflation)), ("Treasury FiscalData", self._cached("treasury", treasury)),
                 ("Federal Reserve", self._cached("fomc", calendar)))
        merged = {k: v for _, d in parts if d for k, v in d.items()}
        names = [n for n, d in parts if d]
        return {**merged, "source": " + ".join(names)} if merged else None
