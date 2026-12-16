"""Fase 24-B: diagnóstico quantitativo do WAIT. Replica as regras determinísticas da produção (TREND SMA10/30,
objeção de divergência com a SMA100, objeção de volume < média de 20, porta da Fase 23 = só na virada para BUY,
saída por TREND SELL) em candles de 1 h ANTERIORES ao teste oficial. É diagnóstico dentro da amostra de ativos
já examinados (BTC e ETH): não seleciona estratégia nem vale como evidência de rentabilidade."""
import csv, json, sys
from statistics import mean
CUSTO = 0.0015  # por lado (taxa 0,10% + derrapagem 0,05%)

def ler(arq):
    with open(arq) as f:
        return [(int(r[0]), float(r[4]), float(r[5])) for r in csv.reader(f)]

def sinais(c):
    t = [x[0] for x in c]; cl = [x[1] for x in c]; vo = [x[2] for x in c]
    s10 = s30 = s100 = 0.0; out = []
    for i in range(len(c)):
        s10 += cl[i] - (cl[i-10] if i >= 10 else 0); s30 += cl[i] - (cl[i-30] if i >= 30 else 0)
        s100 += cl[i] - (cl[i-100] if i >= 100 else 0)
        if i < 100: out.append(None); continue
        f, s, l = s10/10, s30/30, s100/100
        sig = "BUY" if f > s else "SELL" if f < s else "WAIT"
        div = (cl[i] >= l) != (sig == "BUY")
        mv = mean(vo[i-20:i]); vol_baixo = mv > 0 and vo[i]/mv < 1
        out.append({"t": t[i], "p": cl[i], "sig": sig, "div": div, "vol": vol_baixo})
    return out

def simular(x, regra):
    """regra(i, anterior_sig) -> entra? Saída: TREND SELL. Retornos líquidos por operação."""
    ops, pos, ent = [], False, 0.0
    ant = None
    for i, r in enumerate(x):
        if r is None: continue
        if pos and r["sig"] == "SELL":
            ops.append(r["p"]/ent*(1-CUSTO)**2 - 1); pos = False
        elif not pos and regra(r, ant):
            pos, ent = True, r["p"]
        ant = r["sig"]
    return ops

def resumo(ops):
    if not ops: return {"operacoes": 0}
    g = [o for o in ops if o > 0]; p = [o for o in ops if o <= 0]
    tot = 1.0
    for o in ops: tot *= 1 + o
    return {"operacoes": len(ops), "acerto_pct": round(100*len(g)/len(ops), 1),
            "media_liquida_pct": round(100*mean(ops), 3), "profit_factor": round(sum(g)/-sum(p), 2) if p and sum(p) else None,
            "composto_pct": round(100*(tot-1), 1)}

res = {}
for s in sys.argv[2:]:
    c = ler(f"{sys.argv[1]}/{s}_1h.csv"); x = sinais(c)
    v = [r for r in x if r]
    horas = len(v); buy = sum(r["sig"] == "BUY" for r in v)
    viradas = [r for a, r in zip(v, v[1:]) if r["sig"] == "BUY" and a["sig"] != "BUY"]
    bloq = {"nenhuma": sum(not r["div"] and not r["vol"] for r in viradas),
            "so_volume": sum(r["vol"] and not r["div"] for r in viradas),
            "so_divergencia_sma100": sum(r["div"] and not r["vol"] for r in viradas),
            "ambas": sum(r["div"] and r["vol"] for r in viradas)}
    buy_livres = sum(r["sig"] == "BUY" and not r["div"] and not r["vol"] for r in v)
    regras = {
        "producao_virada_sem_objecao": lambda r, a: r["sig"] == "BUY" and a != "BUY" and not r["div"] and not r["vol"],
        "qualquer_hora_buy_sem_objecao": lambda r, a: r["sig"] == "BUY" and not r["div"] and not r["vol"],
        "virada_ignorando_volume": lambda r, a: r["sig"] == "BUY" and a != "BUY" and not r["div"],
        "cruzamento_puro": lambda r, a: r["sig"] == "BUY" and a != "BUY",
    }
    bh = v[-1]["p"]/v[0]["p"]*(1-CUSTO)**2 - 1
    res[s] = {"periodo": [v[0]["t"], v[-1]["t"]], "horas": horas, "horas_trend_buy_pct": round(100*buy/horas, 1),
              "viradas_para_buy": len(viradas), "bloqueio_na_virada": bloq,
              "horas_buy_sem_objecao_pct": round(100*buy_livres/horas, 1),
              "variantes": {k: resumo(simular(x, f)) for k, f in regras.items()},
              "comprar_e_manter_pct": round(100*bh, 1)}
print(json.dumps(res, indent=1, ensure_ascii=False))
