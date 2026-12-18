"""Missão 3 (24-R): falsos positivos/negativos dos detectores com candles REAIS da Binance anteriores ao período reservado.
Verdade de referência = verificações independentes e simples sobre os dados brutos (não usa os detectores avaliados).
Uso: PALACIO_DADOS_REAIS=<pasta> validar_detectores_reais.py [saida.json]"""
import collections
import json
import math
import random
import sys
import warnings
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ), str(Path(__file__).parent)]
from dados_reais import H, ler  # noqa: E402
from palacio.aprimoramento import agentes_q as Q  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.homologacao import cenarios as C  # noqa: E402
from palacio.homologacao import matriz as M  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402
from palacio.resiliencia import contratos as CT  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "SOLUSDT", "XRPUSDT")
N, PASSO = 150, 97
rnd = random.Random("24r-detectores")


def ctx_de(simb, janela):
    fim = datetime.fromtimestamp(janela[-1].open_time / 1000 + 3600 + 60, tz=timezone.utc)      # logo após o fechamento do último candle
    base = C.normal()
    q = {simb: base.quotes["BTCUSDT"].model_copy(update={"symbol": simb, "price": base.quotes["BTCUSDT"].price.__class__(str(round(janela[-1].close, 8))), "observed_at": fim})}
    return replace(base, symbol=simb, candles=list(janela), quotes=q, now=fim)


def verdade(janela):
    """Defeitos objetivos nos dados brutos, por verificação independente."""
    d = set()
    t = [c.open_time for c in janela]
    if any(b - a != H for a, b in zip(t, t[1:])):
        d.add("lacuna")
    if any(not all(math.isfinite(v) and v > 0 for v in (c.open, c.high, c.low, c.close)) for c in janela):
        d.add("preco_invalido")
    if any(c.high < c.low for c in janela):
        d.add("high_menor_low")
    if janela[-1].volume == 0:
        d.add("ultimo_sem_volume")
    if sum(1 for c in janela[-50:] if c.volume == 0) >= 25:
        d.add("mercado_parado")
    return d


def detectores(ctx):
    v3 = CT.sentinel_blindado(ctx)
    v4 = Q.sentinel_q(ctx)
    v1 = A.sentinel(ctx)
    return {"v1": bool(v1.objections), "v3": bool(v3.objections), "v4": bool(v4.objections), "v4_problemas": Q.validar_candles_q(ctx), "v3_obj": list(v3.objections)}


def main(saida=None):
    series = {s: ler(s) for s in ATIVOS}
    res: dict = {"candles_lidos": {s: len(v) for s, v in series.items()}, "ultimo_candle_lido": {s: datetime.fromtimestamp(v[-1].open_time / 1000, tz=timezone.utc).isoformat() for s, v in series.items()}}
    # ---------------- A) varredura de janelas reais
    cont = collections.Counter()
    causas_fp, causas_flag = collections.Counter(), collections.Counter()
    exemplos_fp = []
    total = 0
    for s, v in series.items():
        for i in range(N, len(v), PASSO):
            j = v[i - N:i]
            ctx = ctx_de(s, j)
            real = verdade(j)
            det = detectores(ctx)
            total += 1
            for ver in ("v1", "v3", "v4"):
                flag = det[ver]
                cont[(ver, "TP" if real and flag else "FP" if (not real) and flag else "FN" if real and not flag else "TN")] += 1
            if det["v4"] and not real:
                for p in det["v4_problemas"] or det["v3_obj"]:
                    causas_fp[p[:70]] += 1
                if len(exemplos_fp) < 8:
                    exemplos_fp.append({"ativo": s, "fim": datetime.fromtimestamp(j[-1].open_time / 1000, tz=timezone.utc).isoformat(), "motivos": (det["v4_problemas"] or det["v3_obj"])[:3]})
            for p in det["v4_problemas"]:
                causas_flag[p[:60]] += 1
    res["janelas"] = total
    res["matriz_confusao"] = {ver: {k: cont[(ver, k)] for k in ("TP", "FP", "FN", "TN")} for ver in ("v1", "v3", "v4")}
    for ver, m in res["matriz_confusao"].items():
        lim = m["FP"] + m["TN"]
        m["taxa_falso_positivo"] = round(m["FP"] / lim, 5) if lim else None
        lim = m["TP"] + m["FN"]
        m["taxa_falso_negativo"] = round(m["FN"] / lim, 5) if lim else None
    res["causas_flag_v4"] = dict(causas_flag.most_common(10))
    res["causas_falso_positivo_v4"] = dict(causas_fp.most_common(10))
    res["exemplos_falso_positivo_v4"] = exemplos_fp
    # ---------------- B) maiores movimentos reais de 1 h: precisam passar
    mov = []
    for s, v in series.items():
        for i in range(1, len(v)):
            if v[i - 1].close > 0:
                mov.append((abs(v[i].close / v[i - 1].close - 1), s, i))
    mov.sort(reverse=True)
    top, bloqueios = mov[:40], []
    for r, s, i in top:
        for k in (0, 3, 20):
            fim = i + 1 + k
            if fim < N or fim > len(series[s]):
                continue
            j = series[s][fim - N:fim]
            if verdade(j):
                continue                                         # janela com defeito de dado real: fora deste teste
            ctx = ctx_de(s, j)
            if Q.validar_candles_q(ctx) or CT.sentinel_blindado(ctx).objections and not Q.sentinel_q(ctx).objections:
                bloqueios.append({"ativo": s, "movimento_pct": round(r * 100, 1), "defasagem_h": k, "problemas": Q.validar_candles_q(ctx)})
    res["extremos"] = {"testados": len(top) * 3, "maior_movimento_pct": round(top[0][0] * 100, 1), "bloqueados_indevidamente_v4": bloqueios}
    # ---------------- C) falsos negativos por injeção em janelas reais limpas
    limpas = []
    for s, v in series.items():
        for i in range(N + 5000, len(v), 509):
            j = v[i - N:i]
            if not verdade(j):
                limpas.append((s, j))
    rnd.shuffle(limpas)
    limpas = limpas[:300]
    from palacio.homologacao.cenarios_q import POR_NOME_Q as PQ
    from palacio.aprimoramento import corruptor as TF
    tipos = ["nan", "inf", "negativo", "zero", "high_low", "duplicado", "ordem", "volume_negativo", "spike_alto", "spike_baixo", "lacuna", "futuro"]
    inj = {}
    for t in tipos:
        det = {"v1": 0, "v3": 0, "v4": 0}
        for s, j in limpas:
            ruim = TF.corromper(t, j, rnd)
            ctx = ctx_de(s, ruim) if t != "futuro" else replace(ctx_de(s, j), candles=ruim)
            for ver, f in (("v1", A.sentinel), ("v3", CT.sentinel_blindado), ("v4", Q.sentinel_q)):
                try:
                    det[ver] += bool(f(ctx).objections)
                except Exception:  # noqa: BLE001
                    det[ver] += 1                               # exceção do próprio vigia = bloqueio (fail-closed)
        inj[t] = {k: round(v / len(limpas), 3) for k, v in det.items()}
    res["injecao_em_dados_reais"] = {"janelas_limpas_usadas": len(limpas), "taxa_de_deteccao_por_tipo": inj}
    # ---------------- D) agentes: v4 == v1 em dado real limpo
    amostra = [(s, v[i - N:i]) for s, v in series.items() for i in range(N + 2000, len(v), 6007)]
    amostra = [(s, j) for s, j in amostra if not verdade(j)][:120]
    f4 = M.funcoes_v4()
    difs, bloq = collections.Counter(), collections.Counter()
    for s, j in amostra:
        ctx = ctx_de(s, j)
        for a in ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL"):
            r1, r4 = M.FUNCOES_V1[a](ctx), f4[a](ctx)
            if r4.status != "ok" and r1.status == "ok":
                bloq[a] += 1
            elif (r1.status, str(r1.signal), r1.summary) != (r4.status, str(r4.signal), r4.summary):
                difs[a] += 1
    res["equivalencia_agentes"] = {"janelas": len(amostra), "agentes_por_janela": 9, "recusas_indevidas_v4": dict(bloq), "saidas_diferentes_da_v1": dict(difs)}
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
