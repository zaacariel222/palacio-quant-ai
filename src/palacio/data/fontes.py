"""Monitoramento das fontes públicas dos agentes (Fase 06.3) e leitura do calendário do FOMC.

Cada consulta registra: fonte, agente, horário UTC, sucesso, latência, tamanho e SHA-256 da resposta
(evidência verificável) ou o erro. O estado de cada fonte é derivado SÓ desses registros: uma fonte nunca
consultada aparece como "nunca_consultada", nunca como conectada.
"""
from __future__ import annotations

import hashlib
import re
import threading
import time
from collections import deque
from datetime import date, datetime, timedelta, timezone
from typing import Callable

# fonte, agente responsável, prefixo da URL, o que fornece
CATALOG: tuple[tuple[str, str, str, str], ...] = (
    ("CoinDesk RSS", "ORACLE", "https://www.coindesk.com/arc/outboundfeeds/rss/", "manchetes com horário de publicação"),
    ("Cointelegraph RSS", "ORACLE", "https://cointelegraph.com/rss", "manchetes com horário de publicação"),
    ("Decrypt RSS", "ORACLE", "https://decrypt.co/feed", "manchetes com horário de publicação"),
    ("The Block RSS", "ORACLE", "https://www.theblock.co/rss.xml", "manchetes com horário de publicação"),
    ("CryptoSlate RSS", "ORACLE", "https://cryptoslate.com/feed/", "manchetes com horário de publicação"),
    ("Bitcoin Magazine RSS", "ORACLE", "https://bitcoinmagazine.com/.rss/full/", "manchetes com horário de publicação"),
    ("SEC — comunicados", "ORACLE", "https://www.sec.gov/news/pressreleases.rss", "comunicados oficiais da SEC"),
    ("CFTC — comunicados", "ORACLE", "https://www.cftc.gov/RSS/", "comunicados oficiais da CFTC"),
    ("Binance — anúncios oficiais", "ORACLE", "https://www.binance.com/bapi/composite/v1/public/cms/",
     "listagens e deslistagens anunciadas pela corretora"),
    ("Federal Reserve — comunicados", "ORACLE", "https://www.federalreserve.gov/feeds/", "comunicados oficiais com horário"),
    ("alternative.me Fear & Greed", "PULSE", "https://api.alternative.me/fng/", "índice agregado de sentimento (diário)"),
    ("blockchain.info stats", "LEVIATHAN", "https://api.blockchain.info/stats", "transações e BTC movimentados em 24 h"),
    ("mempool.space taxas", "LEVIATHAN", "https://mempool.space/api/v1/fees/recommended", "taxas recomendadas da rede Bitcoin"),
    ("BLS CPI", "MACRO", "https://api.bls.gov/", "inflação dos EUA (mensal)"),
    ("Treasury FiscalData", "MACRO", "https://api.fiscaldata.treasury.gov/", "juros médios dos títulos do Tesouro"),
    ("Federal Reserve — calendário FOMC", "MACRO", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
     "datas oficiais das reuniões do FOMC"),
)
AGENT_OF = {name: agent for name, agent, _, _ in CATALOG}


def source_of(url: str) -> str:
    for name, _, prefix, _ in CATALOG:
        if url.startswith(prefix):
            return name
    return "outra"


def transient(exc: Exception) -> bool:
    """Falha que costuma passar sozinha: rede recusada/reiniciada, limite de requisições (429) ou erro 5xx."""
    import urllib.error
    if isinstance(exc, urllib.error.HTTPError):
        # Fase 19: 429 = limite do provedor. Repetir na hora (2 tentativas extras) desrespeita o limite e prolonga o
        # bloqueio; a espera fica com o cache da Intelligence (crescente, até 12 h, ou o Retry-After pedido).
        return exc.code >= 500
    return isinstance(exc, (urllib.error.URLError, ConnectionError))


class SourceMonitor:
    """Embrulha a função de download e registra cada consulta (memória + Store, se houver)."""

    def __init__(self, get: Callable[[str], bytes], store=None, clock: Callable[[], float] = time.time,
                 perf: Callable[[], float] = time.perf_counter, keep: int = 5000):
        self._inner, self.store, self._clock, self._perf = get, store, clock, perf
        self._sleep = time.sleep
        self._checks: deque[dict] = deque(maxlen=keep)
        self._lock = threading.Lock()

    # Fase 09: reconexão automática. Só repete falhas RÁPIDAS e transitórias (conexão recusada, 429, 5xx):
    # uma falha lenta (prazo esgotado) não é repetida, para o ciclo não passar do próprio prazo.
    RETRIES, FAST_S = 2, 5.0

    def get(self, url: str) -> bytes:
        name = source_of(url)
        for attempt in range(self.RETRIES + 1):
            started = self._perf()
            try:
                body = self._inner(url)
            except Exception as exc:
                seconds = self._perf() - started
                last = attempt == self.RETRIES or seconds > self.FAST_S or not transient(exc)
                self._record(name, url, False, seconds, 0, None,
                             f"{type(exc).__name__}: {exc}"[:180] + ("" if last else f" (nova tentativa {attempt + 1})"))
                if last:
                    raise
                self._sleep(1.0 * (attempt + 1))
                continue
            self._record(name, url, True, self._perf() - started, len(body), hashlib.sha256(body).hexdigest(), None)
            return body
        raise AssertionError("inalcançável")

    def _record(self, name, url, ok, seconds, size, digest, error):
        row = {"source": name, "agent": AGENT_OF.get(name), "url": url,
               "at": datetime.fromtimestamp(self._clock(), timezone.utc).isoformat(timespec="seconds"),
               "ok": ok, "latency_ms": round(seconds * 1000, 1), "bytes": size, "sha256": digest, "error": error}
        with self._lock:
            self._checks.append(row)
        if self.store is not None:
            try:
                self.store.add_source_check(row)
            except Exception:  # noqa: BLE001 — monitorar nunca derruba a consulta
                pass

    def checks(self) -> list[dict]:
        if self.store is not None:
            try:
                return self.store.source_checks(limit=5000)
            except Exception:  # noqa: BLE001
                pass
        with self._lock:
            return list(self._checks)

    def status(self) -> list[dict]:
        now = datetime.fromtimestamp(self._clock(), timezone.utc)
        day_ago = (now - timedelta(hours=24)).isoformat(timespec="seconds")
        rows = self.checks()
        out = []
        for name, agent, prefix, provides in CATALOG:
            mine = [r for r in rows if r["source"] == name]
            recent = [r for r in mine if r["at"] >= day_ago]
            ok = [r for r in mine if r["ok"]]
            fail = [r for r in mine if not r["ok"]]
            last = max(mine, key=lambda r: r["at"]) if mine else None
            rate = sum(r["ok"] for r in recent) / len(recent) if recent else None
            if not mine:
                state = "nunca_consultada"
            elif not last["ok"]:
                state = "indisponivel"
            elif rate is not None and rate < 0.8:
                state = "instavel"
            else:
                state = "conectada"
            lat = sorted(r["latency_ms"] for r in recent if r["ok"])
            last_ok = max(ok, key=lambda r: r["at"]) if ok else None
            last_fail = max(fail, key=lambda r: r["at"]) if fail else None
            out.append({
                "fonte": name, "agente": agent, "fornece": provides, "url": prefix, "estado": state,
                "ultimo_sucesso": last_ok["at"] if last_ok else None,
                "ultima_falha": last_fail["at"] if last_fail else None,
                "ultimo_erro": last_fail["error"] if last_fail else None,
                "consultas_24h": len(recent), "taxa_de_sucesso_24h": rate,
                "latencia_mediana_ms": lat[len(lat) // 2] if lat else None,
                "evidencia": ({"consultado_em": last_ok["at"], "sha256": last_ok["sha256"], "bytes": last_ok["bytes"]}
                              if last_ok else None),
            })
        return out


# ---------------------------------------------------------------- calendário do FOMC
MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"), 1)}
_TOKEN = re.compile(r"(?P<year>\d{4}) FOMC Meetings|<strong>(?P<month>[A-Za-z/]+)</strong>"
                    r"|fomc-meeting__date[^>]*>(?P<days>[^<]+)<")
_DAYS = re.compile(r"^\s*(\d{1,2})(?:\s*-\s*(\d{1,2}))?\s*(\*)?")
_ABBR = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Sept": 9, "Oct": 10, "Nov": 11, "Dec": 12}


def _month(token: str) -> tuple[int, int] | None:
    parts = token.split("/")
    nums = [MONTHS.get(p) or _ABBR.get(p[:4]) or _ABBR.get(p[:3]) for p in parts]
    if any(n is None for n in nums):
        return None
    return nums[0], nums[-1]


def parse_fomc(html: bytes | str) -> list[dict]:
    """Reuniões agendadas do FOMC na página oficial. Linhas que não seguem o padrão são ignoradas, não adivinhadas."""
    text = html.decode("utf-8", "replace") if isinstance(html, bytes) else html
    year, months, out = None, None, []
    for m in _TOKEN.finditer(text):
        if m["year"]:
            year, months = int(m["year"]), None
        elif m["month"]:
            months = _month(m["month"])
        elif m["days"] and year and months:
            d = _DAYS.match(m["days"])
            if not d:
                continue
            first, last = int(d[1]), int(d[2] or d[1])
            try:
                start = date(year, months[0], first)
                end = date(year, months[1] if last < first or months[1] != months[0] else months[0], last)
            except ValueError:
                continue
            out.append({"inicio": start.isoformat(), "fim": end.isoformat(), "com_projecoes": bool(d[3])})
            months = None
    return sorted({(r["inicio"], r["fim"]): r for r in out}.values(), key=lambda r: r["inicio"])


def next_meeting(meetings: list[dict], today: date) -> dict | None:
    future = [m for m in meetings if m["fim"] >= today.isoformat()]
    if not future:
        return None
    m = future[0]
    return {**m, "dias_ate": (date.fromisoformat(m["inicio"]) - today).days}


def parse_fees(body: bytes) -> dict:
    import json
    d = json.loads(body)
    return {"taxa_rapida_sat_vb": float(d["fastestFee"]), "taxa_1h_sat_vb": float(d["hourFee"]),
            "taxa_minima_sat_vb": float(d["minimumFee"])}
