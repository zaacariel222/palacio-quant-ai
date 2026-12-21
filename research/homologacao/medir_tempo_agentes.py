"""Tempo por agente em 1 ciclo com mercado FALSO (sem rede, sem IA, regras): mede quanto cada um dos 24 gasta.
Uso: PYTHONPATH=src:tests python research/homologacao/medir_tempo_agentes.py  (grava docs/homologacao/dados/tempo_agentes.json)"""
import json
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "tests")]
from palacio.orchestrator import pipeline as P  # noqa: E402
from test_homologacao_integrada import criar  # noqa: E402

tempos: dict = {}
orig = P.Pipeline._tracked


def medido(self, name, ctx, cycle, work):
    def w():
        t = time.perf_counter()
        try:
            return work()
        finally:
            tempos.setdefault(name, []).append(time.perf_counter() - t)
    return orig(self, name, ctx, cycle, w)


P.Pipeline._tracked = medido
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    service, _, _ = criar(Path(d), str(Path(d) / "x.db"))
    t0 = time.perf_counter()
    for _ in range(3):
        service.run_once()
    total = (time.perf_counter() - t0) / 3
res = {k: round(sum(v) / len(v) * 1000, 2) for k, v in tempos.items()}
out = {"ciclos": 3, "ciclo_total_ms_medio": round(total * 1000, 1), "ms_por_agente_trabalho_medio": dict(sorted(res.items(), key=lambda x: -x[1])),
       "nota": "tempo do trabalho de cada agente dentro do ciclo (os de campo rodam em pool de threads, então a soma excede o tempo de parede); mercado falso, 1 ativo, sem IA"}
(RAIZ / "docs/homologacao/dados/tempo_agentes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(out, ensure_ascii=False))
