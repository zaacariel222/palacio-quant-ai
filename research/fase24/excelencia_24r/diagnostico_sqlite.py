"""Missão 4 (24-R): onde o tempo do ciclo cresce? Instrumenta Database._run, agrupa por SQL e compara ciclos iniciais × finais.
Uso: diagnostico_sqlite.py [N_CICLOS=300] [saida.json]   (mercado sintético, sem rede; pasta temporária)"""
import collections
import json
import re
import sqlite3
import sys
import tempfile
import time
import warnings
from dataclasses import replace
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
from palacio import db as DB  # noqa: E402
from palacio.homologacao import cenarios as C  # noqa: E402
from palacio.homologacao.ambiente import Ambiente  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
INDICE = (sys.argv[3] if len(sys.argv) > 3 else "indice") != "original"
SINC = sys.argv[4] if len(sys.argv) > 4 else "FULL"
acc = {"cur": collections.defaultdict(lambda: [0, 0.0])}
orig = DB.Database._run


def norm(sql):
    return re.sub(r"\s+", " ", re.sub(r"\(\?(,\?)*\)", "(?)", sql.strip()))[:110]


def medido(self, sql, params):
    t = time.perf_counter()
    try:
        return orig(self, sql, params)
    finally:
        r = acc["cur"][norm(sql)]
        r[0] += 1
        r[1] += time.perf_counter() - t


DB.Database._run = medido
amb = Ambiente(tempfile.mkdtemp(prefix="sqlite24r_"), clock=lambda: C.AGORA.timestamp(), indice_reunioes=INDICE, sincrono=SINC)
janelas, tempos = {}, []
for i in range(N):
    if i in (0, N - 30):
        acc["cur"] = collections.defaultdict(lambda: [0, 0.0])
        janelas[i] = acc["cur"]
    elif i == 30:
        acc["cur"] = collections.defaultdict(lambda: [0, 0.0])      # descarta: fora das duas janelas medidas
    t0 = time.perf_counter()
    amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
    tempos.append((time.perf_counter() - t0) * 1000)


def top(j, n=7):
    tot = sum(v[1] for v in j.values())
    return {"sql_total_s_30_ciclos": round(tot, 3), "top": [{"sql": k, "chamadas": v[0], "ms_total": round(v[1] * 1000, 1), "ms_por_chamada": round(v[1] * 1000 / v[0], 3)}
                                                         for k, v in sorted(j.items(), key=lambda kv: -kv[1][1])[:n]]}


db = sqlite3.connect(str(amb.pasta / "palacio.db"))
tabelas = {t: db.execute(f"select count(*) from {t}").fetchone()[0] for (t,) in db.execute("select name from sqlite_master where type='table'") if not t.startswith("sqlite")}
pragmas = {p: db.execute(f"pragma {p}").fetchone()[0] for p in ("journal_mode", "synchronous", "page_size", "page_count", "cache_size")}
planos = {}
for nome, sql in (("resultados_ate", "SELECT agent, signal, return_pct, correct FROM predictions WHERE symbol='BTCUSDT' AND correct IS NOT NULL AND due_ms<=9e15 ORDER BY due_ms DESC LIMIT 10"),
                  ("semelhantes_ate", "SELECT COUNT(*) FROM predictions WHERE symbol='BTCUSDT' AND agent='TREND' AND signal='BUY' AND correct IS NOT NULL AND due_ms<=9e15"),
                  ("recall", "SELECT content FROM memory WHERE agent='MAGNUS' ORDER BY id DESC LIMIT 10"),
                  ("events_por_tipo", "SELECT payload FROM audit WHERE event='meeting' AND created_at>='' ORDER BY id DESC LIMIT 5"),
                  ("agent_states", "SELECT agent, data FROM agent_state"), ("last_seq", "SELECT COALESCE(MAX(seq),0) FROM events")):
    planos[nome] = [r[3] for r in db.execute("EXPLAIN QUERY PLAN " + sql)]
res = {"ciclos": N, "ms_primeiros_30": round(sum(tempos[:30]) / 30, 1), "ms_ultimos_30": round(sum(tempos[-30:]) / 30, 1),
       "tabelas_linhas": tabelas, "pragmas": pragmas, "planos_de_consulta": planos,
       "sql_por_janela": {f"ciclos_{k}_a_{k + 30}": top(v) for k, v in janelas.items()},
       "arquivo_kb": {p.name: round(p.stat().st_size / 1024) for p in amb.pasta.iterdir() if p.is_file()}}
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1)[:7000])
