"""AG-B: contrafactual do TREND (EXPLORATORIO, so simulacao, sem rede, dados ate 2026-12-15T23:00 UTC).

    python ag_trend_contrafactual.py PASTA_1H SAIDA.json

Reexecuta o CICLO COMPLETO do nucleo de 6 modulos (o mesmo das 31.440 decisoes identicas as dos 24 agentes) a partir
de candles, com o mesmo motor de risco, corretora simulada, custos e capital da 24-J, em duas variantes:

  base              regra da producao: entrada e SAIDA pelo TREND, stop 3% e alvo 6% automaticos.
  sem_saida_trend   o TREND continua gerando as ENTRADAS, mas a saida "TREND virou baixa" e suprimida (CLOSE -> HOLD).
                    Stop, alvo, limites de risco, caixa, taxa/derrapagem e demais regras ficam intactos; a mudanca de
                    duracao das posicoes recalcula quais entradas surgem ou deixam de existir (posicao aberta bloqueia
                    nova compra; caixa e circuit breaker mudam).

Nao altera codigo de producao: a variante substitui, so neste processo, `oportunidade.identificar` por um invólucro.
A base precisa reproduzir 429 operacoes e -743,51 USDT (COMPARACAO_24J.json) ou o script falha.
Todo achado e EXPLORATORIO (periodo ja examinado em fases anteriores; sem hipotese pre-registrada).
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "research" / "fase24" / "comparacao_24j"))
import comparar as C  # noqa: E402

from palacio.nucleo import Nucleo, oportunidade  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.schemas import Action  # noqa: E402

ESPERADO = {"operacoes": 429, "resultado": -743.51}
CUSTO_LIQUIDACAO = 0.0015      # 0,10% taxa + 0,05% derrapagem, para liquidar posicoes abertas no fim (igual p/ as duas)
H = C.H


def rodar_variante(dados, sem_saida_trend: bool, inicio="2025-03-01", fim="2026-12-15T23:00"):
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime.fromisoformat(inicio).replace(tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.fromisoformat(fim).replace(tzinfo=timezone.utc).timestamp() * 1000)
    horas = [t for t in sorted(set(idx[C.ATIVOS[0]]) & set(idx[C.ATIVOS[1]])) if t0 <= t <= t1]
    _, st, br = C._montar(C.RAIZ / "config" / "risk_limits.yaml")
    original = oportunidade.identificar
    if sem_saida_trend:
        def sem_saida(store, ctx, mercado):
            o = original(store, ctx, mercado)
            if o.acao is Action.CLOSE:      # a unica saida suprimida e a decisao do TREND; stop/alvo ficam no broker
                return oportunidade.Oportunidade(Action.HOLD, "posicao mantida: saida do TREND suprimida (contrafactual)",
                                                 o.episodio, o.nova, o.favoravel)
            return o
        oportunidade.identificar = sem_saida
    try:
        nucleo = Nucleo(br, st)
        horaria, decisoes, recusas, suprimidas = [], {}, {}, 0
        for t in horas:
            agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
            janelas = {s: dados[s][max(0, idx[s][t] - C.JANELA + 1):idx[s][t] + 1] for s in C.ATIVOS}
            quotes = {s: C._cotacao(s, janelas[s], agora) for s in C.ATIVOS}
            br.protect(quotes, agora)
            for s in C.ATIVOS:
                ctx = Context(symbol=s, interval="1h", candles=janelas[s], quotes=quotes,
                              source="binance_rest_historico", now=agora, portfolio=br.portfolio,
                              limits=br._engine.limits)
                m = nucleo.run(ctx)
                a = m["decision"]["action"]
                decisoes[a] = decisoes.get(a, 0) + 1
                for motivo in m.get("risk_reasons") or []:
                    recusas[motivo[:60]] = recusas.get(motivo[:60], 0) + 1
                if sem_saida_trend and "suprimida" in m["decision"]["rationale"]:
                    suprimidas += 1
            horaria.append((agora, float(br.mark(quotes, agora))))
    finally:
        oportunidade.identificar = original
    fills = br.fills
    abertas = {s: float(q) * float(quotes[s].price) for s, q in br.portfolio.positions.items()}
    ops, aberta_em = [], {}
    for f in fills:
        if f.side == "BUY":
            aberta_em[f.symbol] = f
        else:
            e = aberta_em.pop(f.symbol)
            dur = (datetime.fromisoformat(f.created_at) - datetime.fromisoformat(e.created_at)).total_seconds() / 3600
            ops.append({"ativo": f.symbol, "saida": "trend_virou_baixa" if f.origin == "nucleo" else f.origin, "liquido": float(f.realized_pnl), "dur_h": round(dur)})
    taxas = sum(float(f.fee) for f in fills)
    deslize = sum(float(f.slippage) for f in fills)
    liquido_realizado = sum(o["liquido"] for o in ops)
    eq = [v for _, v in horaria]
    pico, dd = eq[0], 0.0
    for v in eq:
        pico = max(pico, v)
        dd = min(dd, v / pico - 1)
    final = eq[-1]
    ajuste = CUSTO_LIQUIDACAO * sum(abertas.values())
    por_saida = {}
    for o in ops:
        d = por_saida.setdefault(o["saida"], {"n": 0, "liquido": 0.0, "dur_h": []})
        d["n"] += 1
        d["liquido"] += o["liquido"]
        d["dur_h"].append(o["dur_h"])
    for d in por_saida.values():
        d["liquido"] = round(d["liquido"], 2)
        d["dur_mediana_h"] = statistics.median(d.pop("dur_h"))
    return {
        "operacoes_fechadas": len(ops), "ordens_executadas": len(fills),
        "compras": sum(f.side == "BUY" for f in fills), "ganhadoras": sum(o["liquido"] > 0 for o in ops),
        "liquido_realizado_usdt": round(liquido_realizado, 2), "taxas_usdt": round(taxas, 2),
        "derrapagem_usdt": round(deslize, 2),
        "bruto_antes_de_custos_usdt": round(liquido_realizado + taxas + deslize, 2),
        "posicoes_abertas_no_fim_usdt": {k: round(v, 2) for k, v in abertas.items()},
        "patrimonio_final_marcado": round(final, 2), "retorno_marcado_pct": round((final / 10000 - 1) * 100, 2),
        "patrimonio_final_liquidando_com_custo": round(final - ajuste, 2),
        "retorno_liquidando_pct": round(((final - ajuste) / 10000 - 1) * 100, 2),
        "queda_maxima_horaria_pct": round(dd * 100, 2), "decisoes": decisoes, "recusas_do_risco": recusas,
        "saidas_trend_suprimidas_em_ciclos": suprimidas, "por_motivo_saida": por_saida,
        "duracao_mediana_h": statistics.median([o["dur_h"] for o in ops]) if ops else None,
        "_equity": horaria,
    }


def diarios(horaria):
    return [v for i, (_, v) in enumerate(horaria) if i % 24 == 23]


def bootstrap_blocos(a, b, bloco=14, B=5000, semente=20261222):
    """IC95 da diferenca (b - a) no retorno total, reamostrando BLOCOS de `bloco` dias das diferencas diarias de
    retorno (preserva autocorrelacao). Exploratorio; a serie e uma unica trajetoria."""
    ra = [a[i] / a[i - 1] - 1 for i in range(1, len(a))]
    rb = [b[i] / b[i - 1] - 1 for i in range(1, len(b))]
    d = [y - x for x, y in zip(ra, rb)]
    n, rng = len(d), random.Random(semente)
    estat = []
    for _ in range(B):
        s = 0.0
        for _ in range(max(1, n // bloco)):      # mesmo numero de dias da serie original (arredondado)
            i = rng.randrange(0, n - bloco + 1)
            s += sum(d[i:i + bloco])
        estat.append(s * 100)
    estat.sort()
    return {"dias": n, "bloco_dias": bloco, "reamostras": B, "semente": semente,
            "diferenca_total_pontos_pct_observada": round(sum(d) * 100, 2),
            "ic95_pontos_pct": [round(estat[int(0.025 * B)], 2), round(estat[int(0.975 * B)], 2)],
            "dias_com_diferenca_positiva_pct": round(100 * sum(x > 0 for x in d) / n, 1)}


def por_trimestre(horaria_a, horaria_b):
    out = {}
    for nome, h in (("base", horaria_a), ("sem_saida_trend", horaria_b)):
        for i, (ts, v) in enumerate(h):
            q = f"{ts.year}T{(ts.month - 1) // 3 + 1}"
            d = out.setdefault(q, {}).setdefault(nome, [v, v])
            d[1] = v
    return {q: {n: round((v[1] / v[0] - 1) * 100, 2) for n, v in d.items()} for q, d in out.items()}


def main(pasta: Path, saida: Path):
    dados = C.ler(pasta)
    base = rodar_variante(dados, False)
    if base["operacoes_fechadas"] != ESPERADO["operacoes"] or abs(base["liquido_realizado_usdt"] - ESPERADO["resultado"]) > 0.02:
        raise SystemExit(f"base nao reproduz a 24-J: {base['operacoes_fechadas']} ops, {base['liquido_realizado_usdt']}")
    var = rodar_variante(dados, True)
    ha, hb = base.pop("_equity"), var.pop("_equity")
    ic = bootstrap_blocos(diarios(ha), diarios(hb))
    ref = {f"{s}_comprar_e_manter_pct": round((dados[s][-1].close / dados[s][[c.open_time for c in dados[s]].index(
        int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp() * 1000))].close - 1) * 100, 2) for s in C.ATIVOS}
    out = {"natureza": "EXPLORATORIO; reexecucao de ciclo completo a partir de candles, sem rede, sem IA",
           "periodo": ["2025-03-01", "2026-12-15T23:00"], "capital_inicial_usdt": 10000,
           "reproduz_24j": {"operacoes": base["operacoes_fechadas"], "liquido_usdt": base["liquido_realizado_usdt"]},
           "base": base, "sem_saida_trend": var, "ic_diferenca_sem_saida_menos_base": ic,
           "retorno_por_trimestre_pct": por_trimestre(ha, hb), "referencias": ref}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
