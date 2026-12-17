"""Fase 24-M: reexecuta A (núcleo) e C (Mega Brain) guardando curvas diárias e operações com data,
para o laboratório corrigido. Deve reproduzir RESULTADO_ABCD.json (A: 429 op., −743,51; C: 261 op., −370,42).

    python campeonato.py PASTA_DADOS_1H SAIDA.json
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comparar_abcd as M  # noqa: E402

if __name__ == "__main__":
    dados = M.ler(Path(sys.argv[1]))
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime.fromisoformat(M.CRITERIOS["periodo"][0]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.fromisoformat(M.CRITERIOS["periodo"][1]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    horas = [t for t in sorted(set(idx["BTCUSDT"]) & set(idx["ETHUSDT"])) if t0 <= t <= t1]
    datas = [datetime.fromtimestamp((horas[n] + M.H) / 1000, timezone.utc).isoformat()
             for n in range(len(horas)) if n % 24 == 23 or n == len(horas) - 1]
    saida = {"datas_curva": datas, "horas": [datetime.fromtimestamp(t / 1000, timezone.utc).isoformat() for t in horas]}
    for nome, conselho in (("A", False), ("C", True)):
        print(nome, flush=True)
        r = M.rodar_variante(dados, horas, idx, filtro_conselho=conselho)
        saida[nome] = {k: r[k] for k in ("operacoes", "resultado_liquido", "taxas", "curva_diaria", "ops")}
        print(nome, r["operacoes"], r["resultado_liquido"], flush=True)
    Path(sys.argv[2]).write_text(json.dumps(saida), encoding="utf-8")
