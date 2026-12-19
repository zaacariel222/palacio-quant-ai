"""Academia histórica: 6 hipóteses FIXADAS neste arquivo antes da execução, sem busca de parâmetros. Uso: python hipoteses.py <pasta_dos_csv>

Desenvolvimento 2019–2023; validação 2024 a 15/12/2026. Todo o período já foi examinado pelos laboratórios anteriores: EXPLORATÓRIO.
Sustentada = na validação, p (bootstrap em blocos de 20 dias, bilateral, Holm sobre as 6) < 0,05 e mesmo sinal do desenvolvimento.
Cada estatística no dia t usa somente dados até t (ou compara t com t+1 como resultado, nunca como insumo).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import academia_historica as AH  # noqa: E402

HIPOTESES = {
    "H1": "volatilidade se agrupa: correlação entre |retorno| de um dia e do anterior > 0",
    "H2": "retorno diário tem memória: correlação entre retorno de um dia e do anterior != 0",
    "H3": "acima da média de 200 dias o dia seguinte rende mais do que abaixo",
    "H4": "alvo de volatilidade (50% a.a., janela 20d, custo 0,15%) melhora o Sharpe contra comprar e manter",
    "H5": "após queda > 2 desvios (60d) o dia seguinte é positivo mesmo após 0,30% de custo",
    "H6": "fim de semana rende diferente dos dias úteis",
}


def serie(velas):
    """Por dia: retorno de t, |ret|, acima da média 200, exposição do alvo de volatilidade decidida em t-1, choque em t."""
    c = np.array([v[4] for v in velas])
    r = np.r_[np.nan, c[1:] / c[:-1] - 1]
    out, exp_ant = {}, 0.0
    for i in range(201, len(c) - 1):
        sd20 = r[i - 19:i + 1].std() * 365 ** 0.5
        sd60 = r[i - 60:i].std()
        exp = min(1.0, 0.5 / sd20) if sd20 > 0 else 0.0
        out[velas[i + 1][0]] = {"r_ant": r[i], "r": r[i + 1], "acima": c[i] > c[i - 199:i + 1].mean(), "alvo": exp * r[i + 1] - 0.0015 * abs(exp - exp_ant),
                               "choque": bool(r[i] < -2 * sd60), "fds": datetime.fromtimestamp(velas[i + 1][0] / 1000, timezone.utc).weekday() >= 5}
        exp_ant = exp
    return out


def cesta(dados):
    dias = sorted({t for s in dados.values() for t in s})
    return [(t, [s[t] for s in dados.values() if t in s]) for t in dias]


def estat(nome, dias):
    """Estatística de uma amostra de dias (lista de listas por ativo)."""
    m = lambda x: float(np.mean(x)) if len(x) else 0.0                                              # noqa: E731
    if nome in ("H1", "H2"):
        a = np.array([np.mean([x["r_ant"] for x in d]) for d in dias])
        b = np.array([np.mean([x["r"] for x in d]) for d in dias])
        if nome == "H1":
            a, b = np.abs(a), np.abs(b)
        return float(np.corrcoef(a, b)[0, 1])
    if nome == "H3":
        return m([x["r"] for d in dias for x in d if x["acima"]]) - m([x["r"] for d in dias for x in d if not x["acima"]])
    if nome == "H4":
        al = np.array([np.mean([x["alvo"] for x in d]) for d in dias])
        bh = np.array([np.mean([x["r"] for x in d]) for d in dias])
        return float((al.mean() / al.std() - bh.mean() / bh.std()) * 365 ** 0.5)
    if nome == "H5":
        v = [x["r"] - 0.003 for d in dias for x in d if x["choque"]]
        return m(v)
    return m([x["r"] for d in dias for x in d if x["fds"]]) - m([x["r"] for d in dias for x in d if not x["fds"]])


def bootstrap_p(nome, dias, reps=2000, bloco=20, semente=24):
    rng = np.random.default_rng(semente)
    n, obs = len(dias), estat(nome, dias)
    vals = []
    for _ in range(reps):
        ini = rng.integers(0, n - bloco, n // bloco + 1)
        vals.append(estat(nome, [dias[j] for i in ini for j in range(i, i + bloco)][:n]))
    v = np.array(vals)
    p = 2 * min((v <= 0).mean(), (v >= 0).mean())
    return obs, float(min(1.0, max(p, 1 / reps))), [float(np.quantile(v, .025)), float(np.quantile(v, .975))]


def holm(ps):
    ordem, ac, out = sorted(ps, key=ps.get), 0.0, {}
    for i, k in enumerate(ordem):
        ac = max(ac, min(1.0, (len(ps) - i) * ps[k]))
        out[k] = ac
    return out


def rodar(pasta: Path) -> dict:
    dados = {s: serie(AH.ler(pasta, s)) for s in AH.ATIVOS}                     # AH.ler recusa dados do período reservado
    todos = cesta(dados)
    partes = {"desenvolvimento": [d for t, d in todos if t < AH.VALIDACAO], "validacao": [d for t, d in todos if t >= AH.VALIDACAO]}
    res = {h: {"texto": HIPOTESES[h]} for h in HIPOTESES}
    for nome, dias in partes.items():
        brutos = {h: bootstrap_p(h, dias) for h in HIPOTESES}
        aj = holm({h: brutos[h][1] for h in brutos})
        for h, (obs, p, ic) in brutos.items():
            res[h][nome] = {"estatistica": obs, "ic95": ic, "p": p, "p_holm": aj[h]}
    for h, x in res.items():
        d, v = x["desenvolvimento"], x["validacao"]
        sinal_esperado = h != "H2" and h != "H6"
        x["veredito"] = "sustentada (exploratória)" if v["p_holm"] < 0.05 and np.sign(v["estatistica"]) == np.sign(d["estatistica"]) and (v["estatistica"] > 0 or not sinal_esperado) else "rejeitada ou não demonstrada"
    anos = {}
    for t, d in todos:
        anos.setdefault(AH.R._data(t)[:4], []).append(float(np.mean([x["r"] for x in d])))
    regimes = {a: {"dias": len(v), "retorno_cesta": float(np.prod(1 + np.array(v)) - 1), "volatilidade_anual": float(np.std(v) * 365 ** 0.5)} for a, v in anos.items()}
    return {"aviso": "exploratório; dados já examinados antes; não é evidência de rentabilidade", "regimes_por_ano": regimes, "hipoteses": res}


if __name__ == "__main__":
    out = rodar(Path(sys.argv[1]))
    (Path(__file__).parent / "RESULTADO_HIPOTESES.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out["regimes_por_ano"]))
    for h, x in out["hipoteses"].items():
        print(h, x["veredito"], {k: (round(x[k]["estatistica"], 4), round(x[k]["p_holm"], 3)) for k in ("desenvolvimento", "validacao")})
