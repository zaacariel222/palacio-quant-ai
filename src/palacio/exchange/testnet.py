"""Cliente da Binance Spot TESTNET (https://testnet.binance.vision). Somente capital de teste.

Dinheiro real bloqueado por construção:
  - o host é uma constante; qualquer outro endereço (api.binance.com, proxies, IP) é recusado antes de qualquer envio;
  - as rotas são uma lista fechada; não há rota de saque, transferência, depósito, margem, futuros ou /sapi
    (na Testnet o prefixo /sapi nem existe: responde 404);
  - a assinatura é HMAC-SHA256 com a chave da própria conta, nunca registrada em log.
O transporte HTTP é injetável apenas para testes; mesmo com transporte falso o host continua travado.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

TESTNET_HOST = "testnet.binance.vision"
TESTNET_URL = f"https://{TESTNET_HOST}"
RECV_WINDOW = 5000

# (método, caminho) -> assinada?   Nada fora desta lista sai do processo.
ROTAS = {
    ("GET", "/api/v3/time"): False,
    ("GET", "/api/v3/exchangeInfo"): False,
    ("GET", "/api/v3/ticker/price"): False,
    ("GET", "/api/v3/account"): True,
    ("GET", "/api/v3/openOrders"): True,
    ("GET", "/api/v3/myTrades"): True,
    ("GET", "/api/v3/order"): True,
    ("POST", "/api/v3/order"): True,
    ("DELETE", "/api/v3/order"): True,
}
PROIBIDAS = ("withdraw", "capital", "transfer", "deposit", "sapi", "wapi", "margin", "futures", "lending", "asset")

# Códigos da Binance que significam "a ordem NÃO foi aceita" (resultado certo, pode registrar como rejeitada).
REJEICOES = {-1013, -1100, -1101, -1102, -1104, -1106, -1111, -1112, -1114, -1115, -1116, -1117, -1121,
             -2010, -2011, -1022, -2014, -2015, -1021, -2013}

Transport = Callable[[str, str, dict, float], tuple[int, bytes]]


class DinheiroRealBloqueado(RuntimeError):
    """Tentativa de falar com algo que não é a Testnet."""


class TestnetError(RuntimeError):
    def __init__(self, status: int, code: int | None, message: str, incerto: bool = False):
        super().__init__(message)
        self.status, self.code, self.message, self.incerto = status, code, message, incerto

    @property
    def credencial_invalida(self) -> bool:
        return self.code in (-2014, -2015, -1022) or self.status == 401


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    """Redirecionamento levaria a chave para outro host e faria um envio recebido parecer "não saiu"."""

    def redirect_request(self, *a, **k):
        return None


_abrir = urllib.request.build_opener(_SemRedirecionar).open


def http(method: str, url: str, headers: dict, timeout: float) -> tuple[int, bytes]:
    request = urllib.request.Request(url, method=method, headers=headers)
    try:
        with _abrir(request, timeout=timeout) as r:
            return r.status, r.read(2_000_000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(200_000)


def checar_destino(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname != TESTNET_HOST or parts.port not in (None, 443) \
            or parts.username or parts.password:
        raise DinheiroRealBloqueado("dinheiro real bloqueado: só a Binance Spot Testnet é permitida")
    path = parts.path.lower()
    if any(p in path for p in PROIBIDAS):
        raise DinheiroRealBloqueado("rota proibida (saque, transferência ou produto fora do Spot de teste)")


class TestnetClient:
    __test__ = False  # não é classe de teste (pytest)

    def __init__(self, api_key: str = "", secret: str = "", transport: Transport = http,
                 base_url: str = TESTNET_URL, timeout: float = 10.0, clock=time.time):
        checar_destino(base_url + "/api/v3/time")  # falha já na criação se não for a Testnet
        self.base_url = base_url.rstrip("/")
        self._key, self._secret = api_key, secret.encode()
        self._transport, self._timeout, self._clock = transport, timeout, clock
        self._offset_ms = 0

    def __repr__(self) -> str:  # nunca expõe a chave
        return f"TestnetClient({self.base_url}, chave=…{self._key[-4:] if self._key else ''})"

    # ---- baixo nível ----
    def _request(self, method: str, path: str, params: dict | None = None, uncertain_on_fail: bool = False):
        signed = ROTAS.get((method, path))
        if signed is None:
            raise DinheiroRealBloqueado(f"rota fora da lista permitida: {method} {path}")
        params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = {"user-agent": "palacio-quant-ai/testnet"}
        if signed:
            if not (self._key and self._secret):
                raise TestnetError(401, None, "credenciais da Testnet ausentes")
            params["recvWindow"] = RECV_WINDOW
            params["timestamp"] = int(self._clock() * 1000) + self._offset_ms
            query = urllib.parse.urlencode(params)
            query += "&signature=" + hmac.new(self._secret, query.encode(), hashlib.sha256).hexdigest()
            headers["X-MBX-APIKEY"] = self._key
        else:
            query = urllib.parse.urlencode(params)
        url = f"{self.base_url}{path}" + (f"?{query}" if query else "")
        checar_destino(url)
        try:
            status, body = self._transport(method, url, headers, self._timeout)
        except Exception as exc:  # rede: para uma ordem, não se sabe se chegou
            # sem DNS ou conexão recusada o pedido comprovadamente não saiu; qualquer outra falha é desconhecida
            nao_saiu = isinstance(getattr(exc, "reason", None), (socket.gaierror, ConnectionRefusedError))
            raise TestnetError(0, None, f"falha de rede: {type(exc).__name__}",
                               incerto=uncertain_on_fail and not nao_saiu) from None
        try:
            data = json.loads(body or b"null")
        except ValueError:
            data = None
        if status == 200 and data is not None:
            return data
        code = data.get("code") if isinstance(data, dict) else None
        message = data.get("msg") if isinstance(data, dict) else f"HTTP {status}"
        # 5xx, 429/418 sem código de rejeição, ou resposta ilegível: o envio pode ter sido processado.
        # "Duplicate order sent": já existe ordem viva com este identificador — não é uma recusa do que pedimos.
        duplicada = code == -2010 and "duplicate" in str(message).lower()
        incerto = uncertain_on_fail and (status >= 500 or code not in REJEICOES or duplicada)
        raise TestnetError(status, code, str(message)[:300], incerto=incerto)

    def sincronizar_relogio(self) -> int:
        server = self._request("GET", "/api/v3/time")["serverTime"]
        self._offset_ms = int(server - self._clock() * 1000)
        return self._offset_ms

    # ---- leitura ----
    def conta(self) -> dict:
        return self._request("GET", "/api/v3/account", {"omitZeroBalances": "true"})

    def preco(self, symbol: str) -> str:
        return self._request("GET", "/api/v3/ticker/price", {"symbol": symbol})["price"]

    def regras(self, symbol: str) -> dict:
        info = self._request("GET", "/api/v3/exchangeInfo", {"symbol": symbol})["symbols"][0]
        filtros = {f["filterType"]: f for f in info["filters"]}
        notional = filtros.get("NOTIONAL") or filtros.get("MIN_NOTIONAL") or {}
        return {"symbol": info["symbol"], "status": info["status"], "base": info["baseAsset"],
                "quote": info["quoteAsset"], "step": filtros["LOT_SIZE"]["stepSize"],
                "min_qty": filtros["LOT_SIZE"]["minQty"], "min_notional": notional.get("minNotional", "0")}

    def abertas(self, symbol: str | None = None) -> list[dict]:
        return self._request("GET", "/api/v3/openOrders", {"symbol": symbol})

    def ordem(self, symbol: str, client_id: str) -> dict:
        return self._request("GET", "/api/v3/order", {"symbol": symbol, "origClientOrderId": client_id})

    def ordem_por_id(self, symbol: str, order_id: int) -> dict:
        return self._request("GET", "/api/v3/order", {"symbol": symbol, "orderId": order_id})

    def negocios(self, symbol: str, order_id: int | None, desde: int | None = None) -> list[dict]:
        """Sem `desde`, a corretora devolve só os mais recentes (500). Com `desde`, em ordem a partir daquele número."""
        extra = {} if desde is None else {"fromId": desde, "limit": 1000}
        return self._request("GET", "/api/v3/myTrades", {"symbol": symbol, "orderId": order_id, **extra})

    # ---- escrita (somente Spot de teste) ----
    def enviar_mercado(self, symbol: str, side: str, quantity: str, client_id: str) -> dict:
        if side not in ("BUY", "SELL"):
            raise ValueError("lado inválido")
        return self._request("POST", "/api/v3/order", {
            "symbol": symbol, "side": side, "type": "MARKET", "quantity": quantity,
            "newClientOrderId": client_id, "newOrderRespType": "FULL"}, uncertain_on_fail=True)

    def cancelar(self, symbol: str, client_id: str) -> dict:
        return self._request("DELETE", "/api/v3/order", {"symbol": symbol, "origClientOrderId": client_id})
