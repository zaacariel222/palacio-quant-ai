"""Referências simples (caixa, comprar e manter, tendência simples, controle aleatório) com dados locais JÁ EXISTENTES.
Sem rede, sem IA, sem otimização. Regras e parâmetros FIXOS, importados de palacio.coletivo.replay.
Corte duro: nenhuma vela com data >= 2026-12-16 (o arquivo local termina em 2026-12-11 23:00 UTC).
Janela: 2025-03-01 a fim dos dados (mesma da comparação 24-J, já totalmente examinada: ESTE RESULTADO É DESCRITIVO, NÃO TESTE INÉDITO).
Uso: PYTHONPATH=src python referencias.py <pasta_com_BTCUSDT_1h.csv_e_ETHUSDT_1h.csv> [saida.json]
"""
import csv
import json
import random
import statistics as st
import sys
from datetime import datetime, timezone
from pathlib import Path

from palacio.coletivo.replay import AQUECIMENTO, CUSTO_LADO, rodar

SEMENTE = 20260101
SORTEIOS = 500
CORTE_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
INICIO_MS = int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)
RAIZ = Path(__file__).resolve().parents[3]
REGRAS = ("caixa", "comprar_manter", "sma_20_50", "donchian_20_10")
H = 3_600_000


def ler(pasta: Path, ativo: str):
    with (pasta / f"{ativo}_1h.csv").open() as f:
        rows = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in list(csv.reader(f))[1:]]
    rows = [r for r in rows if r[0] < CORTE_MS]
    assert rows and rows[-1][0] < CORTE_MS
    i0 = next(i for i, r in enumerate(rows) if r[0] >= INICIO_MS)
    return rows[i0 - AQUECIMENTO:]


def metricas(retornos):
    eq, pico, dd, cur = 1.0, 1.0, 0.0, []
    for _, r in retornos:
        eq *= 1 + r
        pico = max(pico, eq)
        dd = min(dd, eq / pico - 1)
        cur.append(r)
    return round(100 * (eq - 1), 2), round(100 * dd, 2)


def controle(abertura, n, duracoes, rng, custo):
    """Entradas aleatórias sem sobreposição, mesmo número de operações, durações dadas (permutadas) e mesmas taxas.
    Devolve (retorno composto líquido %, bruto médio por operação %)."""
    L = len(abertura) - 2
    D = sum(duracoes)
    livre = L - D
    if livre < 0 or n == 0:
        return None
    cortes = sorted(rng.randint(0, livre) for _ in range(n))
    durs = duracoes[:]
    rng.shuffle(durs)
    eq, brutos = 1.0, []
    for k in range(n):
        ini = cortes[k] + sum(durs[:k])
        fim = ini + durs[k]
        b = abertura[fim] / abertura[ini] - 1
        brutos.append(b)
        eq *= (1 + b) * (1 - custo) ** 2
    return 100 * (eq - 1), 100 * sum(brutos) / n


def main(pasta: Path, saida: Path):
    rng = random.Random(SEMENTE)
    res = {"semente": SEMENTE, "sorteios": SORTEIOS, "custo_por_lado": CUSTO_LADO, "corte_exclusivo": "2026-12-16",
           "aviso": "Janela já examinada; descritivo. Comprar e manter cobra só a entrada. Regras fixas: 4 (caixa, comprar_manter, sma_20_50, donchian_20_10); nenhuma escolhida a posteriori.",
           "ativos": {}}
    for ativo in ("BTCUSDT", "ETHUSDT"):
        v = ler(pasta, ativo)
        ab = [x[1] for x in v]
        r0 = {"velas": len(v) - AQUECIMENTO, "ultima_vela": datetime.fromtimestamp(v[-1][0] / 1000, timezone.utc).isoformat(),
              "regras": {}}
        for nome in REGRAS:
            out = rodar(v, nome, ativo)
            ret, dd = metricas(out["retornos"])
            ex = out["experiencias"]
            r0["regras"][nome] = {
                "retorno_liquido_pct": ret, "queda_maxima_pct": dd, "operacoes_fechadas": len(ex),
                "bruto_medio_por_op_pct": round(100 * st.mean(e["bruto"] for e in ex), 4) if ex else None,
                "liquido_medio_por_op_pct": round(100 * st.mean(e["liquido"] for e in ex), 4) if ex else None,
                "bruto_composto_pct": round(100 * (__import__("math").prod(1 + e["bruto"] for e in ex) - 1), 2) if ex else 0.0,
                "exposicao_pct": round(100 * sum(1 for _, r in out["retornos"] if r != 0) / len(out["retornos"]), 1)}
            if nome == "sma_20_50":
                horas = sum(1 for _, r in out["retornos"] if r != 0)
                n = len(ex)
                dur_media = max(1, round(horas / max(n, 1)))
                durs = [dur_media] * n  # duração única = exposição total / n (NÃO permutada; as durações reais variam)
                sim = [controle(ab, n, durs, rng, CUSTO_LADO) for _ in range(SORTEIOS)]
                liq = sorted(s[0] for s in sim)
                brutos = [s[1] for s in sim]
                r0["controle_aleatorio_sma_20_50"] = {
                    "n_operacoes": n, "duracao_media_h": dur_media, "sorteios": SORTEIOS,
                    "retorno_liquido_pct": {"media": round(st.mean(liq), 2), "mediana": round(st.median(liq), 2),
                                            "p5": round(liq[int(.05 * SORTEIOS)], 2), "p95": round(liq[int(.95 * SORTEIOS) - 1], 2)},
                    "bruto_medio_por_op_pct": round(st.mean(brutos), 4),
                    "fracao_sorteios_com_liquido_maior_ou_igual_ao_da_regra": round((sum(x >= ret for x in liq) + 1) / (SORTEIOS + 1), 3),
                    "fracao_sorteios_com_liquido_positivo": round(sum(x > 0 for x in liq) / SORTEIOS, 3)}
        res["ativos"][ativo] = r0
    # controle com a frequência e durações EXATAS das 429 operações de produção (24-K)
    d = json.loads((RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json").read_text("utf-8"))
    prod = {}
    for ativo in ("BTCUSDT", "ETHUSDT"):
        ab = [x[1] for x in ler(pasta, ativo)]
        sel = [o for o in d["operacoes"] if o["ativo"] == ativo]
        durs = [o["duracao_h"] for o in sel]
        sim = [controle(ab, len(sel), durs, rng, CUSTO_LADO) for _ in range(SORTEIOS)]
        liq = sorted(s[0] for s in sim)
        pb = 100 * st.mean(o["resultado_bruto"] / (o["preco_ref_entrada"] * o["quantidade"]) for o in sel)
        brutos = [s[1] for s in sim]
        prod[ativo] = {"n_operacoes": len(sel), "producao_bruto_medio_por_op_pct": round(pb, 4),
                       "controle_bruto_medio_por_op_pct": {"media": round(st.mean(brutos), 4), "p5": round(sorted(brutos)[int(.05 * SORTEIOS)], 4),
                                                           "p95": round(sorted(brutos)[int(.95 * SORTEIOS) - 1], 4)},
                       "fracao_sorteios_com_bruto_maior_ou_igual_ao_da_producao": round((sum(b >= pb for b in brutos) + 1) / (SORTEIOS + 1), 3),
                       "controle_retorno_composto_liquido_pct": {"mediana": round(st.median(liq), 2), "p5": round(liq[int(.05 * SORTEIOS)], 2), "p95": round(liq[int(.95 * SORTEIOS) - 1], 2)}}
    res["controle_com_frequencia_e_duracoes_da_producao"] = prod
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("RESULTADO_REFERENCIAS.json"))
