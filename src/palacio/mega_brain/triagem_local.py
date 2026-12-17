"""Triagem de notícias sem IA paga: identificação, deduplicação semântica leve, assunto, ativos e tom.

Determinística e reprodutível (sem modelo, sem rede). Serve de: (1) alternativa quando a IA não pode ser chamada;
(2) referência para medir se a IA agrega algo além de regras simples.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from collections import Counter

PARADAS = set("""a o e de da do das dos em no na nos nas um uma para por com sem que se ao à as os é
the a an of to in on for and or as at by with from is are be its it this that after amid over into
than via""".split())

ATIVOS = {
    "BTCUSDT": ("bitcoin", "btc", "satoshi", "miner", "mining", "halving", "mstr", "strategy", "etf"),
    "ETHUSDT": ("ethereum", "eth", "ether", "vitalik", "layer 2", "l2", "staking", "defi"),
}
MERCADO = ("crypto", "cripto", "stablecoin", "sec", "fed", "federal reserve", "regulat", "exchange", "binance",
           "coinbase", "market", "tariff", "inflation", "rate", "treasury", "etf")
ASSUNTOS = {
    "regulacao": ("sec", "regulat", "law", "bill", "approval", "approve", "lawsuit", "court", "ban", "license",
                  "compliance", "policy", "senate", "congress"),
    "macro": ("fed", "federal reserve", "inflation", "rate", "cpi", "treasury", "fomc", "tariff", "jobs", "recession"),
    "seguranca": ("hack", "exploit", "theft", "stolen", "breach", "attack", "scam", "fraud", "quantum"),
    "fluxo": ("etf", "inflow", "outflow", "fund", "treasury company", "buys", "purchase", "accumulat", "whale"),
    "mercado": ("price", "rally", "drop", "falls", "surge", "soars", "plunge", "record", "bearish", "bullish"),
    "tecnologia": ("upgrade", "launch", "network", "protocol", "mainnet", "wallet", "layer"),
}
POSITIVO = ("soar", "surge", "rally", "gain", "jump", "record high", "approv", "inflow", "bullish", "adopt",
            "rise", "rises", "up ", "beat", "reopen", "wins", "buys")
NEGATIVO = ("drop", "fall", "plunge", "crash", "hack", "exploit", "theft", "stolen", "outflow", "bearish", "ban",
            "lawsuit", "fear", "sell-off", "selloff", "liquidat", "down ", "loss", "fraud", "warn", "risk")


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9$%. ]+", " ", t).strip()


def palavras(texto: str) -> set[str]:
    return {w for w in normalizar(texto).replace(".", " ").split() if w not in PARADAS and len(w) > 1}


def identificador(item: dict) -> str:
    """Mesma notícia = mesma URL sem parâmetros; sem URL, o título normalizado. Independe da fonte e da hora."""
    url = (item.get("url") or "").split("?")[0].rstrip("/").lower()
    base = url or " ".join(sorted(palavras(item.get("title", ""))))
    return hashlib.sha256(base.encode()).hexdigest()[:20]


def _trigramas(texto: str) -> Counter:
    t = f"  {normalizar(texto)}  "
    return Counter(t[i:i + 3] for i in range(len(t) - 2))


def similaridade(a: str, b: str) -> float:
    """Cosseno entre trigramas de caracteres: pega a mesma notícia reescrita por outra fonte."""
    x, y = _trigramas(a), _trigramas(b)
    num = sum(v * y[k] for k, v in x.items())
    den = math.sqrt(sum(v * v for v in x.values()) * sum(v * v for v in y.values()))
    return num / den if den else 0.0


def deduplicar(itens: list[dict], limiar: float = 0.72) -> list[dict]:
    """Mantém o primeiro de cada grupo (mais antigo) e acumula as fontes. Ordem de saída = ordem de entrada."""
    saida: list[dict] = []
    for item in itens:
        ident = identificador(item)
        for k in saida:
            if k["_id"] == ident or similaridade(k["title"], item.get("title", "")) >= limiar:
                fonte = item.get("source")
                if fonte and fonte not in k["fontes"]:
                    k["fontes"].append(fonte)
                break
        else:
            saida.append({**item, "_id": ident, "fontes": [item.get("source")] if item.get("source") else []})
    return saida


def _contem(texto: str, termos) -> list[str]:
    t = f" {normalizar(texto)} "
    return [x for x in termos if (f" {x}" in t) or (len(x) > 4 and x in t)]


def classificar(item: dict) -> dict:
    """Análise por regras de UMA notícia, no mesmo formato da análise por IA em lote."""
    titulo = item.get("title", "")
    ativos = [s for s, termos in ATIVOS.items() if _contem(titulo, termos)]
    geral = bool(_contem(titulo, MERCADO))
    assuntos = [a for a, termos in ASSUNTOS.items() if _contem(titulo, termos)] or ["outros"]
    pos, neg = len(_contem(titulo, POSITIVO)), len(_contem(titulo, NEGATIVO))
    tom = 1 if pos > neg else -1 if neg > pos else 0
    relevancia = min(1.0, 0.25 * len(ativos) + (0.25 if geral else 0) + 0.25 * (assuntos != ["outros"])
                     + 0.25 * bool(pos or neg))
    return {"id": identificador(item), "ativos": ativos or (["MERCADO"] if geral else []), "assuntos": assuntos,
            "tom": tom, "relevancia": round(relevancia, 2), "metodo": "regras"}
