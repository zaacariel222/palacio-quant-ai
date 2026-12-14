"""Importador de dados reais — Binance Spot (API pública, sem chave).

Quant Research Lab, Fase 05.2 (W3). Python puro, stdlib apenas
(urllib). Sem credenciais, sem dinheiro real, só leitura de dados
públicos de mercado.

Endpoints e domínios (verificado em 13/12/2026 a partir desta VM):
- ``https://api.binance.com/api/v3/klines`` devolve **HTTP 451**
  ("Service unavailable from a restricted location") nesta localização
  — testado em api.binance.com e api1–api4.binance.com.
- ``https://data-api.binance.vision/api/v3/klines`` devolve **HTTP 200**
  com klines reais — é o domínio de dados públicos que o próprio
  backend usa (``REAL_DATA_AUDIT.md`` §3.1: ``BASE_URL =
  "https://data-api.binance.vision"``). É o mesmo endpoint público,
  sem chave, só noutro domínio. Por isso é o padrão aqui; ``--base-url``
  permite trocar o domínio.
- Peso por chamada klines (limit<=1000): 2. Limite publicado: 6000/min.
  O importador autoimpõe pausa aos 5000 de peso/min e dorme 0,1 s
  entre chamadas.

Regras anti-vazamento (H23):
- Só candles FECHADOS: qualquer candle com ``close_time >= agora``
  é excluído (candle em formação) e contado em ``incomplete_excluded``.
- Nenhum candle com ``close_time`` no futuro entra no dataset.
- O sinal é sempre executado no período seguinte (regra da arena) —
  o importador não gera sinais; regista apenas os dados.

Cada dataset salvo tem ``source="real_binance"`` nos metadados
(manifest.json). Nada aqui produz dados sintéticos: se a rede falhar,
o importador falha explicitamente e NÃO inventa candles — ver
``DATA_ACQUISITION.md``.

Uso:
    python3 binance_import.py [--symbols BTCUSDT ETHUSDT ...]
        [--intervals 5m 15m 1h 4h 1d] [--out datasets]
        [--base-url https://data-api.binance.vision]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DEFAULT_BASE_URL = "https://data-api.binance.vision"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
INTERVALS = ["5m", "15m", "1h", "4h", "1d"]
INTERVAL_MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000,
               "4h": 14_400_000, "1d": 86_400_000}
# Alvo de histórico por intervalo (candles fechados, por símbolo).
MAX_CANDLES = {"5m": 10_000, "15m": 10_000, "1h": 5_000,
               "4h": 3_000, "1d": 2_000}
LIMIT = 1000  # máximo por chamada klines
MAX_RETRIES = 4
WEIGHT_PAUSE_AT = 5_000  # pausa de 60 s ao atingir este peso/min
SOURCE = "real_binance"

CSV_COLUMNS = ["open_time", "open", "high", "low", "close", "volume",
               "close_time", "quote_volume", "trades",
               "taker_buy_base", "taker_buy_quote"]


class BinanceImportError(RuntimeError):
    pass


def _now_ms() -> int:
    return int(time.time() * 1000)


def _iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def _http_get_json(url: str, timeout: float = 30.0):
    """GET com retry/backoff. Devolve (objeto_json, headers).

    429 respeita Retry-After; 5xx/rede repetem com backoff exponencial
    (1, 2, 4, 8 s); 418 (IP banido) e 451 (localização restrita) falham
    de imediato, sem insistir.
    """
    req = urllib.request.Request(url, headers={"User-Agent": "palacio-quant-lab/05.2"})
    last_exc: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
                return json.loads(body.decode("utf-8")), dict(resp.headers)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code in (418, 451):
                raise BinanceImportError(
                    f"HTTP {e.code} em {url}: {body} (falha imediata, sem retry)")
            if e.code == 429:
                retry_after = e.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else 60.0
                time.sleep(wait)
                last_exc = e
                continue
            if 500 <= e.code < 600 and attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
                last_exc = e
                continue
            raise BinanceImportError(f"HTTP {e.code} em {url}: {body}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_exc = e
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
                continue
            raise BinanceImportError(f"rede falhou em {url}: {e}")
    raise BinanceImportError(f"sem resposta de {url}: {last_exc}")


class BinanceClient:
    """Cliente mínimo da API pública klines, com peso acompanhado."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.used_weight_1m = 0
        self.calls = 0

    def server_time(self) -> int:
        data, _ = _http_get_json(f"{self.base_url}/api/v3/time")
        return int(data["serverTime"])

    def klines_page(self, symbol: str, interval: str,
                    end_ms: int, limit: int = LIMIT) -> list:
        params = urllib.parse.urlencode({
            "symbol": symbol, "interval": interval,
            "endTime": end_ms, "limit": limit})
        url = f"{self.base_url}/api/v3/klines?{params}"
        data, headers = _http_get_json(url)
        try:
            self.used_weight_1m = int(headers.get("x-mbx-used-weight-1m", 0))
        except ValueError:
            pass
        self.calls += 1
        if self.used_weight_1m >= WEIGHT_PAUSE_AT:
            time.sleep(60)
        return data

    def fetch_closed(self, symbol: str, interval: str,
                     max_candles: int) -> tuple[list, dict]:
        """Busca até ``max_candles`` candles FECHADOS, do mais recente
        para trás. Devolve (linhas_validadas, relatório)."""
        step = INTERVAL_MS[interval]
        now = _now_ms()
        collected: list = []
        pages = 0
        end = now
        while len(collected) < max_candles:
            page = self.klines_page(symbol, interval, end)
            pages += 1
            if not page:
                break
            collected = page + collected
            first_open = int(page[0][0])
            if len(page) < LIMIT:
                break  # chegou ao início do histórico disponível
            end = first_open - 1
            time.sleep(0.1)  # respeitoso entre chamadas
        # Só candles fechados; ordena e remove duplicados por open_time.
        closed = [r for r in collected if int(r[6]) < now]
        incomplete = len(collected) - len(closed)
        seen: dict[int, list] = {}
        for r in closed:
            seen[int(r[0])] = r
        rows = [seen[k] for k in sorted(seen)]
        rows = rows[-max_candles:]
        valid, rejected, gaps = validate_candles(rows, step, now_ms=now)
        report = {
            "source": SOURCE,
            "symbol": symbol,
            "interval": interval,
            "base_url": self.base_url,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "server_time_ms": None,
            "rows": len(valid),
            "pages": pages,
            "calls": self.calls,
            "duplicates": len(closed) - len(seen),
            "rejected": rejected,
            "incomplete_excluded": incomplete,
            "gaps": gaps,
            "first_open_time": valid[0][0] if valid else None,
            "last_open_time": valid[-1][0] if valid else None,
            "first_open_iso": _iso(valid[0][0]) if valid else None,
            "last_open_iso": _iso(valid[-1][0]) if valid else None,
        }
        return valid, report


def validate_candles(rows: list, step_ms: int,
                     now_ms: int | None = None) -> tuple[list, int, list]:
    """Valida candles brutos da Binance.

    Regras (cf. REAL_DATA_AUDIT §4.1 / Candle.valid): preços finitos e
    > 0, volume finito e >= 0, high >= max(open,close), low <=
    min(open,close), open_time alinhado ao passo, close_time ==
    open_time + passo - 1, close_time não no futuro.
    Devolve (válidos, nº rejeitados, gaps=[{start_ms, end_ms, missing}]).
    """
    now_ms = now_ms if now_ms is not None else _now_ms()
    valid: list = []
    rejected = 0
    for r in rows:
        try:
            (ot, o, h, l, c, v, ct) = (int(r[0]), float(r[1]), float(r[2]),
                                       float(r[3]), float(r[4]), float(r[5]),
                                       int(r[6]))
            ok = (all(math.isfinite(x) for x in (o, h, l, c, v))
                  and o > 0 and h > 0 and l > 0 and c > 0 and v >= 0
                  and h >= max(o, c) and l <= min(o, c)
                  and ot % step_ms == 0
                  and ct == ot + step_ms - 1
                  and ct < now_ms)
        except (ValueError, TypeError, IndexError):
            ok = False
        if ok:
            valid.append(r)
        else:
            rejected += 1
    valid.sort(key=lambda r: int(r[0]))
    gaps: list[dict] = []
    for prev, cur in zip(valid, valid[1:]):
        expected = int(prev[0]) + step_ms
        actual = int(cur[0])
        if actual > expected:
            gaps.append({"start_ms": expected, "end_ms": actual - step_ms,
                         "missing": (actual - expected) // step_ms,
                         "start_iso": _iso(expected),
                         "end_iso": _iso(actual - step_ms)})
    return valid, rejected, gaps


def save_dataset(rows: list, report: dict, out_dir: str) -> tuple[str, str]:
    """Salva CSV + atualiza o manifest.json. Devolve (csv_path, manifest_path)."""
    os.makedirs(out_dir, exist_ok=True)
    name = f"{report['symbol']}_{report['interval']}.csv"
    csv_path = os.path.join(out_dir, name)
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for r in rows:
            w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], r[6],
                        r[7], r[8], r[9], r[10]])
    manifest_path = os.path.join(out_dir, "manifest.json")
    manifest: dict = {}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
    manifest.setdefault("source", SOURCE)
    manifest.setdefault("datasets", {})
    manifest["datasets"][name] = report
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return csv_path, manifest_path


def load_dataset(csv_path: str) -> dict:
    """Lê um CSV salvo e devolve closes/volumes com a etiqueta de origem.

    A origem vem do manifest.json (mesmo diretório); sem manifest, a
    origem é "unknown" — nunca assumida como real.
    """
    with open(csv_path, newline="") as f:
        rows = list(csv.DictReader(f))
    name = os.path.basename(csv_path)
    manifest_path = os.path.join(os.path.dirname(csv_path), "manifest.json")
    source = "unknown"
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
        source = manifest.get("datasets", {}).get(name, {}).get("source", "unknown")
    return {
        "source": source,
        "file": name,
        "closes": [float(r["close"]) for r in rows],
        "volumes": [float(r["volume"]) for r in rows],
        "open_times": [int(r["open_time"]) for r in rows],
        "rows": len(rows),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Importador Binance Spot (público, sem chave)")
    ap.add_argument("--symbols", nargs="+", default=SYMBOLS)
    ap.add_argument("--intervals", nargs="+", default=INTERVALS)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(
        os.path.abspath(__file__)), "datasets"))
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--max-candles", type=int, default=None,
                    help="limite por dataset (por defeito, MAX_CANDLES por intervalo)")
    args = ap.parse_args()

    client = BinanceClient(args.base_url)
    try:
        server_ms = client.server_time()
        print(f"serverTime: {server_ms} ({_iso(server_ms)})")
    except BinanceImportError as e:
        print(f"ERRO ao contactar {args.base_url}: {e}")
        return 1

    ok, failed = 0, []
    for symbol in args.symbols:
        for interval in args.intervals:
            target = args.max_candles or MAX_CANDLES[interval]
            try:
                rows, report = client.fetch_closed(symbol, interval, target)
                report["server_time_ms"] = server_ms
                csv_path, _ = save_dataset(rows, report, args.out)
                print(f"{symbol} {interval}: {len(rows)} candles, "
                      f"gaps={len(report['gaps'])} rejeitados={report['rejected']} "
                      f"incompletos_excluídos={report['incomplete_excluded']} "
                      f"-> {csv_path}")
                ok += 1
            except BinanceImportError as e:
                print(f"FALHA {symbol} {interval}: {e}")
                failed.append(f"{symbol}/{interval}: {e}")
    print(f"\nConcluído: {ok} datasets ok, {len(failed)} falhas, "
          f"{client.calls} chamadas, peso 1m final={client.used_weight_1m}.")
    if failed:
        print("Falhas (nenhum dado inventado para estes):")
        for f in failed:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
