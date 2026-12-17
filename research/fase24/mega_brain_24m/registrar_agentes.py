"""Fase 24-M: registro histórico das saídas de cada agente de cálculo, para precisão, calibração, redundância e
latência. Amostra sistemática a cada 6 horas (pré-definida; reduz o tempo sem escolher instantes).

    python registrar_agentes.py PASTA_DADOS_1H SAIDA.json

Carteira vazia (GUARDIAN, CAPITAL e SHIELD dependem da carteira: aqui só se mede execução e latência deles).
FLOW, LEVIATHAN, MACRO, ORACLE e PULSE dependem de fontes externas sem histórico: ficam como "indisponível".
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_abcd import ATIVOS, H, JANELA, RAIZ, _cotacao, ler  # noqa: E402

from palacio.mega_brain import avaliacao as AV  # noqa: E402
from palacio.mega_brain import conselho as C  # noqa: E402
from palacio.orchestrator import analysts as AN  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.quant.monte_carlo import market_scenarios  # noqa: E402
from palacio.quant.neural import logistic_baseline  # noqa: E402
from palacio.risk.engine import Portfolio  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402

PASSO = 6
CALCULO = (AN.atlas, AN.vision, AN.trend, AN.volume, AN.levels, AN.einstein, AN.chronos, AN.multiverse, AN.neural,
           AN.guardian, AN.capital, AN.shield, AN.sentinel)


def main(pasta: Path, saida: Path):
    dados = ler(pasta)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime(2026, 12, 14, 23, tzinfo=timezone.utc).timestamp() * 1000)   # +24 h ainda antes do holdout
    horas = [t for t in sorted(set(idx[ATIVOS[0]]) & set(idx[ATIVOS[1]])) if t0 <= t <= t1][::PASSO]
    limites = load_limits(RAIZ / "config" / "risk_limits.yaml")
    exec_ = {f.__name__.upper(): {"n": 0, "ok": 0, "com_objecao": 0, "ms": []} for f in CALCULO}
    dirs = {k: [] for k in ("TREND", "VISION_MACD", "VOLUME", "EINSTEIN", "LEVELS", "NEURAL", "MULTIVERSE")}
    ret1, ret24, prob_neural, prob_queda = [], [], [], []
    for n, t in enumerate(horas):
        agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
        for s in ATIVOS:
            i = idx[s][t]
            janela = dados[s][max(0, i - JANELA + 1):i + 1]
            quotes = {x: _cotacao(x, dados[x][max(0, idx[x][t] - JANELA + 1):idx[x][t] + 1], agora) for x in ATIVOS}
            ctx = Context(symbol=s, interval="1h", candles=janela, quotes=quotes, source="historico", now=agora,
                          portfolio=Portfolio(cash=Decimal("10000"), peak_equity=Decimal("10000")), limits=limites)
            for f in CALCULO:
                a = time.perf_counter()
                r = f(ctx)
                e = exec_[f.__name__.upper()]
                e["ms"].append((time.perf_counter() - a) * 1000)
                e["n"] += 1; e["ok"] += r.status == "ok"; e["com_objecao"] += bool(r.objections)
            ev = {(x.agente, x.descricao): x for x in C.evidencias(ctx, pesadas=False)}
            dirs["TREND"].append(ev[("TREND", "SMA10 x SMA30")].direcao)
            dirs["VISION_MACD"].append(ev[("VISION", "histograma MACD")].direcao)
            dirs["VOLUME"].append(ev[("VOLUME", "volume / média de 20")].direcao)
            dirs["EINSTEIN"].append(ev[("EINSTEIN", "t do retorno médio")].direcao)
            dirs["LEVELS"].append(next(x.direcao for k, x in ev.items() if k[0] == "LEVELS"))
            closes = [c.close for c in janela]
            nb = logistic_baseline(closes)
            pn = nb["next_up_probability"]
            dirs["NEURAL"].append(1 if pn > 0.5 else -1 if pn < 0.5 else 0)
            sc = market_scenarios(closes)
            pq = sc["probability_of_loss"]
            dirs["MULTIVERSE"].append(1 if pq < 0.5 else -1 if pq > 0.5 else 0)
            prox1, prox24 = dados[s][i + 1].close, dados[s][i + 24].close
            r1, r24 = (prox1 / closes[-1] - 1) * 100, (prox24 / closes[-1] - 1) * 100
            ret1.append(r1); ret24.append(r24)
            prob_neural.append(pn); prob_queda.append(pq)
        if n % 200 == 0:
            print(f"{n}/{len(horas)}", file=sys.stderr, flush=True)
    import statistics as st
    execucao = {k: {"execucoes": v["n"], "taxa_sucesso": round(v["ok"] / v["n"], 4),
                    "fracao_com_objecao": round(v["com_objecao"] / v["n"], 4),
                    "latencia_mediana_ms": round(st.median(v["ms"]), 2), "latencia_p95_ms": round(
                        sorted(v["ms"])[int(0.95 * len(v["ms"])) - 1], 2)} for k, v in exec_.items()}
    out = {"amostra": f"a cada {PASSO} h, 01/03/2025 a 14/12/2026, BTC e ETH", "instantes": len(ret24),
           "execucao_calculo": execucao,
           "precisao_24h": {k: AV.precisao(v, ret24) for k, v in dirs.items()},
           "precisao_1h": {k: AV.precisao(v, ret1) for k, v in dirs.items()},
           "calibracao": {"NEURAL_prob_alta_1h": AV.brier(prob_neural, [int(r > 0) for r in ret1]),
                          "MULTIVERSE_prob_queda_24h": AV.brier(prob_queda, [int(r < 0) for r in ret24])},
           "redundancia_correlacao": AV.redundancia(dirs)}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "redundancia_correlacao"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
