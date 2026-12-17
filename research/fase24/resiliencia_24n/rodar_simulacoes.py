"""Executa as simulações aceleradas de 24 h, 7 d e 30 d e mede CPU, memória (tracemalloc) e crescimento de estado. Tudo local."""
import json
import sys
import time
import tracemalloc
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.resiliencia.laboratorio_falhas import Falha, Simulacao  # noqa: E402


def falhas(ciclos: int) -> list[Falha]:
    """Um conjunto fixo e pré-definido de falhas repetido em ciclos regulares (não há ajuste depois de ver resultado)."""
    base = [("internet", 5, 9), ("api_ia", 12, 20), ("timeout", 25, 27), ("banco", 30, 34), ("reinicio", 40, 41),
            ("arquivo_incompleto", 45, 46), ("dados_invalidos", 50, 54), ("tokens", 60, 66), ("resposta_malformada", 70, 73),
            ("execucao_duplicada", 80, 82), ("telegram", 90, 94)]
    out, bloco = [], 100
    for k in range(0, max(1, ciclos // bloco)):
        out += [Falha(t, k * bloco + i, k * bloco + f) for t, i, f in base if k * bloco + f < ciclos - 5]
    out.append(Falha("falha_simultanea", 85, 88, ("ATLAS", "VISION", "TREND", "SENTINEL")))
    return [f for f in out if f.fim < ciclos - 5]


saida = {}
for nome, dias in (("24h", 1), ("7d", 7), ("30d", 30)):
    tracemalloc.start()
    t0, c0 = time.time(), time.process_time()
    sim = Simulacao(dias, falhas(int(dias * 48)))
    r = sim.rodar()
    atual, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    cp = sim.cp.caminho.stat().st_size
    saida[nome] = r.resumo() | {"cpu_s": round(time.process_time() - c0, 2), "relogio_s": round(time.time() - t0, 2),
                                "memoria_pico_mb": round(pico / 1e6, 1), "memoria_final_mb": round(atual / 1e6, 1),
                                "checkpoint_bytes": cp, "chaves_idempotencia": len(sim.idem.vistas),
                                "execucoes_por_ciclo": round(r.execucoes / r.ciclos, 1),
                                "cpu_ms_por_ciclo": round(1000 * (time.process_time() - c0) / r.ciclos, 1),
                                "falhas_injetadas": len(sim.falhas)}
    print(nome, json.dumps(saida[nome], ensure_ascii=False)[:600], flush=True)
Path(__file__).with_name("RESULTADO_SIMULACOES.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
