"""Medição local de CPU/memória/armazenamento de um ciclo do pipeline em fixture (mercado falso, regras, sem IA).
MEDIDO EM MÁQUINA DE DESENVOLVIMENTO (Windows, não Linux/Docker), NÃO NA VPS."""
from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
for p in (RAIZ / "src", RAIZ / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def medir(ciclos: int = 48) -> dict:
    """Serviço (criação, memória) + `ciclos` reuniões do pipeline (24 por ativo) com candles DIFERENTES a cada reunião
    (como em produção: 1 reunião por candle fechado), banco SQLite em arquivo, sem IA (provedor ausente)."""
    import math
    import psutil
    from conftest import NOW, ROOT
    from palacio.data.binance import BinanceClient, Candle
    from palacio.orchestrator import analysts as A
    from palacio.risk.engine import RiskEngine
    from palacio.risk.limits import load_limits
    from palacio.service import Service
    from palacio.store import Store
    from test_fase09 import build, ctx as _ctx_base
    from test_homologacao_integrada import MercadoFalso

    proc = psutil.Process(os.getpid())
    res = {"rotulo": "medido em máquina de desenvolvimento, não na VPS", "so": platform.platform(),
           "python": platform.python_version(), "reunioes": ciclos, "candles_por_reuniao": 300}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = Path(d)
        env = {"PALACIO_CONFIG": str(ROOT / "config"), "PALACIO_SYMBOLS": "BTCUSDT,ETHUSDT", "PALACIO_RULES_FALLBACK": "1",
               "PALACIO_CONTAS_DIR": str(d / "contas"), "PALACIO_DATA": str(d / "dados"), "DATABASE_URL": str(d / "x.db")}
        res["rss_mb_antes_de_criar_servico"] = round(proc.memory_info().rss / 2**20, 1)
        t0 = time.perf_counter()
        servico = Service(env, BinanceClient(MercadoFalso(), sleep=lambda s: None))
        res["criar_servico_s"] = round(time.perf_counter() - t0, 3)
        res["rss_mb_apos_criar_servico"] = round(proc.memory_info().rss / 2**20, 1)
        servico.run_once()
        res["rss_mb_apos_1_ciclo_servico_2_ativos"] = round(proc.memory_info().rss / 2**20, 1)
        res["armazenamento_servico_apos_1_ciclo_bytes"] = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
        del servico
        # pipeline isolado, candles novos a cada reunião
        engine = RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))
        db = d / "pipe.db"
        pipeline, broker, _ = build(engine, Store(db), None, None, rules_fallback=True)
        base0 = db.stat().st_size if db.exists() else 0
        tempos, picos = [], []
        for i in range(ciclos):
            closes = [100 + 8 * math.sin((j + i) / 7) + 0.02 * (j + i) for j in range(300)]
            c = _ctx_base(broker, closes)
            A._MEMO.clear()
            medir_mem = i >= ciclos - 8            # tracemalloc distorce o tempo: só nas 8 últimas, fora da conta de tempo
            if medir_mem:
                tracemalloc.start()
            t = time.perf_counter()
            pipeline.run(c)
            dt = time.perf_counter() - t
            if medir_mem:
                picos.append(tracemalloc.get_traced_memory()[1])
                tracemalloc.stop()
            else:
                tempos.append(dt)
        tempos.sort()
        res["tempo_reuniao_s_mediana"] = round(tempos[len(tempos) // 2], 3)
        res["tempo_reuniao_s_p95"] = round(tempos[int(len(tempos) * 0.95) - 1], 3)
        res["reunioes_cronometradas"] = len(tempos)
        res["pico_python_alocado_por_reuniao_mb_max"] = round(max(picos) / 2**20, 2)
        res["rss_mb_final"] = round(proc.memory_info().rss / 2**20, 1)
        tam = sum(f.stat().st_size for f in d.rglob("pipe.db*"))
        res["banco_sqlite_pipeline_bytes"] = tam
        res["bytes_por_reuniao"] = round((tam - base0) / ciclos)
        res["extrapolacao_mes_MB"] = round((tam - base0) / ciclos * 720 * 2 / 2**20, 1)
        res["extrapolacao_nota"] = ("= bytes_por_reuniao x 720 h x 2 ativos; SQLite em fixture sem IA e sem relatórios reais de produção; "
                                    "crescimento real (PostgreSQL, textos de IA, eventos) NÃO VERIFICADO")
    return res


def medir_memo(repeticoes: int = 20) -> dict:
    """Ganho do memo no cálculo puro, isolado: CHRONOS+MULTIVERSE+NEURAL com candles novos a cada rodada,
    com e sem memo (o 'sem memo' limpa o dicionário entre as 3 chamadas)."""
    import math
    from palacio.data.binance import Candle
    from palacio.orchestrator import analysts as A
    from conftest import NOW
    H = 3_600_000
    cs = [Candle(open_time=i * H, open=100 + 10 * math.sin(i / 7), high=100.05 + 10 * math.sin(i / 7),
                 low=99.95 + 10 * math.sin(i / 7), close=100 + 10 * math.sin(i / 7), volume=10) for i in range(500)]
    ctx = A.Context(symbol="BTCUSDT", interval="1h", candles=cs, quotes={}, source="x", now=NOW, portfolio=None, limits=None)

    def rodada(limpar_entre):
        t = time.perf_counter()
        for f in (A.chronos, A.multiverse, A.neural):
            if limpar_entre:
                A._MEMO.clear()
            f(ctx)
        return time.perf_counter() - t

    com, sem = [], []
    for _ in range(repeticoes):
        A._MEMO.clear()
        com.append(rodada(False))
        sem.append(rodada(True))
    import statistics
    return {"candles": 500, "repeticoes": repeticoes, "ms_chronos_multiverse_neural_com_memo_mediana": round(statistics.median(com) * 1000, 2),
            "ms_sem_memo_mediana": round(statistics.median(sem) * 1000, 2),
            "economia_ms_por_ciclo_dentro_do_ciclo": round((statistics.median(sem) - statistics.median(com)) * 1000, 2),
            "nota": "economia garantida = 1 backtest SMA por ciclo (CHRONOS e MULTIVERSE calculavam o mesmo); "
                    "repetição entre ciclos só ocorre se os candles forem idênticos (o serviço analisa 1x por candle fechado)"}


if __name__ == "__main__":
    print(json.dumps({"ciclo": medir(), "memo": medir_memo()}, ensure_ascii=False, indent=1))
