"""24-S Missão 5: compara os motores de persistência (base, leitura, coalescido, atomico) e synchronous NORMAL (só medido).
Várias repetições por configuração, em pastas novas; mede ms/ciclo (média e p95), COMMITs/ciclo, gravações de agent_state/ciclo, SELECT de agent_state/ciclo.
Uso: bench_motor.py [ciclos=100] [repeticoes=5] saida.json"""
import json
import re
import statistics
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

CICLOS = int(sys.argv[1]) if len(sys.argv) > 1 else 100
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
CONFIGS = [("base", "FULL"), ("leitura", "FULL"), ("coalescido", "FULL"), ("atomico", "FULL"), ("base", "NORMAL"), ("atomico", "NORMAL")]
cont = {"commit": 0, "save": 0, "sel_agent": 0, "total": 0}
orig = DB.Database._run


def medido(self, sql, params):
    t = sql.lstrip().upper()
    cont["total"] += 1
    if t.startswith("COMMIT") or (self._depth == 0 and t.startswith(("INSERT", "UPDATE", "DELETE"))):
        cont["commit"] += 1                      # COMMIT explícito OU escrita em autocommit (cada uma é um commit/fsync)
    if t.startswith("INSERT INTO AGENT_STATE"):
        cont["save"] += 1
    elif t.startswith("SELECT AGENT, DATA FROM AGENT_STATE"):
        cont["sel_agent"] += 1
    return orig(self, sql, params)


DB.Database._run = medido
res = {}
for motor, sinc in CONFIGS:
    rodadas = []
    for r in range(REPS):
        for k in cont:
            cont[k] = 0
        amb = Ambiente(tempfile.mkdtemp(prefix="motor24s_"), clock=lambda: C.AGORA.timestamp(), motor=motor, sincrono=sinc, indice_reunioes=True)
        tempos = []
        for i in range(CICLOS):
            t0 = time.perf_counter()
            amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
            tempos.append((time.perf_counter() - t0) * 1000)
        amb.fechar()
        tempos.sort()
        rodadas.append({"ms_media": statistics.mean(tempos), "ms_p95": tempos[int(len(tempos) * 0.95) - 1], "commits_ciclo": cont["commit"] / CICLOS,
                        "gravacoes_agent_state_ciclo": cont["save"] / CICLOS, "selects_agent_state_ciclo": cont["sel_agent"] / CICLOS,
                        "sql_total_ciclo": cont["total"] / CICLOS, "audit_ok": amb.store.verify_audit(),
                        "reunioes": amb.store.db.execute("SELECT COUNT(*) FROM audit WHERE event='meeting'")[0][0]})
    ms = [x["ms_media"] for x in rodadas]
    res[f"{motor}/{sinc}"] = {"repeticoes": REPS, "ciclos": CICLOS, "ms_media": round(statistics.mean(ms), 1), "ms_desvio": round(statistics.pstdev(ms), 1),
                              "ms_min": round(min(ms), 1), "ms_max": round(max(ms), 1), "ms_p95_media": round(statistics.mean(x["ms_p95"] for x in rodadas), 1),
                              "commits_ciclo": round(statistics.mean(x["commits_ciclo"] for x in rodadas), 1),
                              "gravacoes_agent_state_ciclo": round(statistics.mean(x["gravacoes_agent_state_ciclo"] for x in rodadas), 1),
                              "selects_agent_state_ciclo": round(statistics.mean(x["selects_agent_state_ciclo"] for x in rodadas), 1),
                              "sql_total_ciclo": round(statistics.mean(x["sql_total_ciclo"] for x in rodadas), 1),
                              "auditoria_integra_em_todas": all(x["audit_ok"] for x in rodadas), "reunioes_por_rodada": sorted({x["reunioes"] for x in rodadas})}
    print(motor, sinc, res[f"{motor}/{sinc}"], flush=True)
Path(sys.argv[3]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
