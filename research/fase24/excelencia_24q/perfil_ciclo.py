"""Gargalos de processamento (24-Q): perfila 30 ciclos do ambiente de homologação (mercado sintético, sem rede). Mede CPU desta máquina."""
import cProfile, io, pstats, sys, tempfile, time, warnings
from dataclasses import replace
from pathlib import Path
warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente

amb = Ambiente(tempfile.mkdtemp(prefix="perfil24q_"), clock=lambda: C.AGORA.timestamp())
def rodar(n):
    for i in range(n):
        amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))
rodar(2)
t = time.perf_counter(); pr = cProfile.Profile(); pr.enable(); rodar2 = lambda: [amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio)) for i in range(2, 32)]; rodar2(); pr.disable()
tot = time.perf_counter() - t
s = io.StringIO(); ps = pstats.Stats(pr, stream=s).sort_stats("cumulative"); ps.print_stats(r"palacio", 18)
print(f"30 ciclos em {tot:.1f}s ({tot/30*1000:.0f} ms/ciclo com profiler ligado)")
print("\n".join(l for l in s.getvalue().splitlines() if "palacio" in l or "cumtime" in l)[:3800])
