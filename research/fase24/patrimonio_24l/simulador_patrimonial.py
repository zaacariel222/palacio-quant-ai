"""Fase 24-L: simulador patrimonial de diagnóstico (R$ 500). Só reamostra resultados JÁ medidos; não projeta rentabilidade.

Cenários (todos com dados existentes, nenhum otimizado aqui):
- op429_liquido / op429_bruto: operações reais da simulação 24-J/24-K (OPERACOES_24K.json), em fração do patrimônio, 20 por mês;
- v4_B_descritivo: retornos anuais fora da amostra da hipótese B (REPROVADA, dados já examinados: otimista);
- btc: retornos mensais do BTC no período das 429 operações (03/2025 a 12/2026);
- renda_fixa: taxa Selic anualizada informada (benchmark em reais, sem IR).
Custos fixos mensais são descontados do patrimônio (variante "pago pelo capital") ou ignorados ("pago fora").
Uso: python simulador_patrimonial.py OPERACOES_24K.json RESULTADO_V4.json BTCUSDT_1h.csv SELIC_ANUAL CUSTO_FIXO_MES
"""
import csv, json, random, statistics as st, sys
from datetime import datetime, timezone

CAPITAL = 500.0
TRADES_MES = 20
CAMINHOS = 10000
RUINA = 50.0  # patrimônio <= R$ 50 (perda de 90%) conta como perda praticamente integral


def mensal_de_trades(r, fr):
    m = 1.0
    for _ in range(TRADES_MES):
        m *= 1 + r.choice(fr)
    return m - 1


def simular(gerador, meses, custo_mes, seed=1):
    r = random.Random(seed)
    finais, ruinas, perdas, dds = [], 0, 0, []
    for _ in range(CAMINHOS):
        v, pico, dd, arruinou = CAPITAL, CAPITAL, 0.0, False
        for _ in range(meses):
            v = v * (1 + gerador(r)) - custo_mes
            if v <= RUINA:
                arruinou = True
                v = max(v, 0.0)
                break
            pico = max(pico, v); dd = min(dd, v / pico - 1)
        finais.append(v); ruinas += arruinou; perdas += v < CAPITAL; dds.append(dd)
    finais.sort()
    q = lambda p: round(finais[int(p * (CAMINHOS - 1))], 2)
    return {"mediana": q(.5), "p5": q(.05), "p95": q(.95), "prob_perda": round(perdas / CAMINHOS, 3),
            "prob_ruina_90": round(ruinas / CAMINHOS, 3), "queda_max_mediana_pct": round(st.median(dds) * 100, 1)}


def main(ops_json, v4_json, btc_csv, selic_anual, custo_mes):
    ops = json.load(open(ops_json, encoding="utf-8"))["operacoes"]
    liq = [o["resultado_liquido"] / 10000 for o in ops]
    bru = [o["resultado_bruto"] / 10000 for o in ops]
    anos_b = [v["retorno_pct"] / 100 for v in json.load(open(v4_json, encoding="utf-8"))["hipoteses"]["B"]["dobras"].values()]
    fech = {}
    for row in csv.reader(open(btc_csv)):
        t = datetime.fromtimestamp(int(row[0]) / 1000, timezone.utc)
        if datetime(2025, 3, 1, tzinfo=timezone.utc) <= t:
            fech[(t.year, t.month)] = float(row[4])
    ks = sorted(fech); btc = [fech[b] / fech[a] - 1 for a, b in zip(ks, ks[1:])]
    selic_m = (1 + selic_anual) ** (1 / 12) - 1
    cen = {
        "op429_liquido": lambda r: mensal_de_trades(r, liq),
        "op429_bruto_sem_custos": lambda r: mensal_de_trades(r, bru),
        "v4_B_descritivo": lambda r: (1 + r.choice(anos_b)) ** (1 / 12) - 1,
        "btc_comprar_e_manter": lambda r: r.choice(btc),
        "renda_fixa_selic": lambda r: selic_m,
        "caixa": lambda r: 0.0,
    }
    out = {"capital": CAPITAL, "custo_fixo_mes": custo_mes, "selic_anual": selic_anual, "caminhos": CAMINHOS,
           "meses_btc": len(btc), "resultados": {}}
    for nome, g in cen.items():
        for meses in (12, 36):
            for var, c in (("custo_pago_fora", 0.0), ("custo_pago_pelo_capital", custo_mes)):
                out["resultados"][f"{nome}|{meses}m|{var}"] = simular(g, meses, c)
    # aritmética da meta (não é projeção): capital necessário para R$ 10.000/mês líquidos
    meta_ano = 10000 * 12 + custo_mes * 12
    taxas = {"renda_fixa_selic": selic_anual, "v4_B_descritivo_anualizado": (1.745) ** (1 / 6) - 1, "dez_pct_ano": 0.10}
    out["capital_necessario_meta"] = {k: round(meta_ano / t) for k, t in taxas.items()}
    anos = {}
    for k, t in taxas.items():
        for aporte in (0, 500, 1000, 3000):
            v, m = CAPITAL, 0
            while v < out["capital_necessario_meta"][k] and m < 1200:
                v = v * (1 + t) ** (1 / 12) + aporte - custo_mes; m += 1
                if v <= 0: m = None; break
            anos[f"{k}|aporte_{aporte}"] = None if m is None or m >= 1200 else round(m / 12, 1)
    out["anos_ate_meta"] = anos
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
