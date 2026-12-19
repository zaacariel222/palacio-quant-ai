"""24-W: compara TREND V1 e V2 (mesmos casos, custos e períodos). Sem rede, sem IA.

python avaliar_trend.py PASTA_DIARIOS PASTA_1H [--so-desenvolvimento]

A escolha de parâmetros usa só: cenários diários da partição "desenvolvimento" (antes de 2024) e 1 h antes de 01/03/2025.
Grava RESULTADO_TREND.json (só agregados). Com --so-desenvolvimento não grava nada e não toca na avaliação.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.aprimoramento import centro as C  # noqa: E402
from palacio.aprimoramento import trend_v2 as V2  # noqa: E402
from palacio.coletivo import cenarios_mercado as M  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.quant.indicators import adx, atr, sma  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT")


def ms(data: str) -> int:
    return int(datetime.fromisoformat(data).replace(tzinfo=timezone.utc).timestamp() * 1000)


CORTE = ms("2025-03-01")
FIM = ms("2026-12-13")                               # avaliação até 12/12/2026 inclusive
H = 3_600_000
GRADE = {"eficiencia": [{"n": n, "minimo": m} for n in (30, 40, 60) for m in (0.15, 0.25, 0.35)],
         "adx": [{"minimo": m} for m in (20, 25, 30)],
         "separacao": [{"k": k, "m": m} for k in (0.5, 1.0, 1.5) for m in (1, 3)]}
_1H: dict[str, list[Candle]] = {}
_DIA: dict[str, list[Candle]] = {}


def ler_1h(pasta: Path) -> dict[str, list[Candle]]:
    out = {}
    for s in ATIVOS:
        with (pasta / f"{s}_1h.csv").open() as f:
            linhas = [x for x in csv.reader(f) if x and x[0] != "t"]
        out[s] = [Candle(open_time=int(x[0]), open=float(x[1]), high=float(x[2]), low=float(x[3]), close=float(x[4]),
                         volume=float(x[5])) for x in linhas if int(x[0]) < C.RESERVADO]
    return out


def carregar(diarios: str, horas: str):
    _DIA.update({f.stem.replace("_1d", ""): M.ler(f) for f in sorted(Path(diarios).glob("*_1d.csv"))})
    _1H.update(ler_1h(Path(horas)))


def v1(velas: list[Candle]) -> str:
    d = V2.direcao([c.close for c in velas[-30:]])
    return "BUY" if d > 0 else "SELL" if d < 0 else "WAIT"


def decisor(versao):
    return v1 if versao is None else lambda w: V2.sinal_de(w, *versao)


def cenarios(versao, particao: str, bib=None) -> dict:
    bib = bib or M.biblioteca(_DIA, particao)
    f = decisor(versao)
    contagem = {}
    for rotulo, certo in (("tendencia_alta", "BUY"), ("tendencia_baixa", "SELL"), ("lateralizacao", "WAIT")):
        sinais = [f(w) for w in bib[rotulo]]
        contagem[rotulo] = (sum(s == certo for s in sinais), len(sinais))

    def taxa(*nomes):
        k, n = (sum(contagem[x][i] for x in nomes) for i in (0, 1))
        return {"acertos": k, "n": n, "taxa": round(k / n, 4) if n else None, "ic95_wilson": [round(x, 4) for x in C.wilson(k, n)]}

    return {"direcao_em_tendencia": taxa("tendencia_alta", "tendencia_baixa"), "abstencao_em_lateral": taxa("lateralizacao"),
            "por_rotulo": {k: list(v) for k, v in contagem.items()}}


def financeiro(versao, inicio: int, fim: int, custo: float = C.CUSTO_POR_LADO) -> dict:
    out = {}
    f = decisor(versao)
    for s, velas in _1H.items():
        direcoes, estados = [], []

        def registrar(w):
            x = f(w)
            estados.append(x)
            if x != "WAIT":
                direcoes.append(x)
            return x

        r = C.reproduzir(velas, registrar, inicio, fim, custo)
        r["mudancas_de_direcao"] = sum(a != b for a, b in zip(direcoes, direcoes[1:]))       # BUY <-> SELL, ignorando WAIT
        r["mudancas_de_estado"] = sum(a != b for a, b in zip(estados, estados[1:]))          # inclui entrar/sair de WAIT
        out[s] = r
    return out


def _desenvolver(versao) -> dict:
    return {"hipotese": versao[0], "params": versao[1], "cenarios": cenarios(versao, "desenvolvimento"),
            "financeiro": financeiro(versao, 0, CORTE)}


def _passa(c) -> bool:
    return c["direcao_em_tendencia"]["taxa"] >= 0.80 and c["abstencao_em_lateral"]["taxa"] >= 0.50


def _ordem(x):
    """Regra de escolha (fixada antes de rodar): 1) cumprir os dois cenários; 2) maior pior-líquido entre BTC e ETH.
    Sem nenhuma que cumpra: maior média dos dois cenários."""
    c = x["cenarios"]
    if _passa(c):
        return 1, min(x["financeiro"][s]["liquido"] for s in ATIVOS)
    return 0, (c["direcao_em_tendencia"]["taxa"] + c["abstencao_em_lateral"]["taxa"]) / 2


def selecionar(pool) -> tuple[dict, dict, list]:
    todas = list(pool.map(_desenvolver, [(h, p) for h, g in GRADE.items() for p in g]))
    melhores = {h: max((x for x in todas if x["hipotese"] == h), key=_ordem) for h in GRADE}
    return melhores, max(melhores.values(), key=_ordem), todas


def _compacto(x) -> dict:
    return {"hipotese": x["hipotese"], "params": x["params"],
            "direcao": x["cenarios"]["direcao_em_tendencia"]["taxa"], "abstencao": x["cenarios"]["abstencao_em_lateral"]["taxa"],
            "liquido": {s: round(x["financeiro"][s]["liquido"], 4) for s in ATIVOS},
            "operacoes": {s: x["financeiro"][s]["operacoes"] for s in ATIVOS}, "cumpre_cenarios": _passa(x["cenarios"])}


def _auc(pos, neg):
    """Probabilidade de um valor do grupo `pos` superar um do grupo `neg` (0,5 = não distingue)."""
    if not pos or not neg:
        return None
    return round(sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg)), 4)


def saidas_trend(finais: dict) -> dict:
    """As 349 saídas "TREND virou baixa" da 24-K. Variáveis usam só velas fechadas na decisão; o preço 24 h depois
    é usado APENAS como rótulo do diagnóstico (nunca entra em regra)."""
    ops = json.loads((RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json").read_text(encoding="utf-8"))["operacoes"]
    ops = [o for o in ops if o["motivo_saida"].startswith("TREND")]
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in _1H.items()}
    linhas, total = [], len(ops)
    for o in ops:
        s, t = o["ativo"], ms(o["saida"][:13] + ":00") - H
        i = idx[s].get(t)
        if i is None or i + 25 >= len(_1H[s]):                                  # CSV termina antes: não dá para rotular
            continue
        w = _1H[s][max(0, i - 199):i + 1]                                       # janela de 200 h, como na 24-K
        hi, lo, cl = [c.high for c in w], [c.low for c in w], [c.close for c in w]
        a = atr(hi, lo, cl)
        x = {"adx": adx(hi, lo, cl), "eficiencia_40": V2.eficiencia(cl, 40), "separacao_atr": (sma(cl, 30) - sma(cl, 10)) / a,
             "atr_pct": a / cl[-1] * 100, "retorno_24h_antes": cl[-1] / cl[-25] - 1,
             "distancia_minima_20h_atr": (cl[-1] - min(lo[-21:-1])) / a, "volume_rel_20": w[-1].volume / sma([c.volume for c in w[:-1]], 20),
             "resultado_da_operacao": o["resultado_liquido"]}
        depois = _1H[s][i + 25].open / _1H[s][i + 1].open - 1
        linhas.append({"x": x, "boa": depois < 0, "depois": depois,
                       "sinais": {n: decisor(v)(w if v is None else _1H[s][max(0, i - 299):i + 1]) for n, v in finais.items()}})
    boas, ruins = [z for z in linhas if z["boa"]], [z for z in linhas if not z["boa"]]
    variaveis = {}
    for k in linhas[0]["x"]:
        if k == "resultado_da_operacao":
            continue
        a, b = [z["x"][k] for z in boas], [z["x"][k] for z in ruins]
        variaveis[k] = {"mediana_boas": round(statistics.median(a), 5), "mediana_ruins": round(statistics.median(b), 5), "auc": _auc(a, b)}
    versoes = {}
    for n in finais:
        vende = [z for z in linhas if z["sinais"][n] == "SELL"]
        adia = [z for z in linhas if z["sinais"][n] != "SELL"]
        versoes[n] = {"confirma_venda": len(vende), "confirma_nas_boas": sum(z["boa"] for z in vende),
                      "adiaria": len(adia), "adiaria_nas_boas": sum(z["boa"] for z in adia),
                      "retorno_medio_24h_depois_se_confirma": round(statistics.mean(z["depois"] for z in vende), 5) if vende else None,
                      "retorno_medio_24h_depois_se_adia": round(statistics.mean(z["depois"] for z in adia), 5) if adia else None}
    return {"n_saidas": total, "analisadas": len(linhas), "sem_dados_no_csv": total - len(linhas),
            "liquido_usdt_das_saidas": round(sum(o["resultado_liquido"] for o in ops), 2),
            "boa_saida": "preço 24 h depois abaixo do preço de execução (rótulo, não regra)", "boas": len(boas), "ruins": len(ruins),
            "retorno_medio_24h_depois": round(statistics.mean(z["depois"] for z in linhas), 5), "variaveis": variaveis, "por_versao": versoes}


def main(diarios: str, horas: str, so_dev: bool):
    carregar(diarios, horas)
    with ProcessPoolExecutor(max_workers=4, initializer=carregar, initargs=(diarios, horas)) as pool:
        melhores, final, todas = selecionar(pool)
    v1_dev = {"cenarios": cenarios(None, "desenvolvimento"), "financeiro": financeiro(None, 0, CORTE)}
    print(json.dumps({"v1": _compacto({"hipotese": "v1", "params": {}, **v1_dev}), "grade": [_compacto(x) for x in todas],
                      "melhores": {h: x["params"] for h, x in melhores.items()}, "final": [final["hipotese"], final["params"]]}, ensure_ascii=False))
    if so_dev:
        return
    if (final["hipotese"], final["params"]) != V2.ESCOLHIDA:
        raise SystemExit(f"trend_v2.ESCOLHIDA {V2.ESCOLHIDA} difere da seleção {final['hipotese']} {final['params']}")
    finais = {"V1": None, **{h: (h, x["params"]) for h, x in melhores.items()}}
    bib = M.biblioteca(_DIA, "validacao")
    avaliacao = {n: {"cenarios": cenarios(v, "validacao", bib), "financeiro": financeiro(v, CORTE, FIM)} for n, v in finais.items()}
    base = avaliacao["V1"]["financeiro"]
    criterios = {}
    for n in melhores:
        c, f = avaliacao[n]["cenarios"], avaliacao[n]["financeiro"]
        criterios[n] = {"direcao_>=80%": c["direcao_em_tendencia"]["taxa"] >= 0.80,
                        "abstencao_>=50%": c["abstencao_em_lateral"]["taxa"] >= 0.50,
                        "melhorou_vs_v1_nos_dois": all(f[s]["liquido"] > base[s]["liquido"] for s in ATIVOS),
                        "vantagem_demonstrada": all(f[s]["liquido"] > 0 and f[s]["ic95_media"][0] > 0 for s in ATIVOS)}
    out = {"aviso": "exploratório: histórico já examinado por fases anteriores; não prova rentabilidade",
           "periodos": {"desenvolvimento_1h": "início dos dados a 28/02/2025", "avaliacao_1h": "01/03/2025 a 12/12/2026",
                        "cenarios": "24-V: desenvolvimento antes de 2024; validação desde 2024"},
           "ultima_vela_1h_utc": {s: datetime.fromtimestamp(v[-1].open_time / 1000, timezone.utc).isoformat()[:16] for s, v in _1H.items()},
           "custo_por_lado": C.CUSTO_POR_LADO, "versao_final": {"hipotese": V2.ESCOLHIDA[0], "params": V2.ESCOLHIDA[1]},
           "configuracoes_testadas": len(todas), "desenvolvimento": {"grade": [_compacto(x) for x in todas], "v1": v1_dev},
           "referencias": {"caixa": 0.0, "comprar_e_manter": "campo comprar_e_manter de cada bloco financeiro"}, "avaliacao": avaliacao, "criterios": criterios,
           "sem_custo_diagnostico": {n: {s: round(r["liquido"], 4) for s, r in financeiro(v, CORTE, FIM, 0.0).items()} for n, v in finais.items()},
           "saidas_trend_24k": saidas_trend(finais)}
    (AQUI / "RESULTADO_TREND.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: out[k] for k in ("avaliacao", "criterios", "sem_custo_diagnostico", "saidas_trend_24k")}, ensure_ascii=False))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(a[0], a[1], "--so-desenvolvimento" in sys.argv)
