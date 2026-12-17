"""Fase 24-J: arquitetura atual (24 agentes) x núcleo de 6 módulos, com EXATAMENTE os mesmos dados e condições.

    python comparar.py baixar PASTA_DADOS              # candles públicos de 1h (BTC, ETH), sem credenciais
    python comparar.py rodar PASTA_DADOS SAIDA.json [INICIO FIM]

Condições idênticas nos dois lados: mesmos candles, mesma cotação (fechamento), mesmo relógio, mesma corretora
simulada (taxa 0,10% + deslizamento 0,05%), mesmo motor de risco e limites (config/risk_limits.yaml), mesmas
proteções automáticas (stop, alvo), caixa inicial de 10.000 USDT, BTC e ETH na mesma carteira.

A atual roda sem IA, no modo de regras (o único reproduzível sem gastar): é o mesmo caminho determinístico que a IA
nunca contrariou nas reuniões medidas. O custo da IA de cada arquitetura é estimado pelas oportunidades que ela
avaliaria, com o custo MEDIDO por reunião do conselho (US$ 0,0375) e por chamada Haiku (US$ 0,00063).
Dados só até 15/12/2026 (antes do teste oficial).
"""
from __future__ import annotations

import csv
import json
import math
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.agents.registry import load_agents  # noqa: E402
from palacio.ai.gateway import Gateway  # noqa: E402
from palacio.ai.providers import PROVIDERS, Provider  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.nucleo import Nucleo  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.orchestrator.pipeline import Pipeline  # noqa: E402
from palacio.quant.indicators import atr  # noqa: E402
from palacio.risk.engine import RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Quote  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402

H = 3_600_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
JANELA = 200
CONSELHO_USD, HAIKU_USD = 0.0375, 0.00063        # medidos na 24-I (custo por reunião do conselho; por chamada Haiku)
LIMITE_DADOS = datetime(2026, 12, 16, tzinfo=timezone.utc)


def baixar(pasta: Path, desde="2025-01-01"):
    pasta.mkdir(parents=True, exist_ok=True)
    fim = int(LIMITE_DADOS.timestamp() * 1000) - H
    for s in ATIVOS:
        t, linhas = int(datetime.fromisoformat(desde).replace(tzinfo=timezone.utc).timestamp() * 1000), []
        while t <= fim:
            url = f"https://api.binance.com/api/v3/klines?symbol={s}&interval=1h&startTime={t}&endTime={fim}&limit=1000"
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pesquisa"}), timeout=30) as r:
                lote = json.loads(r.read())
            if not lote:
                break
            linhas += [[k[0], k[1], k[2], k[3], k[4], k[5]] for k in lote]
            t = lote[-1][0] + H
            time.sleep(0.2)
        with (pasta / f"{s}_1h.csv").open("w", newline="") as f:
            csv.writer(f).writerows(linhas)
        print(s, len(linhas))


def ler(pasta: Path) -> dict[str, list[Candle]]:
    out = {}
    for s in ATIVOS:
        out[s] = [Candle(open_time=int(r[0]), open=float(r[1]), high=float(r[2]), low=float(r[3]), close=float(r[4]),
                         volume=float(r[5])) for r in csv.reader((pasta / f"{s}_1h.csv").open())]
    return out


def _cotacao(s, janela, agora) -> Quote:
    closes = [c.close for c in janela]
    tr = atr([c.high for c in janela], [c.low for c in janela], closes)
    vol = Decimal(str(round(tr / closes[-1] * 100, 4))) if tr is not None else None
    return Quote(symbol=s, price=Decimal(str(round(closes[-1], 2))), volatility_pct=vol, observed_at=agora,
                 source="binance_publico_historico")


def _montar(limites_arq):
    engine = RiskEngine(load_limits(limites_arq))
    store = Store()
    broker = SimulatedBroker(engine, Decimal("10000"), store=store)
    return engine, store, broker


def rodar(pasta: Path, saida: Path, inicio="2025-03-01", fim="2026-12-15T23:00"):
    dados = ler(pasta)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime.fromisoformat(inicio).replace(tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.fromisoformat(fim).replace(tzinfo=timezone.utc).timestamp() * 1000)
    horas = [t for t in sorted(set(idx[ATIVOS[0]]) & set(idx[ATIVOS[1]])) if t0 <= t <= t1]
    cfg = RAIZ / "config"
    _, st_a, br_a = _montar(cfg / "risk_limits.yaml")
    sem_ia = {n: Provider(n, {}, lambda *a: (_ for _ in ()).throw(RuntimeError("rede proibida"))) for n in PROVIDERS}
    gw = Gateway(cfg / "models.yaml", st_a, sem_ia, max_daily_usd=0.0)
    atual = Pipeline(load_agents(cfg), gw, br_a, st_a, rules_fallback=True)
    _, st_b, br_b = _montar(cfg / "risk_limits.yaml")
    nucleo = Nucleo(br_b, st_b)
    lados = {"atual": (atual, br_a, st_a), "nucleo": (nucleo, br_b, st_b)}
    res = {k: {"tempo_s": 0.0, "ciclos": 0, "decisoes": {}, "fills": 0, "relatorios_por_ciclo": 0,
               "avaliacoes_novas": 0, "curva": [], "erros": 0,
               "recusas": {}} for k in lados}
    diferentes, ultimo = [], {}
    for n, t in enumerate(horas):
        agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
        janelas = {s: dados[s][max(0, idx[s][t] - JANELA + 1):idx[s][t] + 1] for s in ATIVOS}
        quotes = {s: _cotacao(s, janelas[s], agora) for s in ATIVOS}
        acoes = {}
        for nome, (sistema, br, st) in lados.items():
            r = res[nome]
            br.protect(quotes, agora)
            for s in ATIVOS:
                ctx = Context(symbol=s, interval="1h", candles=janelas[s], quotes=quotes, source="binance_rest_historico",
                              now=agora, portfolio=br.portfolio, limits=br._engine.limits)
                a = time.perf_counter()
                try:
                    m = sistema.run(ctx)
                except Exception as exc:  # noqa: BLE001
                    r["erros"] += 1
                    acoes[(nome, s)] = f"erro:{type(exc).__name__}"
                    continue
                r["tempo_s"] += time.perf_counter() - a
                r["ciclos"] += 1
                acao = m["decision"]["action"]
                acoes[(nome, s)] = acao
                r["decisoes"][acao] = r["decisoes"].get(acao, 0) + 1
                r["fills"] += bool(m.get("fill"))
                for motivo in m.get("risk_reasons") or []:
                    r["recusas"][motivo[:60]] = r["recusas"].get(motivo[:60], 0) + 1
                if nome == "atual":
                    r["relatorios_por_ciclo"] += len(m["reports"])
                    r["avaliacoes_novas"] += bool(m["oportunidade"])
                    trend = next(x["signal"] for x in m["reports"] if x["agent"] == "TREND")
                    r["viradas_pre24j"] = r.get("viradas_pre24j", 0) + bool(       # portão antes da 24-J
                        (trend == "BUY" and ultimo.get(s) != "BUY" and not m["has_position"])
                        or (m["has_position"] and m.get("evento")))
                    ultimo[s] = trend
                else:
                    r["relatorios_por_ciclo"] += 6
                    r["avaliacoes_novas"] += bool(m["oportunidade"]["nova"] and m["oportunidade"]["acao"] == "BUY")
            eq = br.mark(quotes, agora) if set(br.portfolio.positions) <= set(quotes) else None
            if n % 24 == 0 or n == len(horas) - 1:
                r["curva"].append([agora.isoformat()[:13], float(eq)])
        if n % 720 == 0:
            print(f"progresso {n}/{len(horas)}", file=sys.stderr, flush=True)
        for s in ATIVOS:
            if acoes.get(("atual", s)) != acoes.get(("nucleo", s)):
                diferentes.append([t, s, acoes.get(("atual", s)), acoes.get(("nucleo", s))])
    out = {"periodo": [inicio, fim], "horas": len(horas), "ativos": ATIVOS, "condicoes": __doc__.split("\n\n")[2],
           "decisoes_diferentes": len(diferentes), "exemplos_diferentes": diferentes[:20], "lados": {}}
    for nome, (_, br, st) in lados.items():
        r = res[nome]
        curva = [v for _, v in r["curva"]]
        pico, dd = curva[0], 0.0
        for v in curva:
            pico = max(pico, v); dd = min(dd, v / pico - 1)
        fills = br.fills
        taxas = sum(float(f.fee) for f in fills)
        ganhos = [float(f.realized_pnl) for f in fills if f.side == "SELL" and f.realized_pnl is not None]
        out["lados"][nome] = {
            "ciclos": r["ciclos"], "erros": r["erros"], "decisoes": r["decisoes"], "recusas_do_risco": r["recusas"], "ordens_executadas": len(fills),
            "compras": sum(f.side == "BUY" for f in fills), "vendas": sum(f.side == "SELL" for f in fills),
            "saidas_automaticas": sum(f.origin in ("stop_loss", "take_profit", "liquidacao") for f in fills),
            "operacoes_fechadas": len(ganhos), "ganhadoras": sum(g > 0 for g in ganhos),
            "resultado_realizado_usdt": round(sum(ganhos), 2), "taxas_usdt": round(taxas, 2),
            "patrimonio_final": round(curva[-1], 2), "retorno_pct": round((curva[-1] / 10000 - 1) * 100, 2),
            "queda_maxima_pct_diaria": round(dd * 100, 2),
            "tempo_medio_ms_por_ciclo": round(1000 * r["tempo_s"] / max(1, r["ciclos"]), 2),
            "relatorios_por_ciclo": round(r["relatorios_por_ciclo"] / max(1, r["ciclos"]), 1),
            "avaliacoes_de_ia_estimadas": r["avaliacoes_novas"],
            "avaliacoes_portao_antigo": r.get("viradas_pre24j"),
            "custo_ia_estimado_usd": round(r["avaliacoes_novas"] * (CONSELHO_USD if nome == "atual" else HAIKU_USD), 4),
            "trilha_integra": st.verify_audit(), "reconciliacao": br.reconcile(), "curva_diaria": r["curva"]}
    for s in ATIVOS:
        a, b = dados[s][idx[s][horas[0]]].close, dados[s][idx[s][horas[-1]]].close
        out.setdefault("referencias", {})[f"{s}_comprar_e_manter_pct"] = round((b / a - 1) * 100, 2)
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    resumo = {k: {x: v[x] for x in v if x != "curva_diaria"} for k, v in out["lados"].items()}
    print(json.dumps({"horas": out["horas"], "diferentes": out["decisoes_diferentes"], **resumo,
                      "ref": out["referencias"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "baixar":
        baixar(Path(sys.argv[2]))
    else:
        rodar(Path(sys.argv[2]), Path(sys.argv[3]), *sys.argv[4:6])
