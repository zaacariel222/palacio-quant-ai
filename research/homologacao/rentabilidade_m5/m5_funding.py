"""Histórico de funding (M5-4): GET público somente leitura, host e rota fixos, <= 1 requisição/s, no máximo 40 requisições,
auto-terminável, sem credenciais, nada >= 2026-12-15. A resposta é guardada FORA do git (o chamador escolhe a pasta)."""
import json
import time
from urllib.parse import parse_qs, urlsplit

import numpy as np

HOST = "fapi.binance.com"
ROTA = "/fapi/v1/fundingRate"
FIM_MS = 1_797_292_799_999            # 2026-12-14 23:59:59.999 UTC
INICIO_PADRAO_MS = 1_546_300_800_000  # 2019-01-01 UTC (a API devolve a partir do início real do contrato)
MAX_REQUISICOES = 40
LIQ_MS = 8 * 3_600_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
CAMPOS = {"symbol", "startTime", "endTime", "limit"}


class UrlProibida(ValueError):
    pass


class FundingIndisponivel(RuntimeError):
    pass


def url(symbol: str, start_ms: int) -> str:
    return f"https://{HOST}{ROTA}?symbol={symbol}&startTime={int(start_ms)}&endTime={FIM_MS}&limit=1000"


def validar_url(u: str) -> str:
    p = urlsplit(u)
    q = parse_qs(p.query, keep_blank_values=True)
    if p.scheme != "https" or p.netloc != HOST or p.path != ROTA:
        raise UrlProibida(f"host/rota fora da lista fixa: {p.scheme}://{p.netloc}{p.path}")
    if not set(q) <= CAMPOS or q.get("symbol", [""])[0] not in ATIVOS:
        raise UrlProibida("parâmetros fora da lista")
    try:
        fim, ini = int(q["endTime"][0]), int(q["startTime"][0])
    except (KeyError, ValueError):
        raise UrlProibida("startTime/endTime obrigatórios")
    if fim > FIM_MS or ini > FIM_MS:
        raise UrlProibida("tempo além do corte de dados (2026-12-14)")
    return u


def filtrar_corte(registros):
    return [r for r in registros if int(r["fundingTime"]) <= FIM_MS]


def _fetch_real(u: str):
    import urllib.request
    req = urllib.request.Request(validar_url(u), headers={"User-Agent": "pesquisa-somente-leitura"}, method="GET")
    with urllib.request.urlopen(req, timeout=15) as f:                       # noqa: S310 (host fixo validado)
        return json.loads(f.read().decode("utf-8"))


def baixar(symbol, fetch=_fetch_real, dormir=time.sleep, ate_ms=FIM_MS, inicio_ms=INICIO_PADRAO_MS):
    """Pagina por startTime. Qualquer falha de rede/HTTP => FundingIndisponivel (sem nova tentativa). Termina sozinho."""
    out, ini, n = [], int(inicio_ms), 0
    while n < MAX_REQUISICOES:
        u = validar_url(url(symbol, ini))
        if n > 0:
            dormir(1.0)
        try:
            lote = fetch(u)
        except Exception as e:                                               # noqa: BLE001
            raise FundingIndisponivel(f"{type(e).__name__}: {e}") from None
        n += 1
        if not isinstance(lote, list):
            raise FundingIndisponivel("resposta inesperada")
        lote = filtrar_corte(lote)
        out.extend(lote)
        if len(lote) < 1000 or not lote or int(lote[-1]["fundingTime"]) >= min(ate_ms, FIM_MS):
            return out
        ini = int(lote[-1]["fundingTime"]) + 1
    raise FundingIndisponivel("limite de requisições atingido sem cobrir o período")


def cobertura(ft, ini_ms, fim_ms) -> float:
    ft = np.asarray(ft, np.int64)
    esperado = max(1.0, (fim_ms - ini_ms) / LIQ_MS)
    return float(((ft >= ini_ms) & (ft < fim_ms)).sum() / esperado)
