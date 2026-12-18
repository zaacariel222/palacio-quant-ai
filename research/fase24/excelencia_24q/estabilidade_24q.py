"""Estabilidade e consumo do ambiente de homologação (Fase 24-P): N ciclos seguidos num único processo, com falhas injetadas em
rodízio. Mede tempo por ciclo, memória (tracemalloc), tamanho dos bancos, janela de idempotência, duplicados e se algum dado ruim virou compra.
Tempo REAL de máquina, ciclos SIMULADOS (cada ciclo = 1 hora de mercado sintético): não é prova de disponibilidade em produção.
Uso: estabilidade_24q.py [N] [saida.json]"""
import json
import statistics
import sys
import tempfile
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]

from palacio.homologacao import cenarios as C  # noqa: E402
from palacio.homologacao import cenarios_q as CQ  # noqa: E402
from palacio.homologacao.ambiente import Ambiente  # noqa: E402

ROD = [(3, "cotacao_2_dias"), (5, "nan_no_meio"), (7, "lacuna_20h"), (9, "ultimo_sem_volume"), (11, "cotacao_diverge_5pct"), (13, "candles_3_dias"),
       (1, "preco_negativo"), (2, "spike_impossivel"), (4, "high_menor_que_low"), (6, "volume_zero_sempre"), (8, "cotacao_no_futuro"), (10, "candles_duplicados")]
POR = {**C.POR_NOME, **CQ.POR_NOME_Q}


class Lote:
    def __init__(self):
        self.n = 0

    def __call__(self, lote):
        self.n += 1
        if self.n % 7 == 0:
            raise ConnectionError("API simulada fora do ar")
        return [{"id": i["_id"], "ativos": ["BTCUSDT"], "assuntos": ["macro"], "tom": 1, "relevancia": .6} for i in lote], 450


def main(n=500, saida=None):
    pasta = Path(tempfile.mkdtemp(prefix="homolog24p_"))
    relogio = {"t": C.AGORA.timestamp()}
    amb = Ambiente(pasta, clock=lambda: relogio["t"], analisador_oracle=Lote(), max_chaves=100, tokens_dia=200_000, tokens_mes=5_000_000)
    tracemalloc.start()
    tempos, ruins, ruins_com_compra, resultados, mem = [], 0, 0, {}, {}
    for i in range(n):
        relogio["t"] = (C.AGORA + C.timedelta(hours=i)).timestamp()
        base = replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio)
        if i % 6 == 0:
            nova = dict(C.NOTICIAS[0], title=f"Fato novo número {i} sobre o mercado de ativos digitais", url=f"https://exemplo.test/{i}",
                        published_at=base.now.isoformat())
            base = replace(base, news=[nova, *[dict(x, published_at=base.now.isoformat()) for x in C.NOTICIAS]])
        else:
            base = replace(base, news=[dict(x, published_at=base.now.isoformat()) for x in C.NOTICIAS])
        nome = next((nm for m, nm in ROD if i % 51 == m % 51 and i > 0), None)
        if i % 29 == 15:
            def quebra():
                raise ConnectionError("fonte de cotação fora do ar")
            base = replace(base, refresh=quebra)
        if nome:
            base = POR[nome].aplicar(base)
        t0 = time.perf_counter()
        r = amb.ciclo(base)
        tempos.append((time.perf_counter() - t0) * 1000)
        resultados[r["resultado"]] = resultados.get(r["resultado"], 0) + 1
        if nome:
            ruins += 1
            if r["resultado"] == "processado" and r["reuniao"]["decision"]["action"] == "BUY":
                ruins_com_compra += 1
        if i in (n // 5, n - 1):
            mem[str(i)] = round(tracemalloc.get_traced_memory()[0] / 1e6, 2)
    pico = round(tracemalloc.get_traced_memory()[1] / 1e6, 2)
    tracemalloc.stop()
    painel = amb.painel()
    tamanhos = {p.name: p.stat().st_size for p in pasta.iterdir() if p.is_file()}
    reunioes = [m["at"] for m in amb.store.events("meeting")]
    q = statistics.quantiles(tempos, n=20)
    res = {"ciclos": n, "ciclos_com_dado_ruim_injetado": ruins, "compras_em_ciclo_com_dado_ruim": ruins_com_compra, "resultados": resultados,
           "reunioes_gravadas": len(reunioes), "reunioes_duplicadas": len(reunioes) - len(set(reunioes)), "fills": len(amb.store.fills()),
           "auditoria_integra": painel["auditoria_integra"], "chaves_na_janela": painel["chaves_na_janela"], "contadores": painel["contadores"],
           "alertas_enviados": painel["alertas_enviados"], "alertas_suprimidos": painel["alertas_suprimidos"], "telegram_simulado": len(amb.telegram),
           "tempo_por_ciclo_ms_primeiros_50": round(statistics.mean(tempos[:50]), 1), "tempo_por_ciclo_ms_ultimos_50": round(statistics.mean(tempos[-50:]), 1),
           "tempo_por_ciclo_ms": {"media": round(statistics.mean(tempos), 1), "p95": round(q[18], 1), "max": round(max(tempos), 1)},
           "memoria_python_mb": {"atual_em_20pct": mem.get(str(n // 5)), "atual_no_fim": mem.get(str(n - 1)), "pico": pico},
           "tamanho_arquivos_kb": {k: round(v / 1024, 1) for k, v in sorted(tamanhos.items())},
           "oracle": {k: painel["oracle"][k] for k in ("estado", "motivo")}, "incidentes": painel["incidentes"],
           "classificacao": "tempo real de máquina; ciclos simulados; mercado sintético (nunca prova de rentabilidade ou disponibilidade)"}
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 500, sys.argv[2] if len(sys.argv) > 2 else None)
