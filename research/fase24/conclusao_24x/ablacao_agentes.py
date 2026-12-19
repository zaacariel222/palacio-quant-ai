"""24-X, missão 5: ablação dos 24 agentes com o código real, sem rede e sem IA paga.

    python ablacao_agentes.py PASTA_DADOS [--processos 4]

"Retirar um agente" = o relatório dele vira "sem_dados" (gancho único em Pipeline._tracked, por onde os 24 passam).

Cenários:
  regras_24j   pipeline do HEAD, modo de regras, sem IA (NÃO é a produção).
  producao     pipeline do commit da produção (82f58e3) com um MAGNUS FALSO que sempre pede BUY. É um teste
               estrutural (que travas de código existem), não o comportamento da IA real.
  longo        pipeline do HEAD, modo de regras, período longo, só para quem mudou alguma decisão (mede resultado).
  falhas       falhas injetadas (lacuna, queda de patrimônio), com e sem o agente de proteção.

Fontes externas (notícias, sentimento, on-chain, macro, livro) são SINTÉTICAS: não há histórico delas. Velas de 1 h
reais, todas anteriores a 2026-12-16; janela causal de 300 velas fechadas, como na produção.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess
import sys
import types
from concurrent.futures import Future, ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.agents.registry import load_agents  # noqa: E402
from palacio.ai.gateway import Gateway  # noqa: E402
from palacio.ai.providers import PROVIDERS, Provider  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402
from palacio.orchestrator import pipeline as P_HEAD  # noqa: E402
from palacio.quant.indicators import atr  # noqa: E402
from palacio.risk.engine import Portfolio, RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Action, AgentReport, Quote  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402

H, JANELA, ATIVOS = 3_600_000, 300, ("BTCUSDT", "ETHUSDT")
COMMIT_PRODUCAO = "82f58e3"
LIMITE = datetime(2026, 12, 16, tzinfo=timezone.utc)
DESDE = 1_735_689_600_000  # 2025-01-01: basta para a janela de 300 velas antes do período longo
SO_MERCADO = ("atlas", "leviathan", "macro", "vision", "trend", "volume", "flow", "levels", "einstein", "chronos",
              "multiverse", "neural", "sentinel")
CURTO, LONGO = ("2026-10-12", "2026-12-12"), ("2025-03-01", "2026-12-12")
CACHE: dict = {}
DADOS: dict = {}


def ler(pasta: Path) -> dict:
    out = {}
    for s in ATIVOS:
        with (pasta / f"{s}_1h.csv").open() as f:
            out[s] = [Candle(open_time=int(r["t"]), open=float(r["o"]), high=float(r["h"]), low=float(r["l"]),
                             close=float(r["c"]), volume=float(r["v"])) for r in csv.DictReader(f)
                      if DESDE <= int(r["t"]) < LIMITE.timestamp() * 1000]
    return out


def _cache(fn):
    def w(ctx):
        k = (fn.__name__, ctx.symbol, ctx.candles[-1].open_time, len(ctx.candles))
        if k not in CACHE:
            CACHE[k] = fn(ctx)
        return CACHE[k]
    w.__name__ = fn.__name__
    return w


ANALISTAS = tuple(_cache(f) if f.__name__ in SO_MERCADO else f for f in A.ANALYSTS)


def modulo_producao():
    fonte = subprocess.run(["git", "show", f"{COMMIT_PRODUCAO}:src/palacio/orchestrator/pipeline.py"], cwd=RAIZ,
                           capture_output=True, check=True).stdout.decode("utf-8")
    m = types.ModuleType("pipeline_producao")
    exec(compile(fonte, "pipeline_producao", "exec"), m.__dict__)
    return m


class MagnusFalso:
    """Gateway falso: todo agente de IA "conectado"; MAGNUS pede BUY, os demais não dizem nada."""
    def connected(self, _): return True
    def why_disconnected(self, _): return ""
    def model_for(self, _): return "falso"
    def usage(self): return {"cost_usd": 0.0}

    def ask(self, name, *_):
        return types.SimpleNamespace(summary="resposta falsa", signal=Action.BUY if name == "MAGNUS" else Action.WAIT,
                                     objections=[], uncertainties=[], _model="falso")


class Sincrono:
    """No lugar do ThreadPoolExecutor do pipeline: mesmos resultados, sem o custo de criar threads a cada ciclo."""
    def __init__(self, *a, **k): pass

    def submit(self, fn, *a):
        f = Future()
        f.set_result(fn(*a))
        return f

    def shutdown(self, *a, **k): pass


def montar(cenario: str, retirado: str | None, pular: tuple = ()):
    cfg = RAIZ / "config"
    store = Store()
    # Atas e memórias só alimentam o prompt e a interface; guardá-las em RAM (31 mil reuniões) esgota a memória.
    log = store.log
    store.log = lambda tipo, dados: "" if tipo == "meeting" else log(tipo, dados)
    store.remember = lambda *a: None
    broker = SimulatedBroker(RiskEngine(load_limits(cfg / "risk_limits.yaml")), Decimal("10000"), store=store)
    mod = modulo_producao() if cenario == "producao" else P_HEAD
    mod.ANALYSTS, mod.ThreadPoolExecutor = ANALISTAS, Sincrono
    if cenario == "producao":
        p = mod.Pipeline(load_agents(cfg), MagnusFalso(), broker, store, por_evento=True, saida_por_regra=True,
                         ia_so_oportunidade=True)
    else:
        def proibido(*_):
            raise RuntimeError("rede proibida")
        sem_ia = {n: Provider(n, {}, proibido) for n in PROVIDERS}
        p = mod.Pipeline(load_agents(cfg), Gateway(cfg / "models.yaml", store, sem_ia, max_daily_usd=0.0), broker,
                         store, rules_fallback=True)
    original = p._tracked

    def tracked(name, ctx, cycle, work):
        if name == retirado or name in pular:
            work = lambda: A.missing(ctx, name, "ablação")  # noqa: E731
        elif retirado == f"{name}_SEM_OBJECAO":
            trabalho = work
            work = lambda: trabalho().model_copy(update={"objections": ()})  # noqa: E731
        return original(name, ctx, cycle, work)

    p._tracked = tracked
    # Só interface e texto de prompt (não entram em nenhuma regra de decisão): desligados para caber no tempo.
    p.office = types.SimpleNamespace(**{n: lambda *a, **k: None for n in
                                        ("emit", "meeting_started", "meeting_finished", "agent_started",
                                         "agent_analyzing", "agent_finished")})
    p._aprendizado = lambda *a: {}
    return p, broker, store


def cotacao(s, janela, agora) -> Quote:
    c = [x.close for x in janela]
    tr = atr([x.high for x in janela], [x.low for x in janela], c)
    return Quote(symbol=s, price=Decimal(str(round(c[-1], 2))), observed_at=agora, source="historico",
                 volatility_pct=Decimal(str(round(tr / c[-1] * 100, 4))) if tr is not None else None)


def contexto(s, janela, quotes, agora, carteira, limites):
    preco = janela[-1].close
    fonte = "sintetico"
    return A.Context(
        symbol=s, interval="1h", candles=janela, quotes=quotes, source="binance_rest_historico", now=agora,
        portfolio=carteira, limits=limites,
        news=[{"category": "geral", "source": fonte, "title": "manchete sintética", "url": fonte}],
        social=[{"indicator": "Fear & Greed", "value": 7, "classification": "medo extremo", "source": fonte}],
        book={"bids": [[preco * 0.9999, 2.0]], "asks": [[preco * 1.0001, 1.0]]},
        onchain={"source": fonte, "transactions_24h": 1, "btc_sent_24h": 1.0},
        macro={"source": fonte, "cpi_yoy_pct": 3.0, "cpi_month": "sintético"})


def horas_de(periodo):
    ini, fim = (int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp() * 1000) for x in periodo)
    comuns = set(c.open_time for c in DADOS[ATIVOS[0]]) & set(c.open_time for c in DADOS[ATIVOS[1]])
    return sorted(t for t in comuns if ini <= t < fim)


def rodar(tarefa) -> dict:
    cenario, retirado, periodo, pular = tarefa
    p, broker, _ = montar("producao" if cenario == "producao" else "regras", retirado, pular)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in DADOS.items()}
    acoes, erros, preenchidas, eq = [], 0, 0, 10000.0
    for t in horas_de(periodo):
        agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
        jan = {s: DADOS[s][max(0, idx[s][t] - JANELA + 1):idx[s][t] + 1] for s in ATIVOS}
        quotes = {s: cotacao(s, jan[s], agora) for s in ATIVOS}
        broker.protect(quotes, agora)
        for s in ATIVOS:
            try:
                m = p.run(contexto(s, jan[s], quotes, agora, broker.portfolio, broker._engine.limits))
                acoes.append(f"{m['decision']['action']}{'+' if m['fill'] else ''}")
                preenchidas += bool(m["fill"])
            except Exception as exc:  # noqa: BLE001
                erros += 1
                acoes.append(f"erro:{type(exc).__name__}")
        eq = float(broker.mark(quotes, agora))
    return {"cenario": cenario, "retirado": retirado, "acoes": acoes, "erros": erros, "ordens": preenchidas,
            "compras": sum(f.side == "BUY" for f in broker.fills), "patrimonio": round(eq, 2),
            "retorno_pct": round((eq / 10000 - 1) * 100, 3)}


def _iniciar(pasta, cache):
    DADOS.update(ler(Path(pasta)))
    CACHE.update(cache)


def _calcular(lote):
    """Pré-calcula os analistas que só dependem das velas (iguais em todas as variantes)."""
    out = {}
    for s, t in lote:
        i = next(i for i, c in enumerate(DADOS[s]) if c.open_time == t)
        ctx = contexto(s, DADOS[s][max(0, i - JANELA + 1):i + 1], {}, datetime.fromtimestamp((t + H) / 1000, timezone.utc),
                       None, None)
        for f in A.ANALYSTS:
            if f.__name__ in SO_MERCADO:
                out[(f.__name__, s, t, len(ctx.candles))] = f(ctx)
    return out


def resumo(r, base):
    d = sum(a != b for a, b in zip(r["acoes"], base["acoes"]))
    return {"ciclos": len(r["acoes"]), "decisoes_diferentes": d, "erros": r["erros"], "compras": r["compras"],
            "retorno_pct": r["retorno_pct"], "delta_retorno_pp_ao_retirar": round(r["retorno_pct"] - base["retorno_pct"], 3)}


def falhas(n=60) -> dict:
    """Entradas candidatas com MAGNUS falso: o agente de proteção muda o que é EXECUTADO?"""
    horas = horas_de(LONGO)
    escolhidas = random.Random(0).sample(horas[JANELA:], n)
    idx = {c.open_time: i for i, c in enumerate(DADOS["BTCUSDT"])}
    out = {}
    for falha, agentes in (("nenhuma", ("SENTINEL",)), ("lacuna_nas_velas", ("SENTINEL", "ATLAS")),
                           ("queda_de_15pct_do_pico", ("GUARDIAN", "CAPITAL", "SHIELD"))):
        for retirado in (None, *agentes):
            compras = 0
            for t in escolhidas:
                p, broker, _ = montar("producao", retirado, pular=("MULTIVERSE", "NEURAL", "CHRONOS"))
                i = idx[t]
                jan = DADOS["BTCUSDT"][i - JANELA:i + 1]
                if falha == "lacuna_nas_velas":
                    jan = jan[:-10] + jan[-9:]
                agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
                quotes = {"BTCUSDT": cotacao("BTCUSDT", jan, agora)}
                carteira = broker.portfolio
                if falha == "queda_de_15pct_do_pico":
                    carteira.peak_equity = Decimal("11800")
                ctx = contexto("BTCUSDT", jan, quotes, agora, carteira, broker._engine.limits)
                # força a oportunidade: com posição vazia o portão de produção exige TREND BUY
                p._ultimo_trend = {}
                p.ia_so_oportunidade = False
                p.por_evento = False
                compras += bool(p.run(ctx)["fill"])
            out.setdefault(falha, {})["completo" if retirado is None else f"sem_{retirado}"] = compras
        out[falha]["casos"] = n
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dados")
    ap.add_argument("--processos", type=int, default=4)
    a = ap.parse_args()
    DADOS.update(ler(Path(a.dados)))
    nomes = [c.codename for c in sorted(load_agents(RAIZ / "config").values(), key=lambda c: c.number)]
    destino = AQUI / "RESULTADO_AGENTES.json"
    out = json.loads(destino.read_text("utf-8")) if destino.exists() else {}
    out.update({"periodo_curto": CURTO, "periodo_longo": LONGO, "commit_producao": COMMIT_PRODUCAO, "janela": JANELA})

    def gravar():
        destino.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    def em_paralelo(tarefas, cache):
        with ProcessPoolExecutor(a.processos, initializer=_iniciar, initargs=(a.dados, cache)) as ex:
            return list(ex.map(rodar, tarefas))

    if "regras_24j" not in out or "producao" not in out:
        pares = [(s, t) for s in ATIVOS for t in horas_de(CURTO)]
        cache = {}
        with ProcessPoolExecutor(a.processos, initializer=_iniciar, initargs=(a.dados, {})) as ex:
            for parte in ex.map(_calcular, [pares[i::a.processos * 4] for i in range(a.processos * 4)]):
                cache.update(parte)
        print("pré-cálculo pronto", len(cache), flush=True)
        for cenario, extras in (("regras", ["CHALLENGER_SEM_OBJECAO", "TREND_SEM_OBJECAO"]), ("producao", [])):
            res = em_paralelo([(cenario, x, CURTO, ()) for x in (None, *nomes, *extras)], cache)
            chave = "regras_24j" if cenario == "regras" else "producao"
            out[chave] = {"base": resumo(res[0], res[0]), "sem": {r["retirado"]: resumo(r, res[0]) for r in res[1:]}}
            gravar()
            print(chave, "pronto", {k: v["decisoes_diferentes"] for k, v in out[chave]["sem"].items()
                                    if v["decisoes_diferentes"]}, flush=True)
    # período longo: só quem muda o resultado por caminho próprio. CHALLENGER e MAGNUS retirados = nunca comprar
    # (mesmo efeito de retirar o TREND quanto a entradas); os 3 cálculos caros não mudaram decisão e ficam fora.
    caros = ("MULTIVERSE", "NEURAL", "CHRONOS")
    res = em_paralelo([("longo", x, LONGO, caros) for x in (None, "TREND", "VOLUME", "TREND_SEM_OBJECAO")], {})
    out["longo"] = {"base": resumo(res[0], res[0]), "sem": {r["retirado"]: resumo(r, res[0]) for r in res[1:]}}
    gravar()
    print("longo pronto", flush=True)
    out["falhas"] = falhas()
    gravar()
    print(json.dumps({"longo": out["longo"], "falhas": out["falhas"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
