"""Fase 24-K, item 5: decomposição das operações fechadas da comparação 24-J. Análise só diagnóstica.

Usa exatamente as condições de `comparacao_24j/comparar.py`: mesmos dados, motor de risco, corretora simulada e custos.
Roda só o núcleo de 6 módulos, que tomou decisões idênticas às da arquitetura de 24 agentes (0 diferenças em 31.440
ciclos). Os totais precisam bater com COMPARACAO_24J.json; se não baterem, o script falha.

NÃO otimiza parâmetros e NÃO cria estratégias: nenhum número daqui alimenta regras do sistema.

Uso: python auditar_operacoes.py PASTA_DADOS_1H SAIDA.json
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "comparacao_24j"))
import comparar as C  # noqa: E402

ESPERADO = {"operacoes": 429, "resultado": -743.51, "taxas": 405.29}


def regime(janela_30d):
    r = janela_30d[-1].close / janela_30d[0].close - 1
    return "alta" if r > 0.05 else "baixa" if r < -0.05 else "lateral"


def rodar(pasta: Path, saida: Path, inicio="2025-03-01", fim="2026-12-15T23:00"):
    dados = C.ler(pasta)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    t0 = int(datetime.fromisoformat(inicio).replace(tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.fromisoformat(fim).replace(tzinfo=timezone.utc).timestamp() * 1000)
    horas = [t for t in sorted(set(idx[C.ATIVOS[0]]) & set(idx[C.ATIVOS[1]])) if t0 <= t <= t1]
    _, st, br = C._montar(C.RAIZ / "config" / "risk_limits.yaml")
    nucleo = C.Nucleo(br, st)
    abertas, ops = {}, []
    vistos = 0
    for t in horas:
        agora = datetime.fromtimestamp((t + C.H) / 1000, timezone.utc) + timedelta(seconds=5)
        janelas = {s: dados[s][max(0, idx[s][t] - C.JANELA + 1):idx[s][t] + 1] for s in C.ATIVOS}
        quotes = {s: C._cotacao(s, janelas[s], agora) for s in C.ATIVOS}
        contexto = {}
        br.protect(quotes, agora)
        for s in C.ATIVOS:
            ctx = C.Context(symbol=s, interval="1h", candles=janelas[s], quotes=quotes, source="binance_rest_historico",
                            now=agora, portfolio=br.portfolio, limits=br._engine.limits)
            m = nucleo.run(ctx)
            contexto[s] = m
        for f in br.fills[vistos:]:
            s = f.symbol
            i = idx[s][t]
            ref = f.price / (1 + br._slippage) if f.side == "BUY" else f.price / (1 - br._slippage)
            if f.side == "BUY":
                op = contexto[s]["oportunidade"]
                vela = contexto[s].get("vela")
                abertas[s] = {
                    "ativo": s, "entrada": agora.isoformat()[:16], "preco_ref_entrada": float(ref),
                    "quantidade": float(f.quantity), "taxa_entrada": float(f.fee), "deslize_entrada": float(f.slippage),
                    "custo_total_entrada": float(f.quantity * f.price + f.fee),
                    "motivo_entrada": contexto[s]["decision"]["rationale"][:90],
                    "tipo_entrada": "início da alta" if str(op.get("episodio")) == str(vela) else "condições favoráveis depois do início",
                    "regime_30d": regime(dados[s][max(0, i - 720):i + 1]),
                    "atr_pct": float(quotes[s].volatility_pct or 0),
                    "_t": t}
            else:
                a = abertas.pop(s)
                bruto = float(f.quantity) * (float(ref) - a["preco_ref_entrada"])
                a.update({
                    "saida": agora.isoformat()[:16], "preco_ref_saida": float(ref),
                    "motivo_saida": {"stop_loss": "stop", "take_profit": "alvo", "liquidacao": "liquidação"}.get(
                        f.origin, "TREND virou baixa (decisão)"),
                    "taxa_saida": float(f.fee), "deslize_saida": float(f.slippage),
                    "resultado_bruto": round(bruto, 4), "resultado_liquido": round(float(f.realized_pnl), 4),
                    "duracao_h": (t - a.pop("_t")) // C.H})
                ops.append(a)
        vistos = len(br.fills)
    return ops, br


def _soma(xs, k):
    return round(sum(x[k] for x in xs), 2)


def resumo_grupo(xs):
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "ganhadoras": sum(x["resultado_liquido"] > 0 for x in xs),
            "bruto": _soma(xs, "resultado_bruto"),
            "custos": round(sum(x["taxa_entrada"] + x["taxa_saida"] + x["deslize_entrada"] + x["deslize_saida"] for x in xs), 2),
            "liquido": _soma(xs, "resultado_liquido"),
            "duracao_mediana_h": statistics.median(x["duracao_h"] for x in xs)}


def analisar(ops):
    liq = [o["resultado_liquido"] for o in ops]
    taxas = sum(o["taxa_entrada"] + o["taxa_saida"] for o in ops)
    deslize = sum(o["deslize_entrada"] + o["deslize_saida"] for o in ops)
    bruto = sum(o["resultado_bruto"] for o in ops)
    por = lambda k: {v: resumo_grupo([o for o in ops if o[k] == v]) for v in sorted({o[k] for o in ops})}  # noqa: E731
    faixas = [(0, 3), (3, 12), (12, 48), (48, 10**6)]
    perdas = sorted(x for x in liq if x < 0)
    total_perdas = sum(perdas)
    concentra = {f"piores_{p}pct": round(sum(perdas[:max(1, len(perdas) * p // 100)]) / total_perdas * 100, 1)
                 for p in (10, 20, 50)}
    seq, pior_seq = 0, 0
    for x in liq:
        seq = seq + 1 if x < 0 else 0
        pior_seq = max(pior_seq, seq)
    meses = defaultdict(list)
    for o in ops:
        meses[o["saida"][:7]].append(o)
    atr_corte = sorted(o["atr_pct"] for o in ops)
    t1, t2 = atr_corte[len(ops) // 3], atr_corte[2 * len(ops) // 3]
    for o in ops:
        o["volatilidade"] = "baixa" if o["atr_pct"] < t1 else "média" if o["atr_pct"] < t2 else "alta"
    ganhos = [x for x in liq if x > 0]
    return {
        "totais": {"operacoes": len(ops), "ganhadoras": len(ganhos), "resultado_bruto_antes_custos": round(bruto, 2),
                   "taxas_entrada": round(sum(o["taxa_entrada"] for o in ops), 2),
                   "taxas_saida": round(sum(o["taxa_saida"] for o in ops), 2),
                   "taxas_total": round(taxas, 2), "deslizamento_total": round(deslize, 2),
                   "resultado_liquido": round(sum(liq), 2),
                   "ganho_medio": round(statistics.mean(ganhos), 2), "perda_media": round(statistics.mean(perdas), 2),
                   "maior_ganho": round(max(liq), 2), "maior_perda": round(min(liq), 2),
                   "fator_lucro_liquido": round(sum(ganhos) / -total_perdas, 3),
                   "ganhadoras_antes_custos": sum(o["resultado_bruto"] > 0 for o in ops),
                   "custo_medio_por_operacao": round((taxas + deslize) / len(ops), 2),
                   "resultado_bruto_medio_por_operacao": round(bruto / len(ops), 2)},
        "por_motivo_saida": por("motivo_saida"),
        "por_tipo_entrada": por("tipo_entrada"),
        "por_ativo": por("ativo"),
        "por_regime_30d": por("regime_30d"),
        "por_volatilidade_atr": {**por("volatilidade"), "cortes_atr_pct": [round(t1, 3), round(t2, 3)]},
        "por_duracao_h": {f"{a}-{b if b < 10**6 else 'mais'}": resumo_grupo([o for o in ops if a <= o["duracao_h"] < b])
                          for a, b in faixas},
        "concentracao_das_perdas_pct_do_total": concentra,
        "pior_sequencia_de_perdas": pior_seq,
        "por_mes": {k: resumo_grupo(v) for k, v in sorted(meses.items())},
        "piores_10": sorted(ops, key=lambda o: o["resultado_liquido"])[:10],
    }


if __name__ == "__main__":
    ops, br = rodar(Path(sys.argv[1]), Path(sys.argv[2]))
    a = analisar(ops)
    tot = a["totais"]
    taxas_fills = round(sum(float(f.fee) for f in br.fills), 2)
    ok = (tot["operacoes"] == ESPERADO["operacoes"] and tot["resultado_liquido"] == ESPERADO["resultado"]
          and taxas_fills == ESPERADO["taxas"])
    out = {"aviso": "Diagnóstico apenas. Não usar para otimizar parâmetros nem criar estratégias.",
           "confere_com_COMPARACAO_24J": ok, "taxas_fills": taxas_fills, **a, "operacoes": ops}
    Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("operacoes", "por_mes", "piores_10")},
                     ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)
