"""Analise de custos de execucao a partir de livros de ofertas e de klines.

Somente calculo (sem rede). Todas as funcoes sao deterministicas.
Medicoes de livro descrevem CUSTO DE EXECUCAO; nao geram sinais nem testam estrategias.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

TAMANHOS_USDT = (100, 500, 1000, 5000, 10000, 50000)
FAIXAS_PCT = (0.05, 0.1, 0.25, 0.5)
PREMISSA_SLIPPAGE_BPS = 5.0   # 0,05% por lado
PREMISSA_TAXA_BPS = 10.0      # 0,10% por lado
DATA_CORTE_MS = 1797379200000  # 2026-12-16T00:00:00Z: nada a partir daqui e lido


def limpar_lado(niveis, lado):
    """Converte [[preco, qtd], ...] em lista ordenada (melhor primeiro), descartando invalidos."""
    out = []
    for n in niveis or []:
        try:
            p, q = float(n[0]), float(n[1])
        except (TypeError, ValueError, IndexError):
            continue
        if not (math.isfinite(p) and math.isfinite(q)) or p <= 0 or q <= 0:
            continue
        out.append((p, q))
    out.sort(key=lambda x: x[0], reverse=(lado == "bid"))
    return out


def spread_bps(bids, asks):
    """Spread (ask-bid)/mid em bps; None se livro vazio ou cruzado."""
    if not bids or not asks:
        return None
    b, a = bids[0][0], asks[0][0]
    if a < b:
        return None
    mid = (a + b) / 2
    return (a - b) / mid * 1e4


def meio(bids, asks):
    if not bids or not asks:
        return None
    return (bids[0][0] + asks[0][0]) / 2


def profundidade_usdt(niveis, mid, pct, lado):
    """Valor (USDT) disponivel ate pct% do preco medio, de um lado. Retorna (valor, cobertura_completa)."""
    if not niveis or mid is None:
        return None
    lim = mid * (1 - pct / 100) if lado == "bid" else mid * (1 + pct / 100)
    tot = 0.0
    for p, q in niveis:
        if (lado == "bid" and p < lim) or (lado == "ask" and p > lim):
            return tot, True
        tot += p * q
    # o livro baixado terminou antes de atingir a faixa: valor e limite inferior (censurado)
    return tot, False


def varredura(niveis, notional):
    """Market order de notional USDT varrendo o livro. Retorna dict ou None.

    preco_medio = USDT gasto / quantidade; preenchido_usdt pode ser < notional (livro insuficiente).
    """
    if not niveis or notional <= 0:
        return None
    restante = float(notional)
    gasto = 0.0
    qtd = 0.0
    for p, q in niveis:
        v = p * q
        if v >= restante:
            qtd += restante / p
            gasto += restante
            restante = 0.0
            break
        qtd += q
        gasto += v
        restante -= v
    if qtd <= 0:
        return None
    return {"preco_medio": gasto / qtd, "preenchido_usdt": gasto, "completo": restante <= 1e-9}


def slippage_ordem(bids, asks, notional, lado):
    """Slippage em bps de uma market order. lado: 'buy' (consome asks) ou 'sell' (consome bids).

    vs_toque: preco medio vs melhor preco do mesmo lado (impacto puro de profundidade).
    vs_meio: preco medio vs preco medio do livro (meio spread + impacto = custo de cruzar).
    """
    if not bids or not asks:
        return None
    mid = meio(bids, asks)
    if lado == "buy":
        r = varredura(asks, notional)
        if r is None:
            return None
        toque = asks[0][0]
        vs_toque = (r["preco_medio"] - toque) / toque * 1e4
        vs_meio = (r["preco_medio"] - mid) / mid * 1e4
    else:
        r = varredura(bids, notional)
        if r is None:
            return None
        toque = bids[0][0]
        vs_toque = (toque - r["preco_medio"]) / toque * 1e4
        vs_meio = (mid - r["preco_medio"]) / mid * 1e4
    return {"vs_toque_bps": vs_toque, "vs_meio_bps": vs_meio, "completo": r["completo"]}


def resumo_livro(bid_raw, ask_raw):
    """Resumo de um snapshot: apenas custos (sem precos)."""
    bids, asks = limpar_lado(bid_raw, "bid"), limpar_lado(ask_raw, "ask")
    sp = spread_bps(bids, asks)
    if sp is None:
        return None
    mid = meio(bids, asks)
    res = {"spread_bps": sp, "prof": {}, "slip": {}}
    for pct in FAIXAS_PCT:
        res["prof"][str(pct)] = {
            "bid": profundidade_usdt(bids, mid, pct, "bid"),
            "ask": profundidade_usdt(asks, mid, pct, "ask"),
        }
    for t in TAMANHOS_USDT:
        res["slip"][str(t)] = {"buy": slippage_ordem(bids, asks, t, "buy"),
                               "sell": slippage_ordem(bids, asks, t, "sell")}
    return res


def _med(xs):
    xs = [x for x in xs if x is not None and math.isfinite(x)]
    return statistics.median(xs) if xs else None


def _q(xs, p):
    xs = sorted(x for x in xs if x is not None and math.isfinite(x))
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def agregar_amostras(amostras):
    """amostras: lista de dicts {simbolo, hora_utc, dia_semana, resumo}. Agrega por simbolo."""
    por = defaultdict(list)
    for a in amostras:
        if a.get("resumo"):
            por[a["simbolo"]].append(a)
    saida = {}
    for sim, lst in por.items():
        r = {"n": len(lst),
             "spread_bps": {"mediana": _med([a["resumo"]["spread_bps"] for a in lst]),
                            "p95": _q([a["resumo"]["spread_bps"] for a in lst], 0.95),
                            "max": _q([a["resumo"]["spread_bps"] for a in lst], 1.0)},
             "profundidade_usdt_mediana": {}, "slippage_bps": {}, "por_hora_utc": {}, "por_dia_semana": {}}
        for pct in FAIXAS_PCT:
            for lado in ("bid", "ask"):
                vals = [(a["resumo"]["prof"][str(pct)][lado] or (None, None)) for a in lst]
                r["profundidade_usdt_mediana"][f"{pct}%_{lado}"] = {
                    "mediana": _med([v[0] for v in vals]),
                    "cobertura_completa_em": sum(1 for v in vals if v[1]) / len(vals)}
        for t in TAMANHOS_USDT:
            for lado in ("buy", "sell"):
                xs = [a["resumo"]["slip"][str(t)][lado] for a in lst]
                xs = [x for x in xs if x]
                r["slippage_bps"][f"{t}_{lado}"] = {
                    "vs_meio_mediana": _med([x["vs_meio_bps"] for x in xs]),
                    "vs_meio_p95": _q([x["vs_meio_bps"] for x in xs], 0.95),
                    "vs_toque_mediana": _med([x["vs_toque_bps"] for x in xs]),
                    "vs_toque_p95": _q([x["vs_toque_bps"] for x in xs], 0.95),
                    "fracao_completa": (sum(1 for x in xs if x["completo"]) / len(xs)) if xs else None}
        for chave, campo in (("por_hora_utc", "hora_utc"), ("por_dia_semana", "dia_semana")):
            g = defaultdict(list)
            for a in lst:
                g[a[campo]].append(a["resumo"])
            for k, rs in sorted(g.items()):
                r[chave][str(k)] = {
                    "n": len(rs),
                    "spread_bps_mediana": _med([x["spread_bps"] for x in rs]),
                    "slip_500_buy_vs_meio": _med([(x["slip"]["500"]["buy"] or {}).get("vs_meio_bps") for x in rs]),
                    "slip_10000_buy_vs_meio": _med([(x["slip"]["10000"]["buy"] or {}).get("vs_meio_bps") for x in rs])}
        saida[sim] = r
    return saida


# ---------------- Proxies a partir de klines historicos (< 2026-12-16) ----------------

def ler_klines(caminho):
    """CSV sem cabecalho: abertura_ms, o, h, l, c, volume. Descarta tudo >= data de corte."""
    out = []
    for lin in Path(caminho).read_text().splitlines():
        p = lin.split(",")
        if len(p) < 6:
            continue
        try:
            t = int(p[0])
            o, h, l, c, v = (float(x) for x in p[1:6])
        except ValueError:
            continue
        if t >= DATA_CORTE_MS or not all(math.isfinite(x) for x in (o, h, l, c)) or l <= 0 or h < l:
            continue
        out.append((t, o, h, l, c, v))
    return out


def corwin_schultz(ks):
    """Serie do estimador de spread de Corwin-Schultz (2012) por par de barras consecutivas.

    S = 2(e^a - 1)/(1 + e^a); a = (sqrt(2B) - sqrt(B))/(3 - 2 sqrt 2) - sqrt(G/(3 - 2 sqrt 2)).
    Valores negativos sao truncados em 0 (convencao do artigo). PROXY: nao e spread observado.
    """
    k = 3 - 2 * math.sqrt(2)
    out = []
    for (t0, _, h0, l0, _, _), (t1, _, h1, l1, _, _) in zip(ks, ks[1:]):
        b = math.log(h0 / l0) ** 2 + math.log(h1 / l1) ** 2
        g = math.log(max(h0, h1) / min(l0, l1)) ** 2
        a = (math.sqrt(2 * b) - math.sqrt(b)) / k - math.sqrt(g / k)
        ea = math.exp(a)
        s = 2 * (ea - 1) / (1 + ea)
        out.append((t1, max(s, 0.0)))
    return out


def roll_spread(closes):
    """Estimador de Roll: 2*sqrt(-cov(dp_t, dp_t-1)) se cov < 0, senao 0 (em unidades de preco relativo via log)."""
    if len(closes) < 4:
        return None
    r = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    m1, m2 = r[1:], r[:-1]
    mu1, mu2 = statistics.fmean(m1), statistics.fmean(m2)
    cov = statistics.fmean([(x - mu1) * (y - mu2) for x, y in zip(m1, m2)])
    return 2 * math.sqrt(-cov) if cov < 0 else 0.0


def proxies_por_hora_e_regime(ks, n_regimes=3):
    """Mediana de Corwin-Schultz (bps) por hora UTC, dia da semana e por terços de volatilidade mensal."""
    cs = corwin_schultz(ks)
    por_hora, por_dia = defaultdict(list), defaultdict(list)
    por_mes = defaultdict(list)
    import datetime as _dt
    for t, s in cs:
        d = _dt.datetime.fromtimestamp(t / 1000, _dt.timezone.utc)
        por_hora[d.hour].append(s * 1e4)
        por_dia[d.weekday()].append(s * 1e4)
        por_mes[d.strftime("%Y-%m")].append(s * 1e4)
    # regime = volatilidade realizada mensal (desvio dos retornos horarios de fechamento)
    ret_mes = defaultdict(list)
    for a, b in zip(ks, ks[1:]):
        d = _dt.datetime.fromtimestamp(b[0] / 1000, _dt.timezone.utc)
        ret_mes[d.strftime("%Y-%m")].append(math.log(b[4] / a[4]))
    vol = {m: statistics.pstdev(r) for m, r in ret_mes.items() if len(r) > 100}
    ordem = sorted(vol, key=vol.get)
    n = len(ordem)
    regimes = {}
    for i, nome in enumerate(("vol_baixa", "vol_media", "vol_alta")[:n_regimes]):
        meses = ordem[i * n // n_regimes:(i + 1) * n // n_regimes]
        xs = [x for m in meses for x in por_mes[m]]
        regimes[nome] = {"meses": meses, "cs_bps_mediana": _med(xs), "cs_bps_media": statistics.fmean(xs) if xs else None}
    closes = [k[4] for k in ks]
    return {
        "n_barras": len(ks),
        "cs_bps_mediana_geral": _med([s * 1e4 for _, s in cs]),
        "cs_bps_media_geral": statistics.fmean([s * 1e4 for _, s in cs]),
        "roll_bps_serie_inteira": (roll_spread(closes) or 0) * 1e4,
        "cs_bps_mediana_por_hora_utc": {str(h): _med(v) for h, v in sorted(por_hora.items())},
        "cs_bps_mediana_por_dia_semana": {str(d): _med(v) for d, v in sorted(por_dia.items())},
        "regimes_por_volatilidade_mensal": regimes,
    }


def principal(amostras_path, klines_dir, saida):
    amostras = [json.loads(l) for l in Path(amostras_path).read_text().splitlines() if l.strip()]
    res = {"livro_ao_vivo": agregar_amostras(amostras), "proxy_klines": {}}
    for s in ("BTCUSDT", "ETHUSDT"):
        ks = ler_klines(Path(klines_dir) / f"{s}_1h.csv")
        res["proxy_klines"][s] = proxies_por_hora_e_regime(ks)
    res["premissas_simulador"] = {"taxa_bps_por_lado": PREMISSA_TAXA_BPS, "slippage_bps_por_lado": PREMISSA_SLIPPAGE_BPS}
    Path(saida).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    principal(sys.argv[1], sys.argv[2], sys.argv[3])
