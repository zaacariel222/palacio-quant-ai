"""24-S Missão 5: recuperação após falha REAL (o processo morre com os._exit no meio do ciclo) para cada motor de persistência.
Pai: lança filho que morre após K emissões de evento; lança segundo filho que recupera e termina; verifica consistência.
Uso: crash_motor.py [saida.json]   (internos: child / verify)"""
import json
import os
import subprocess
import sys
import tempfile
import warnings
from dataclasses import replace
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
CICLOS = 8


def ambiente(pasta, motor):
    from palacio.homologacao import cenarios as C
    from palacio.homologacao.ambiente import Ambiente
    return C, Ambiente(pasta, clock=lambda: C.AGORA.timestamp(), motor=motor)


def child(pasta, motor, kill_apos):
    from palacio.events import Office
    n = {"v": 0}
    orig = Office.emit

    def emit(self, *a, **k):
        n["v"] += 1
        if n["v"] >= kill_apos:
            os._exit(9)                                           # queda real: sem except, sem finally, sem flush
        return orig(self, *a, **k)
    Office.emit = emit
    C, amb = ambiente(pasta, motor)
    for i in range(CICLOS):
        amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
    os._exit(0)


def verify(pasta, motor):
    C, amb = ambiente(pasta, motor)
    antes = {a: d.get("current_meeting_id") for a, d in amb.store.agent_states().items()}
    amb.pipe.office.recover()
    for i in range(CICLOS):
        amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
    amb.fechar()
    db = amb.store.db
    seqs = [r[0] for r in db.execute("SELECT seq FROM events ORDER BY seq")]
    est = amb.store.agent_states()
    ids = [json.loads(p)["id"] for (p,) in db.execute("SELECT payload FROM audit WHERE event='meeting'")]
    out = {"auditoria_integra": amb.store.verify_audit(), "reunioes": len(ids), "reunioes_unicas": len(set(ids)), "seq_estritamente_crescente": all(b > a for a, b in zip(seqs, seqs[1:])),
           "agentes_presos_antes_da_recuperacao": sum(1 for v in antes.values() if v), "agentes_presos_depois": sum(1 for d in est.values() if d.get("current_meeting_id") or str(d.get("status")).endswith("working")),
           "ordens": db.execute("SELECT COUNT(*) FROM orders")[0][0]}
    out["ok"] = out["auditoria_integra"] and out["reunioes"] == CICLOS and out["reunioes_unicas"] == CICLOS and out["seq_estritamente_crescente"] and out["agentes_presos_depois"] == 0
    print(json.dumps(out), flush=True)
    os._exit(0)


def main(saida):
    res = {}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    for motor in ("base", "leitura", "coalescido", "atomico"):
        for kill in (3, 40, 100, 350, 560):
            pasta = tempfile.mkdtemp(prefix="crash24s_")
            a = subprocess.run([sys.executable, __file__, "child", pasta, motor, str(kill)], env=env, capture_output=True, text=True, timeout=300)
            b = subprocess.run([sys.executable, __file__, "verify", pasta, motor], env=env, capture_output=True, text=True, timeout=300)
            try:
                v = json.loads(b.stdout.strip().splitlines()[-1])
            except Exception:  # noqa: BLE001
                v = {"ok": False, "erro": (b.stderr or b.stdout)[-300:]}
            res[f"{motor}@emit{kill}"] = {"filho_morreu_codigo": a.returncode, **v}
            print(motor, kill, a.returncode, v.get("ok"), flush=True)
    res["_resumo"] = {"casos": len(res), "ok": sum(1 for v in res.values() if v.get("ok")), "queda_real_confirmada": sum(1 for v in res.values() if v.get("filho_morreu_codigo") == 9)}
    Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "child":
        child(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    elif sys.argv[1] == "verify":
        verify(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
