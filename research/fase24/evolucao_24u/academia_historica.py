"""Academia histórica: baixa candles DIÁRIOS públicos (Binance), audita a qualidade, roda o replay e resume.

Uso: python academia_historica.py baixar <pasta> | rodar <pasta>
Nunca baixa nem lê nada a partir de 2026-12-16 (período reservado). Dados já examinados por laboratórios anteriores: resultado EXPLORATÓRIO.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "research" / "fase24" / "lab_v4")]

from palacio.coletivo import replay as R  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "LINKUSDT", "AVAXUSDT")
INICIO, RESERVADO, DIA = 1546300800000, 1797379200000, 86400000     # 2019-01-01 e 2026-12-16 (exclusivo)
VALIDACAO = 1704067200000                                            # 2024-01-01


def baixar(pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for s in ATIVOS:
        linhas, t = [], INICIO
        while t < RESERVADO:
            url = f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&startTime={t}&endTime={RESERVADO - 1}&limit=1000"
            d = json.load(urllib.request.urlopen(url, timeout=30))
            if not d:
                break
            linhas += [k[:6] for k in d if k[0] < RESERVADO]
            t = d[-1][0] + DIA
            time.sleep(0.2)
        with (pasta / f"{s}_1d.csv").open("w", newline="") as f:
            csv.writer(f).writerows(linhas)


def ler(pasta: Path, s: str) -> list:
    with (pasta / f"{s}_1d.csv").open() as f:
        velas = [(int(x[0]), *map(float, x[1:6])) for x in csv.reader(f)]
    if any(v[0] >= RESERVADO for v in velas):
        raise RuntimeError(f"{s}: contém dados do período reservado")
    return velas


def qualidade(velas: list) -> dict:
    ts = [v[0] for v in velas]
    return {"velas": len(velas), "primeira": R._data(ts[0]), "ultima": R._data(ts[-1]),
            "lacunas_dias": sum((b - a) // DIA - 1 for a, b in zip(ts, ts[1:]) if b - a > DIA), "duplicadas": len(ts) - len(set(ts)),
            "fora_de_ordem": sum(b <= a for a, b in zip(ts, ts[1:])),
            "incoerentes": sum(not (v[3] <= min(v[1], v[4]) and max(v[1], v[4]) <= v[2] and v[3] > 0) for v in velas),
            "sem_volume": sum(v[5] <= 0 for v in velas)}


def metricas(r: list[float]) -> dict:
    eq, pico, queda = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x
        pico = max(pico, eq)
        queda = min(queda, eq / pico - 1)
    m = sum(r) / len(r)
    sd = (sum((x - m) ** 2 for x in r) / (len(r) - 1)) ** 0.5
    return {"dias": len(r), "retorno": eq - 1, "sharpe": 0.0 if sd == 0 else m / sd * math.sqrt(365), "queda_max": queda}


def carteira(series: list[list]) -> list[tuple]:
    """Peso igual entre os ativos com dado naquele dia."""
    por_dia: dict = {}
    for s in series:
        for t, x in s:
            por_dia.setdefault(t, []).append(x)
    return [(t, sum(v) / len(v)) for t, v in sorted(por_dia.items())]


def rodar(pasta: Path) -> dict:
    from auditoria_economica import bootstrap_blocos  # laboratório anterior: mesmo bootstrap e mesma correção
    from validar_v4 import dsr, holm
    dados = {s: ler(pasta, s) for s in ATIVOS}
    mem = Memoria()
    res, rets, n_exp = {}, {}, 0
    for regra in R.REGRAS:
        for com in (False, True):
            if com and regra in ("caixa", "comprar_manter"):
                continue
            nome = regra + ("+memoria" if com else "")
            saidas = {s: R.rodar(v, regra, s, com) for s, v in dados.items()}
            port = carteira([x["retornos"] for x in saidas.values()])
            exps = [e for x in saidas.values() for e in x["experiencias"]]
            rets[nome] = port
            res[nome] = {"desenvolvimento": metricas([x for t, x in port if t < VALIDACAO]), "validacao": metricas([x for t, x in port if t >= VALIDACAO]),
                         "custo_dobrado_validacao": metricas([x for t, x in carteira([R.rodar(v, regra, s, com, 2 * R.CUSTO_LADO)["retornos"] for s, v in dados.items()]) if t >= VALIDACAO]),
                         "operacoes": len(exps), "vetos_por_memoria": sum(x["vetos_por_memoria"] for x in saidas.values()),
                         "erros": dict(Counter(c for e in exps for c in e["erros"]))}
            if not com:
                for e in exps:
                    if e["erros"]:
                        n_exp += 1
                        mem.registrar_experiencia(f"h{n_exp}", e["encerrado_em"], "CHRONOS", "replay-1", e["regra"], f"{e['ativo']} regime {e['regime']}",
                                                  f"decidido em {e['decidido_em']}", "comprar", [], e["confianca"], f"liquido {e['liquido']:.4f}: {','.join(e['erros'])}")
    testadas = [n for n in res if n not in ("caixa", "comprar_manter")]
    val = {n: [x for t, x in rets[n] if t >= VALIDACAO] for n in testadas}
    ps = {n: bootstrap_blocos(v) if any(v) else 1.0 for n, v in val.items()}
    ajust = holm(ps)
    srs = [metricas(v)["sharpe"] / math.sqrt(365) for v in val.values()]
    var = sum((x - sum(srs) / len(srs)) ** 2 for x in srs) / (len(srs) - 1)
    for n in testadas:
        res[n]["validacao"].update({"p_bootstrap": ps[n], "p_holm": ajust[n], "dsr": dsr(val[n], var, n=len(testadas))})
    return {"aviso": "exploratório: 2019–2026 já foi examinado; NÃO é confirmação nem evidência de rentabilidade",
            "configuracoes_testadas": len(testadas), "custo_por_lado": R.CUSTO_LADO,
            "qualidade": {s: qualidade(v) for s, v in dados.items()},
            "manifesto": {s: hashlib.sha256((pasta / f"{s}_1d.csv").read_bytes()).hexdigest() for s in ATIVOS},
            "resultados": res, "experiencias_com_erro_registradas": n_exp, "memoria_integra": mem.integra()}


if __name__ == "__main__":
    pasta = Path(sys.argv[2])
    if sys.argv[1] == "baixar":
        baixar(pasta)
        print(sum(f.stat().st_size for f in pasta.glob("*_1d.csv")), "bytes")
    else:
        t = time.time()
        out = rodar(pasta)
        out["tempo_s"] = round(time.time() - t, 1)
        (Path(__file__).parent / "RESULTADO_ACADEMIA.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False))
