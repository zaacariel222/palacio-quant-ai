"""Avaliação do TREND V3 (PROTOCOLO_24X). Uso: python avaliar_trend_v3.py PASTA_DIARIOS

Lê `<PAR>_1d.csv` (abertura_ms, o, h, l, c, v; sem cabeçalho), sem rede. Grava RESULTADO_TREND_V3.json.
Controles: deslocamento circular da série de alvos dentro da janela (determinístico, sem semente):
na avaliação, todos os deslocamentos possíveis; no desenvolvimento, 500 igualmente espaçados.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[2] / "src"))
from palacio.aprimoramento import trend_v3 as T  # noqa: E402

PARES = ("ADAUSDT", "AVAXUSDT", "BNBUSDT", "BTCUSDT", "ETHUSDT", "LINKUSDT", "SOLUSDT", "XRPUSDT")
HIPOTESES = ("T1", "T2", "T3")
AQUECIMENTO = 200
DIA = 86_400_000


def ms(texto):
    return int(datetime.fromisoformat(texto).replace(tzinfo=timezone.utc).timestamp() * 1000)


def data(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).date().isoformat()


INICIO_AVALIACAO = ms("2025-03-01")
LIMITE = ms("2026-12-16")  # nada desta data em diante


def ler(pasta, par):
    bruto = (Path(pasta) / f"{par}_1d.csv").read_bytes()
    linhas = [x.split(",") for x in bruto.decode().split()]
    linhas = [x for x in linhas if int(x[0]) < LIMITE]
    tempos = [int(x[0]) for x in linhas]
    if any(b - a != DIA for a, b in zip(tempos, tempos[1:])):
        raise SystemExit(f"{par}: lacuna ou duplicata nas velas diárias")
    return {"t": tempos, "o": [float(x[1]) for x in linhas], "c": [float(x[4]) for x in linhas],
            "sha256": hashlib.sha256(bruto).hexdigest()}


def resumo(sim):
    return {**T.metricas(sim["curva"]), "giro": sim["giro"], "exposicao": sim["exposicao"],
            "custos_pagos": sim["custos"], "trocas": sim["trocas"]}


def carteira(sims):
    """1/8 do capital em cada par, sem rebalancear entre pares. Custos em fração do capital da carteira."""
    curva = np.mean([s["curva"] for s in sims], axis=0).tolist()
    return {**T.metricas(curva), **{nome: float(np.mean([s[chave] for s in sims])) for nome, chave in
            (("giro", "giro"), ("exposicao", "exposicao"), ("custos_pagos", "custos"), ("trocas", "trocas"))}}


def janela(d, ini_ms, fim_ms):
    """Índices [i, j) dos dias de execução."""
    i = next(k for k, t in enumerate(d["t"]) if t >= ini_ms)
    j = next((k for k, t in enumerate(d["t"]) if t >= fim_ms), len(d["t"]))
    return i, j


def controles(d, i, j, pesos, deslocamentos):
    liquidos, exposicao, trocas, giro = [], [], [], []
    for s in deslocamentos:
        sim = T.simular(d["o"][i:j], d["c"][i:j], pesos[-s:] + pesos[:-s])
        liquidos.append(sim["curva"][-1] - 1)
        exposicao.append(sim["exposicao"])
        trocas.append(sim["trocas"])
        giro.append(sim["giro"])
    return np.array(liquidos), {"exposicao_media": float(np.mean(exposicao)),
                                "trocas_min": min(trocas), "trocas_mediana": float(np.median(trocas)),
                                "trocas_max": max(trocas), "giro_medio": float(np.mean(giro))}


def resumo_controles(liquidos, real, info):
    return {"n": len(liquidos), "p05": float(np.percentile(liquidos, 5)),
            "mediana": float(np.median(liquidos)), "p95": float(np.percentile(liquidos, 95)),
            "percentil_da_estrategia": float(np.mean(liquidos < real)),
            "supera_p95": bool(real > np.percentile(liquidos, 95)), **info}


def avaliar(dados, alvos, janelas, carteira_janela, todos_deslocamentos):
    por_par = {}
    for par, d in dados.items():
        i, j = janelas[par]
        por_par[par] = {"inicio": data(d["t"][i]), "fim": data(d["t"][j - 1]), "dias": j - i, "estrategias": {}}
        for nome in T.ESTRATEGIAS:
            pesos = alvos[par][nome][i - 1:j - 1]  # decisão no fechamento anterior
            r = resumo(T.simular(d["o"][i:j], d["c"][i:j], pesos))
            if nome in HIPOTESES:
                n = j - i
                desl = range(1, n) if todos_deslocamentos else [int(x) for x in np.linspace(1, n - 1, 500)]
                liq, info = controles(d, i, j, pesos, desl)
                r["controles"] = resumo_controles(liq, r["liquido"], info)
            por_par[par]["estrategias"][nome] = r
    cart = {}
    for nome in T.ESTRATEGIAS:
        sims, pesos = [], {}
        for par, d in dados.items():
            i, j = carteira_janela[par]
            pesos[par] = alvos[par][nome][i - 1:j - 1]
            sims.append(T.simular(d["o"][i:j], d["c"][i:j], pesos[par]))
        cart[nome] = carteira(sims)
        if nome in HIPOTESES:
            # informativo: mesmo deslocamento nos 8 pares, preserva a correlação entre eles
            n = len(pesos[PARES[0]])
            desl = range(1, n) if todos_deslocamentos else [int(x) for x in np.linspace(1, n - 1, 500)]
            liq = []
            for s in desl:
                finais = [T.simular(d["o"][slice(*carteira_janela[p])], d["c"][slice(*carteira_janela[p])],
                                    pesos[p][-s:] + pesos[p][:-s])["curva"][-1] for p, d in dados.items()]
                liq.append(np.mean(finais) - 1)
            liq = np.array(liq)
            cart[nome]["controles"] = resumo_controles(liq, cart[nome]["liquido"], {})
    ini = carteira_janela[PARES[0]][0]
    return {"por_par": por_par, "carteira": {"inicio": data(dados[PARES[0]]["t"][ini]), "estrategias": cart}}


def main(pasta):
    dados = {p: ler(pasta, p) for p in PARES}
    alvos = {p: {n: T.exposicoes(n, d["t"], d["c"]) for n in T.ESTRATEGIAS} for p, d in dados.items()}

    insuficientes = [p for p, d in dados.items() if janela(d, INICIO_AVALIACAO, LIMITE)[0] <= AQUECIMENTO]
    if insuficientes:
        raise SystemExit(f"sem histórico para aquecer: {insuficientes}")
    aval = {p: janela(d, INICIO_AVALIACAO, LIMITE) for p, d in dados.items()}

    dev = {p: (AQUECIMENTO, janela(d, INICIO_AVALIACAO, LIMITE)[0]) for p, d in dados.items()}
    comum = max(d["t"][AQUECIMENTO] for d in dados.values())
    dev_cart = {p: janela(d, comum, INICIO_AVALIACAO) for p, d in dados.items()}

    saida = {
        "protocolo": "research/fase24/conclusao_24x/PROTOCOLO_24X.md",
        "custo_por_lado": T.CUSTO,
        "dados": {p: {"inicio": data(d["t"][0]), "fim": data(d["t"][-1]), "velas": len(d["t"]),
                      "sha256": d["sha256"]} for p, d in dados.items()},
        "desenvolvimento": avaliar(dados, alvos, dev, dev_cart, False),
        "avaliacao": avaliar(dados, alvos, aval, aval, True),
    }
    criterio = {}
    for h in HIPOTESES:
        liquido = saida["avaliacao"]["carteira"]["estrategias"][h]["liquido"]
        vence = [p for p in PARES
                 if saida["avaliacao"]["por_par"][p]["estrategias"][h]["controles"]["supera_p95"]]
        criterio[h] = {"liquido_carteira": liquido, "pares_acima_p95": len(vence), "pares": vence,
                       "vantagem_demonstrada": bool(liquido > 0 and len(vence) >= 6)}
    saida["criterio"] = criterio
    (AQUI / "RESULTADO_TREND_V3.json").write_text(json.dumps(saida, indent=1, ensure_ascii=False),
                                                  encoding="utf-8")

    for fase in ("desenvolvimento", "avaliacao"):
        print(f"== {fase} carteira desde {saida[fase]['carteira']['inicio']}")
        for n, r in saida[fase]["carteira"]["estrategias"].items():
            c = r.get("controles")
            extra = f" ctrl med {c['mediana']:+.3f} p95 {c['p95']:+.3f} pct {c['percentil_da_estrategia']:.2f}" if c else ""
            print(f"{n:17s} liq {r['liquido']:+.3f} sh {r['sharpe']:+.2f} dd {r['queda_maxima']:.3f} "
                  f"giro {r['giro']:.1f} exp {r['exposicao']:.2f} custo {r['custos_pagos']:.4f} trocas {r['trocas']:.1f}{extra}")
        for p, v in saida[fase]["por_par"].items():
            print(p, v["inicio"], v["dias"])
            for n, r in v["estrategias"].items():
                c = r.get("controles")
                extra = (f" | p95 {c['p95']:+.3f} med {c['mediana']:+.3f} pct {c['percentil_da_estrategia']:.2f} "
                         f"trocas {c['trocas_min']}-{c['trocas_max']} exp {c['exposicao_media']:.2f}") if c else ""
                print(f"   {n:17s} {r['liquido']:+.3f} {r['sharpe']:+.2f} {r['queda_maxima']:.3f} "
                      f"{r['giro']:.1f} {r['exposicao']:.2f} {r['custos_pagos']:.4f} {r['trocas']}{extra}")
    print(json.dumps(criterio))


if __name__ == "__main__":
    main(sys.argv[1])
