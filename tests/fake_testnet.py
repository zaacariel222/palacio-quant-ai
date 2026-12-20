"""Corretora FALSA que imita a Binance Spot Testnet para os testes (nenhuma rede é usada).

Confere a assinatura HMAC de cada chamada, mantém saldo por chave e, como a Binance real, só recusa
newClientOrderId repetido entre ordens ABERTAS (ordem a mercado executada pode ser repetida): por isso a
trava contra duplicidade precisa ser local. Permite simular falhas de rede antes e depois do processamento.
"""
import hashlib
import hmac
import itertools
import json
import time
from decimal import Decimal
from urllib.parse import parse_qsl, urlsplit

RULES = {"BTCUSDT": ("BTC", "0.00001", "5"), "ETHUSDT": ("ETH", "0.0001", "5")}


class Falha(Exception):
    pass


class FakeTestnet:
    def __init__(self):
        self.contas: dict[str, dict] = {}   # api_key -> {"secret", "saldo", "ordens"}
        self.precos = {"BTCUSDT": Decimal("50000"), "ETHUSDT": Decimal("2500")}
        self.comissao = Decimal("0")
        self.enviadas: list[dict] = []        # todo POST /order que chegou (inclusive os que "falharam" depois)
        self.chamadas: list[str] = []
        self.falhar: str | None = None       # "antes", "depois", "500", "rejeitar"
        self.fora_do_ar = False
        self._ids = itertools.count(1000)

    def nova_conta(self, key: str, secret: str, usdt="10000", btc="1", eth="10") -> None:
        self.contas[key] = {"secret": secret, "ordens": [],
                            "saldo": {"USDT": Decimal(usdt), "BTC": Decimal(btc), "ETH": Decimal(eth), "BNB": Decimal("1")}}

    # ---- transporte ----
    def __call__(self, method, url, headers, timeout):
        parts = urlsplit(url)
        assert parts.hostname == "testnet.binance.vision" and parts.scheme == "https"
        self.chamadas.append(f"{method} {parts.path}")
        if self.fora_do_ar:
            raise ConnectionError("rede fora do ar")
        q = dict(parse_qsl(parts.query))
        if "signature" in q:
            conta = self.contas.get(headers.get("X-MBX-APIKEY", ""))
            if conta is None:
                return self._erro(401, -2015, "Invalid API-key, IP, or permissions for action.")
            payload = parts.query.rsplit("&signature=", 1)[0]
            esperado = hmac.new(conta["secret"].encode(), payload.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(esperado, q["signature"]):
                return self._erro(400, -1022, "Signature for this request is not valid.")
            if abs(int(q["timestamp"]) - time.time() * 1000) > int(q.get("recvWindow", 5000)):
                return self._erro(400, -1021, "Timestamp for this request is outside of the recvWindow.")
        else:
            conta = None
        rota = (method, parts.path)
        if rota == ("GET", "/api/v3/time"):
            return self._ok({"serverTime": int(time.time() * 1000)})
        if rota == ("GET", "/api/v3/ticker/price"):
            return self._ok({"symbol": q["symbol"], "price": str(self.precos[q["symbol"]])})
        if rota == ("GET", "/api/v3/exchangeInfo"):
            base, step, notional = RULES[q["symbol"]]
            return self._ok({"symbols": [{"symbol": q["symbol"], "status": "TRADING", "baseAsset": base,
                                          "quoteAsset": "USDT", "filters": [
                                              {"filterType": "LOT_SIZE", "minQty": step, "maxQty": "9000", "stepSize": step},
                                              {"filterType": "NOTIONAL", "minNotional": notional}]}]})
        if conta is None:
            return self._erro(400, -1102, "Mandatory parameter 'signature' was not sent")
        if rota == ("GET", "/api/v3/account"):
            return self._ok({"uid": sum(map(ord, conta["secret"])), "accountType": "SPOT", "canTrade": True, "canWithdraw": False, "canDeposit": False,
                             "permissions": ["SPOT"], "balances": [
                                 {"asset": a, "free": str(v), "locked": "0"} for a, v in conta["saldo"].items()]})
        if rota == ("POST", "/api/v3/order"):
            return self._ordem(conta, q)
        if rota == ("GET", "/api/v3/order"):
            achadas = [o for o in conta["ordens"] if o["clientOrderId"] == q.get("origClientOrderId")
                       or str(o["orderId"]) == q.get("orderId")]
            return self._ok(achadas[-1]) if achadas else self._erro(400, -2013, "Order does not exist.")
        if rota == ("GET", "/api/v3/myTrades"):
            todos = sorted([{"id": f["tradeId"], "orderId": o["orderId"], "price": f["price"], "qty": f["qty"],
                              "commission": f["commission"], "commissionAsset": f["commissionAsset"],
                              "isBuyer": o["side"] == "BUY", "time": o.get("transactTime", 0)}
                             for o in conta["ordens"]
                             if o["symbol"] == q["symbol"] and q.get("orderId") in (None, str(o["orderId"]))
                             for f in o["fills"]], key=lambda t: t["id"])
            limite = int(q.get("limit") or 500)  # como a Binance: sem fromId vêm os mais recentes
            if q.get("fromId"):
                return self._ok([t for t in todos if t["id"] >= int(q["fromId"])][:limite])
            return self._ok(todos[-limite:])
        if rota == ("GET", "/api/v3/openOrders"):
            return self._ok([o for o in conta["ordens"] if o["status"] == "NEW" and o["symbol"] == q.get("symbol", o["symbol"])])
        if rota == ("DELETE", "/api/v3/order"):
            for o in conta["ordens"]:
                if o["clientOrderId"] == q["origClientOrderId"] and o["status"] == "NEW":
                    o["status"] = "CANCELED"
                    return self._ok(o)
            return self._erro(400, -2011, "Unknown order sent.")
        return self._erro(404, None, "rota inexistente")

    def _ordem(self, conta, q):
        falha, self.falhar = self.falhar, None
        if falha == "antes":
            raise TimeoutError("tempo esgotado antes de chegar")
        if falha == "500":
            return self._erro(503, None, "Service Unavailable")
        if falha == "rejeitar":
            return self._erro(400, -2010, "Account has insufficient balance for requested action.")
        if any(o["clientOrderId"] == q["newClientOrderId"] and o["status"] == "NEW" for o in conta["ordens"]):
            return self._erro(400, -2010, "Duplicate order sent.")
        symbol, qty = q["symbol"], Decimal(q["quantity"])
        base = RULES[symbol][0]
        preco = self.precos[symbol]
        valor = qty * preco
        if q["side"] == "BUY":
            if conta["saldo"]["USDT"] < valor:
                return self._erro(400, -2010, "Account has insufficient balance for requested action.")
            conta["saldo"]["USDT"] -= valor
            conta["saldo"][base] += qty - qty * self.comissao
        else:
            if conta["saldo"][base] < qty:
                return self._erro(400, -2010, "Account has insufficient balance for requested action.")
            conta["saldo"][base] -= qty
            conta["saldo"]["USDT"] += valor
        ordem = {"symbol": symbol, "orderId": next(self._ids), "clientOrderId": q["newClientOrderId"],
                 "transactTime": int(time.time() * 1000), "origQty": q["quantity"], "executedQty": q["quantity"],
                 "cummulativeQuoteQty": str(valor), "status": "FILLED", "type": "MARKET", "side": q["side"],
                 "fills": [{"price": str(preco), "qty": q["quantity"], "commission": str(qty * self.comissao),
                            "commissionAsset": base, "tradeId": next(self._ids)}]}
        conta["ordens"].append(ordem)
        self.enviadas.append(ordem)
        if falha == "depois":
            raise TimeoutError("tempo esgotado depois de processar")
        return self._ok(ordem)

    def ordem_aberta_estranha(self, key, cid="pq" + "f" * 32, symbol="BTCUSDT"):
        self.contas[key]["ordens"].append({"symbol": symbol, "orderId": next(self._ids), "clientOrderId": cid,
                                           "status": "NEW", "executedQty": "0", "side": "BUY", "fills": []})

    @staticmethod
    def _ok(data):
        return 200, json.dumps(data).encode()

    @staticmethod
    def _erro(status, code, msg):
        return status, json.dumps({"code": code, "msg": msg}).encode()
