"""Coletor LIMITADO e autoencerravel do livro de ofertas publico da Binance (somente leitura).

- Somente HTTP GET em api.binance.com, caminhos /api/v3/depth e /api/v3/ticker/bookTicker.
- Sem credenciais, sem cabecalhos de autenticacao, sem endpoints assinados, sem ordens.
- Teto de tempo (max_segundos) e de requisicoes (max_requisicoes); <= 1 req/s, uma por vez.
- 429: espera Retry-After (backoff); 418: encerra imediatamente.
- Grava apenas resumos de custo (spread, profundidade, slippage) - nunca precos nem o livro bruto.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analisar_custos import resumo_livro  # noqa: E402

HOSTS_PERMITIDOS = frozenset({"api.binance.com"})
CAMINHOS_PERMITIDOS = frozenset({"/api/v3/depth", "/api/v3/ticker/bookTicker"})
SIMBOLOS_PERMITIDOS = frozenset({"BTCUSDT", "ETHUSDT"})
METODO = "GET"
LIMITE_PROFUNDIDADE = 5000   # peso 250 por chamada (doc oficial); 2 simbolos a cada >=2 min << 6000/min
INTERVALO_MIN_REQ_S = 1.1
ULTIMA_REQ = [0.0]


class Parar418(Exception):
    pass


class TetoRequisicoes(Exception):
    pass


def validar_url(url):
    from urllib.parse import urlparse, parse_qs
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in HOSTS_PERMITIDOS or u.path not in CAMINHOS_PERMITIDOS:
        raise ValueError("URL fora da lista permitida")
    q = parse_qs(u.query)
    if q.get("symbol", [""])[0] not in SIMBOLOS_PERMITIDOS:
        raise ValueError("simbolo nao permitido")
    if "signature" in q or "timestamp" in q:
        raise ValueError("parametros assinados proibidos")
    return u


class Cliente:
    def __init__(self, max_requisicoes, abrir=urllib.request.urlopen, dormir=time.sleep, relogio=time.monotonic):
        self.max_req, self.n_req = max_requisicoes, 0
        self.abrir, self.dormir, self.relogio = abrir, dormir, relogio

    def get_json(self, url, tentativas=3):
        validar_url(url)
        for _ in range(tentativas):
            if self.n_req >= self.max_req:
                raise TetoRequisicoes()
            espera = INTERVALO_MIN_REQ_S - (self.relogio() - ULTIMA_REQ[0])
            if espera > 0:
                self.dormir(espera)
            ULTIMA_REQ[0] = self.relogio()
            self.n_req += 1
            req = urllib.request.Request(url, method=METODO, headers={"User-Agent": "coletor-custos-somente-leitura"})
            try:
                with self.abrir(req, timeout=20) as r:
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if e.code == 418:
                    raise Parar418()
                if e.code == 429:
                    ra = e.headers.get("Retry-After") if e.headers else None
                    self.dormir(min(float(ra) if ra else 30, 120))
                    continue
                raise
        return None


def coletar(simbolos, max_segundos, intervalo_s, max_requisicoes, saida, cliente=None, dormir=time.sleep, relogio=time.monotonic):
    cliente = cliente or Cliente(max_requisicoes)
    t0 = relogio()
    n = 0
    motivo = "tempo"
    try:
        while relogio() - t0 < max_segundos:
            ini = relogio()
            agora = dt.datetime.now(dt.timezone.utc)
            for s in simbolos:
                d = cliente.get_json(f"https://api.binance.com/api/v3/depth?symbol={s}&limit={LIMITE_PROFUNDIDADE}")
                if not d:
                    continue
                res = resumo_livro(d.get("bids"), d.get("asks"))
                amostra = {"simbolo": s, "hora_utc": agora.hour, "dia_semana": agora.weekday(),
                           "minuto_do_dia_utc": agora.hour * 60 + agora.minute, "resumo": res}
                with open(saida, "a", encoding="utf-8") as f:
                    f.write(json.dumps(amostra) + "\n")
                n += 1
            resto = intervalo_s - (relogio() - ini)
            if resto > 0 and relogio() - t0 + resto < max_segundos:
                dormir(resto)
            elif relogio() - t0 + resto >= max_segundos:
                motivo = "tempo"
                break
    except Parar418:
        motivo = "418"
    except TetoRequisicoes:
        motivo = "teto_requisicoes"
    return {"amostras": n, "requisicoes": cliente.n_req, "motivo_fim": motivo}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-segundos", type=int, default=2400)
    ap.add_argument("--intervalo", type=int, default=120)
    ap.add_argument("--max-requisicoes", type=int, default=150)
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()
    if a.max_segundos > 3 * 3600 or a.intervalo < 60:
        sys.exit("limites: max 3 h, intervalo >= 60 s")
    print(json.dumps(coletar(sorted(SIMBOLOS_PERMITIDOS), a.max_segundos, a.intervalo, a.max_requisicoes, a.saida)))
