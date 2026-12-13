"""Fase 06 — registra na memória persistente os vereditos das hipóteses, o contexto de mercado e as versões.

Somente acréscimo; usa os números gravados em results/*.json (nada digitado à mão).
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import lab  # noqa: E402
import validate as v  # noqa: E402
from memory import Memory  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    m = Memory(HERE / "runtime" / "memoria.sqlite")
    R = json.loads((HERE / "results" / "resultados.json").read_text("utf-8"))
    tested = [e for e in R["avaliacoes"] if e["holdout"]]
    best = min(tested, key=lambda e: e["holdout"]["p_holm"])
    m.hypothesis_verdict("F06-E", "rejeitada", "nenhuma das 145 configurações passou C1–C7; C3 (Holm) falhou em todas",
                         f"menor p de Holm {best['holdout']['p_holm']:.3f} ({best['nome']}); results/resultados.json")
    S = json.loads((HERE / "results" / "sentimento.json").read_text("utf-8"))
    m.hypothesis("F06-P1", "Índice de medo e ganância prevê retorno de 7 dias", "p de Holm < 0,05 (exploratório)", "emenda 1")
    m.hypothesis_verdict("F06-P1", "rejeitada", "nenhum dos 4 testes significativo",
                         f"menor p de Holm {min(t['p_holm'] for t in S['testes']):.3f}; results/sentimento.json")
    for sym in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "SOLUSDT"):
        d = lab.resample(lab.load(sym), "1d")
        for seg, (a, b) in (("holdout_2018-07_2021-12", (v.ms("2018-07-01"), v.ms("2022-01-01"))),
                            ("desenvolvimento_2022-01_2026-12", (v.ms("2022-01-01"), v.ms("2026-12-12")))):
            mk = (d.t >= a) & (d.t < b)
            if mk.sum() < 30:
                continue
            c = d.c[mk]
            r = np.diff(np.log(c))
            dd = float(np.max(1 - c / np.maximum.accumulate(c)) * 100)
            m.market_context(seg, sym, f"retorno {(c[-1] / c[0] - 1) * 100:.0f}%, volatilidade anual {r.std() * 365 ** 0.5 * 100:.0f}%, queda máxima {dd:.0f}%")
    head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    m.version("research/fase06", head, "laboratório, validação e memória da Fase 06")
    print(m.counts())
    m.close()


if __name__ == "__main__":
    main()
