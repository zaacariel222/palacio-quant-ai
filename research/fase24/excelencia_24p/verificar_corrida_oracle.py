"""Prova da corrida corrigida (24-P): sem a trava, 8 threads com as mesmas notícias contavam o gasto do ORACLE várias vezes (esperado 700)."""
import sys, threading, tempfile; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from contextlib import nullcontext
from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente, relatorio_oracle
class Lote:
    def __init__(s): s.n=0
    def __call__(s, lote):
        import time; time.sleep(0.01); s.n+=1
        return [{"id": i["_id"], "ativos": ["BTCUSDT"], "tom": 1, "relevancia": .8} for i in lote], 700
def rodada(com_trava):
    amb=Ambiente(tempfile.mkdtemp(), clock=lambda: C.AGORA.timestamp(), analisador_oracle=Lote())
    if not com_trava: amb.oracle._trava=nullcontext()
    b=threading.Barrier(8)
    def w(): b.wait(); relatorio_oracle(amb.oracle, C.normal())
    ts=[threading.Thread(target=w) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    return amb.mensal.usados
for com in (False, True):
    r=[rodada(com) for _ in range(15)]
    print("com trava" if com else "SEM trava", "valores distintos de gasto contado:", sorted(set(r)), "(correto = 700)")
