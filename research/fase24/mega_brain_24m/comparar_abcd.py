"""Fase 24-M: comparação A / C / D e ablação por agente, com os MESMOS dados, período, custos e motor de risco.

    python comparar_abcd.py PASTA_DADOS_1H SAIDA.json

- Confere os hashes do pré-registro (preregistro.py) e da regra do conselho antes de rodar.
- Lê só velas até 15/12/2026 23:00 (holdout preservado).
- A = núcleo de 6 módulos (deve reproduzir a 24-J: 429 operações, −743,51 USDT). Se não reproduzir, a execução é
  marcada como INVÁLIDA e nenhuma conclusão é tirada.
- C = A + conselho Mega Brain (só apoia ou se abstém de entradas de A). A memória experimental registra cada
  deliberação e só conhece o resultado depois do horizonte (24 h).
- Ablação: o agente removido devolve um relatório neutro (sem objeção, sem sinal), o resto fica igual.
- D = referências: caixa, comprar e manter 50/50, TREND puro, entradas aleatórias com as durações de A.
"""
from __future__ import annotations

import contextlib
import csv
import json
import statistics as st
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from palacio.data.binance import Candle  # noqa: E402
from palacio.mega_brain import conselho as C  # noqa: E402
from palacio.mega_brain import pesquisa as P  # noqa: E402
from palacio.mega_brain.memoria import MemoriaExperimental  # noqa: E402
from palacio.nucleo import Nucleo  # noqa: E402
from palacio.nucleo import oportunidade as OP  # noqa: E402
from palacio.orchestrator import analysts as AN  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.quant.indicators import atr  # noqa: E402
from palacio.risk.engine import RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Action, Quote  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402
from preregistro import CRITERIOS  # noqa: E402

H = 3_600_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
JANELA = 200
HASH_CRITERIOS = "b9e72087193f95c1ea50c56c9f358d8c8eaccbe3fac32d90fd46bf462f6e5972"
HASH_REGRA = "d24efe73aca9f17a34935fdc34161bd0f4740b883c47b86cd314128674f9393e"
HOLDOUT_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
REFERENCIA_24J = {"operacoes": 429, "resultado": -743.51}


def ler(pasta: Path) -> dict[str, list[Candle]]:
    out = {}
    for s in ATIVOS:
        out[s] = [Candle(open_time=int(r[0]), open=float(r[1]), high=float(r[2]), low=float(r[3]),
                         close=float(r[4]), volume=float(r[5]))
                  for r in csv.reader((pasta / f"{s}_1h.csv").open()) if int(r[0]) < HOLDOUT_MS]
    return out


def _cotacao(s, janela, agora) -> Quote:
    closes = [c.close for c in janela]
    tr = atr([c.high for c in janela], [c.low for c in janela], closes)
    vol = Decimal(str(round(tr / closes[-1] * 100, 4))) if tr is not None else None
    return Quote(symbol=s, price=Decimal(str(round(closes[-1], 2))), volatility_pct=vol, observed_at=agora,
                 source="binance_publico_historico")


def _neutro(nome):
    def f(ctx):
        return AN.report(ctx, nome, f"{nome} removido (ablação)")
    return f


def _sem_objecao(fn):
    def f(ctx):
        r = fn(ctx)
        return r.model_copy(update={"objections": ()})
    return f


@contextlib.contextmanager
def remendo(obj, nome, valor):
    antigo = getattr(obj, nome)
    setattr(obj, nome, valor)
    try:
        yield
    finally:
        setattr(obj, nome, antigo)


def rodar_variante(dados, horas, idx, filtro_conselho=False) -> dict:
    engine = RiskEngine(load_limits(RAIZ / "config" / "risk_limits.yaml"))
    store = Store()
    broker = SimulatedBroker(engine, Decimal("10000"), store=store)
    nucleo = Nucleo(broker, store)
    memoria = MemoriaExperimental() if filtro_conselho else None
    pendentes: list[tuple[float, str, str]] = []
    atas = {"APOIAR": 0, "ABSTER": 0, "consenso_artificial": 0, "contradicoes": 0, "erro_conhecido": 0,
            "segundos": 0.0}
    original = OP.identificar
    ctx_atual = {}

    def identificar(store_, ctx, mercado):
        o = original(store_, ctx, mercado)
        if not filtro_conselho or o.acao is not Action.BUY:
            return o
        t0 = time.perf_counter()
        ata = C.deliberar(ctx, memoria)
        atas["segundos"] += time.perf_counter() - t0
        atas[ata.conclusao] += 1
        atas["consenso_artificial"] += ata.consenso_artificial
        atas["contradicoes"] += bool(ata.contradicoes)
        atas["erro_conhecido"] += any(c.startswith("memoria:") for c in ata.contra)
        pid = f"{ctx.symbol}:{ctx.candles[-1].open_time}"
        memoria.prever(pid, ctx.now, "MEGA_BRAIN", ctx.symbol, ata.assinatura, 1,
                       round(len(ata.a_favor) / max(1, len(ata.a_favor) + len(ata.contra) + 1), 3),
                       C.REGRA["horizonte_h"], float(ctx.candles[-1].close), evidencias=ata.a_favor + ata.contra)
        pendentes.append((ctx.now.timestamp() + C.REGRA["horizonte_h"] * 3600, pid, ctx.symbol))
        if ata.conclusao == "APOIAR":
            return o
        return OP.Oportunidade(Action.WAIT, "Mega Brain absteve-se: " + "; ".join(ata.contra or ata.ausentes)[:200],
                               o.episodio, o.nova, False)

    curva, inicio = [], time.perf_counter()
    with remendo(OP, "identificar", identificar):
        for n, t in enumerate(horas):
            agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
            janelas = {s: dados[s][max(0, idx[s][t] - JANELA + 1):idx[s][t] + 1] for s in ATIVOS}
            quotes = {s: _cotacao(s, janelas[s], agora) for s in ATIVOS}
            if memoria is not None:
                while pendentes and pendentes[0][0] <= agora.timestamp():
                    _, pid, s = pendentes.pop(0)
                    memoria.resolver(pid, agora, float(janelas[s][-1].close))
            broker.protect(quotes, agora)
            for s in ATIVOS:
                ctx = Context(symbol=s, interval="1h", candles=janelas[s], quotes=quotes,
                              source="binance_rest_historico", now=agora, portfolio=broker.portfolio,
                              limits=broker._engine.limits)
                ctx_atual["ctx"] = ctx
                nucleo.run(ctx)
            if n % 24 == 23 or n == len(horas) - 1:
                curva.append(float(broker.mark(quotes, agora)))
    fills = broker.fills
    abertos, ops = {}, []
    for f in fills:
        if f.side == "BUY":
            abertos[f.symbol] = f
        elif f.symbol in abertos:
            b = abertos.pop(f.symbol)
            dur = max(1, round((datetime.fromisoformat(f.created_at) - datetime.fromisoformat(b.created_at))
                               .total_seconds() / 3600)) if f.created_at and b.created_at else 1
            ops.append({"ativo": f.symbol, "liquido": float(f.realized_pnl or 0), "duracao_h": dur,
                        "origem_saida": f.origin, "entrada": b.created_at, "saida": f.created_at})
    pico, dd = curva[0], 0.0
    for v in curva:
        pico = max(pico, v); dd = min(dd, v / pico - 1)
    liq = [o["liquido"] for o in ops]
    out = {"operacoes": len(ops), "resultado_liquido": round(sum(liq), 2),
           "taxas": round(sum(float(f.fee) for f in fills), 2),
           "retorno_pct": round((curva[-1] / 10000 - 1) * 100, 2), "queda_max_pct": round(dd * 100, 2),
           "expectativa": P.media_ic_blocos(liq) if len(liq) > 3 else None, "curva_diaria": curva,
           "duracoes": [(o["ativo"], o["duracao_h"]) for o in ops], "ops": ops, "segundos": round(time.perf_counter() - inicio, 1)}
    if memoria is not None:
        out["conselho"] = {**atas, "segundos": round(atas["segundos"], 1),
                           "calibracao": memoria.calibracao(datetime(2026, 12, 16, tzinfo=timezone.utc), "MEGA_BRAIN"),
                           "memoria_integra": memoria.cadeia_integra()}
    return out


def retornos(curva):
    return [b / a - 1 for a, b in zip(curva, curva[1:])]


def main(pasta: Path, saida: Path):
    if P.impressao_preregistro(CRITERIOS) != HASH_CRITERIOS or P.impressao_preregistro(C.REGRA) != HASH_REGRA:
        raise SystemExit("pré-registro alterado: execução recusada")
    dados = ler(pasta)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime.fromisoformat(CRITERIOS["periodo"][0]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.fromisoformat(CRITERIOS["periodo"][1]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    horas = [t for t in sorted(set(idx[ATIVOS[0]]) & set(idx[ATIVOS[1]])) if t0 <= t <= t1]
    res = {}
    print("A", file=sys.stderr, flush=True)
    res["A"] = rodar_variante(dados, horas, idx)
    valida = (res["A"]["operacoes"] == REFERENCIA_24J["operacoes"]
              and abs(res["A"]["resultado_liquido"] - REFERENCIA_24J["resultado"]) < 0.01)
    print("C", file=sys.stderr, flush=True)
    res["C"] = rodar_variante(dados, horas, idx, filtro_conselho=True)
    ablacoes = {"sem_VOLUME": [(AN, "volume", _neutro("VOLUME"))],
                "sem_objecao_SMA100": [(AN, "trend", _sem_objecao(AN.trend))],
                "sem_SENTINEL": [(AN, "sentinel", _neutro("SENTINEL"))],
                "sem_TREND": [(AN, "trend", _neutro("TREND"))],
                "D_trend_puro": [(AN, "volume", _neutro("VOLUME")), (AN, "trend", _sem_objecao(AN.trend))]}
    for nome, remendos in ablacoes.items():
        print(nome, file=sys.stderr, flush=True)
        with contextlib.ExitStack() as pilha:
            for obj, attr, val in remendos:
                pilha.enter_context(remendo(obj, attr, val))
            res[nome] = rodar_variante(dados, horas, idx)
    # referências sem simulação de ordens
    fech = {s: [c.close for c in dados[s] if t0 <= c.open_time <= t1] for s in ATIVOS}
    bh = 0.5 * (fech["BTCUSDT"][-1] / fech["BTCUSDT"][0]) + 0.5 * (fech["ETHUSDT"][-1] / fech["ETHUSDT"][0])
    custo_ida_volta = (0.10 + 0.05) * 2
    aleat = P.entradas_aleatorias(fech, res["A"]["duracoes"], custo_ida_volta)
    referencias = {"caixa_retorno_pct": 0.0, "comprar_e_manter_50_50_retorno_pct": round((bh - 1) * 100, 2),
                   "entradas_aleatorias_por_operacao_pct": aleat,
                   "nota": "entradas aleatórias em % do valor da posição (não do patrimônio), com o mesmo custo"}
    ra = retornos(res["A"]["curva_diaria"])
    testes = {}
    for nome in ["C", *ablacoes]:
        rb = retornos(res[nome]["curva_diaria"])
        testes[nome] = P.teste_permutacao_pareado(rb, ra)
    holm = P.holm({k: v["p"] for k, v in testes.items()})
    criterio_c = {"resultado_maior": res["C"]["resultado_liquido"] > res["A"]["resultado_liquido"],
                  "p_holm_menor_0_05": holm["C"] < 0.05,
                  "queda_nao_pior": res["C"]["queda_max_pct"] >= res["A"]["queda_max_pct"]}
    out = {"preregistro": {"criterios": HASH_CRITERIOS, "regra_conselho": HASH_REGRA},
           "horas": len(horas), "periodo": CRITERIOS["periodo"], "execucao_valida_A_reproduz_24J": valida,
           "variantes": {k: {x: y for x, y in v.items() if x not in ("curva_diaria", "duracoes")} for k, v in res.items()},
           "referencias": referencias, "testes_pareados_contra_A": testes, "p_holm": holm,
           "C_supera_A": {**criterio_c, "conclusao": all(criterio_c.values())}}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "variantes"}, ensure_ascii=False, indent=1, default=str))
    for k, v in out["variantes"].items():
        print(k, {x: v[x] for x in ("operacoes", "resultado_liquido", "retorno_pct", "queda_max_pct", "segundos")})


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
