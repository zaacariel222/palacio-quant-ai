"""Motor comum de liquidação (Parte 2): mesmo capital, dados, custos, restrições e arredondamento para as arquiteturas A-G.

Convenção: índices de vela (grade horária do ativo). Entrada na ABERTURA da vela e (preço de referência p_in), saída na abertura da vela x
(p_out); x == n (fim dos dados) = liquidação no fechamento da última vela, com custo de saída. Slippage e taxa por lado sobre o preço de
referência (preço executado = ref*(1±slip); taxa = 0,10% do nocional executado). Quantidade arredondada PARA BAIXO ao passo; ordem recusada
abaixo do nocional mínimo ou sem caixa/limite. Limites de config/risk_limits.yaml: 10% por ativo, 30% total, 3 posições, 1 por ativo.
"""
from __future__ import annotations

import math

import numpy as np

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "controladoria"))
from fc_constantes import SLIP_SIMULADOR_LADO as SLIP, TAXA_LADO as TAXA  # noqa: E402  (definicao unica dos custos)
PASSO = {"BTCUSDT": 0.00001, "ETHUSDT": 0.0001}      # NÃO VERIFICADO (valores da corretora vêm em tempo de execução)
LIMITE_ATIVO, LIMITE_TOTAL, MAX_POS = 0.10, 0.30, 3
EPS = 1e-9


def _qtd_piso(valor, preco, passo):
    return math.floor(valor / preco / passo + EPS) * passo


def liquidar(trades, velas, s0, capital, frac, min_notional=5.0, politica="rejeitar", limites=True, serie=True, passo=None):
    """trades: lista de dicts {ativo,e,x,p_in,p_out[,qtd][,frac]}. Devolve métricas e (opcional) série horária de patrimônio/exposição."""
    passo = passo or PASSO
    n_g = len(velas["BTCUSDT"]["c"])
    T = n_g - s0
    ordem = sorted(range(len(trades)), key=lambda i: (trades[i]["e"], trades[i]["ativo"]))
    abertas = []                      # (x, idx_exec)
    exec_ = []                        # dicts executados
    realizado = 0.0
    rejeitadas = {"minimo": 0, "caixa": 0, "limite": 0, "quantidade_zero": 0}
    for i in ordem:
        t = trades[i]
        e = t["e"]
        vivas = []
        for (x, k) in abertas:
            if x <= e:
                realizado += exec_[k]["net"]
            else:
                vivas.append((x, k))
        abertas = vivas
        eq_r = capital + realizado
        fill_in = t["p_in"] * (1 + SLIP)
        if "qtd" in t:
            q = t["qtd"]
        else:
            alvo_v = (t.get("frac", frac)) * eq_r
            ps = passo[t["ativo"]]
            q = _qtd_piso(alvo_v, fill_in, ps)
            if q < ps - EPS:
                q = 0.0
            if q * t["p_in"] < min_notional - EPS:
                if politica == "piso":
                    q = math.ceil(min_notional / t["p_in"] / ps - EPS) * ps
                    if q * fill_in > LIMITE_ATIVO * eq_r + EPS:
                        rejeitadas["minimo"] += 1
                        continue
                else:
                    rejeitadas["minimo" if q > 0 else "quantidade_zero"] += 1
                    continue
            nov = q * fill_in
            investido = sum(exec_[k]["custo_in"] for (_, k) in abertas)
            if limites:
                if len(abertas) >= MAX_POS or any(exec_[k]["ativo"] == t["ativo"] for (_, k) in abertas):
                    rejeitadas["limite"] += 1
                    continue
                if (nov > LIMITE_ATIVO * eq_r + EPS) or (investido + nov > LIMITE_TOTAL * eq_r + EPS):
                    rejeitadas["limite"] += 1
                    continue
            if nov * (1 + TAXA) > eq_r - investido + EPS:
                rejeitadas["caixa"] += 1
                continue
        fill_out = t["p_out"] * (1 - SLIP)
        fee_in, fee_out = TAXA * q * fill_in, TAXA * q * fill_out
        net = q * (fill_out - fill_in) - fee_in - fee_out
        gross = q * (t["p_out"] - t["p_in"])
        exec_.append({"ativo": t["ativo"], "e": e, "x": t["x"], "q": q, "fill_in": fill_in, "fee_in": fee_in, "custo_in": q * fill_in + fee_in,
                      "net": net, "gross": gross, "custos": gross - net, "nocional": q * t["p_in"]})
        abertas.append((t["x"], len(exec_) - 1))
    net_tot = sum(z["net"] for z in exec_)
    gross_tot = sum(z["gross"] for z in exec_)
    out = {"liquido_usd": net_tot, "bruto_usd": gross_tot, "custos_usd": gross_tot - net_tot, "n_operacoes": len(exec_), "n_ordens": 2 * len(exec_),
           "recusadas": rejeitadas, "n_recusadas": int(sum(rejeitadas.values())), "retorno_liquido_pct": 100 * net_tot / capital,
           "nocional_total_negociado_usd": sum(z["nocional"] for z in exec_) * 2}
    if serie:
        eq = np.full(T, float(capital))
        expo = np.zeros(T)
        for z in exec_:
            v = velas[z["ativo"]]
            a, b = max(z["e"] - s0, 0), min(z["x"] - s0, T)
            if b > a:
                eq[a:b] += z["q"] * (v["c"][a + s0:b + s0] - z["fill_in"]) - z["fee_in"]
                expo[a:b] += z["q"] * v["c"][a + s0:b + s0]
            if z["x"] - s0 < T:
                eq[max(z["x"] - s0, 0):] += z["net"] - (0.0)  # realizado a partir da vela de saída
        # posições liquidadas no fim: patrimônio final já contém o custo de saída
        eq[T - 1] = capital + net_tot
        pico = np.maximum.accumulate(eq)
        out["queda_maxima_pct"] = float(100 * np.max((pico - eq) / pico))
        out["exposicao_media_pct"] = float(100 * np.mean(expo / eq))
        out["patrimonio_final"] = float(eq[-1])
        out["_eq"] = eq
    return out


def pnl_diario(eq, capital):
    d = eq[23::24]
    return np.diff(np.concatenate(([capital], d)))


def ic_bloco(pnl_d, capital, reps=2000, seed=20261226, bloco=7):
    D = len(pnl_d)
    nb = math.ceil(D / bloco)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, max(D - bloco, 0) + 1, size=(reps, nb))
    idx = (starts[:, :, None] + np.arange(bloco)).reshape(reps, -1)[:, :D]
    s = pnl_d[np.minimum(idx, D - 1)].sum(axis=1) / capital * 100
    return [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]


# ---------------------------------------------------------------- geradores de trades
def trades_A(ops):
    return [{"ativo": o["ativo"], "e": o["e"], "x": o["x"], "p_in": o["preco_ref_entrada"], "p_out": o["preco_ref_saida"]} for o in ops]


def trades_A_qtd_registro(ops):
    return [{**t, "qtd": o["quantidade"]} for t, o in zip(trades_A(ops), ops)]


def _sma(c, w):
    cs = np.concatenate(([0.0], np.cumsum(c)))
    out = np.full(len(c), np.nan)
    out[w - 1:] = (cs[w:] - cs[:-w]) / w
    return out


def trades_C(velas, s0, stop=0.03, alvo=0.06, cool=4):
    """Núcleo mínimo pré-declarado: SMA10>SMA30 (fechamentos até e-1); saída: SMA10<SMA30, stop -3% ou alvo +6% no fechamento; saída na abertura seguinte."""
    out = []
    for a, v in velas.items():
        n = len(v["c"])
        s10, s30 = _sma(v["c"], 10), _sma(v["c"], 30)
        pos, p_in, last_x = None, 0.0, -10**9
        e = None
        for i in range(s0, n):
            if pos is not None:
                j = i - 1
                if v["c"][j] <= p_in * (1 - stop) or v["c"][j] >= p_in * (1 + alvo) or s10[j] < s30[j]:
                    out.append({"ativo": a, "e": e, "x": i, "p_in": p_in, "p_out": v["o"][i]})
                    pos, last_x = None, i
            if pos is None and s10[i - 1] > s30[i - 1] and i - last_x >= cool:
                pos, p_in, e = True, v["o"][i], i
        if pos is not None:
            out.append({"ativo": a, "e": e, "x": n, "p_in": p_in, "p_out": v["c"][n - 1]})
    return out


def trades_D(velas, s0, dias=30):
    """TSMOM 30 d: à 00:00Z, comprado se fech(i-1) > fech(i-1-24*dias)."""
    assert s0 - 1 - 24 * dias >= 0, "historico insuficiente (indice negativo leria o fim da serie)"
    out = []
    for a, v in velas.items():
        n = len(v["c"])
        pos, p_in, e = False, 0.0, None
        for i in range(s0, n):
            if (i - s0) % 24 != 0:
                continue
            sinal = v["c"][i - 1] > v["c"][i - 1 - 24 * dias]
            if sinal and not pos:
                pos, p_in, e = True, v["o"][i], i
            elif not sinal and pos:
                out.append({"ativo": a, "e": e, "x": i, "p_in": p_in, "p_out": v["o"][i]})
                pos = False
        if pos:
            out.append({"ativo": a, "e": e, "x": n, "p_in": p_in, "p_out": v["c"][n - 1]})
    return out


def trades_E(velas, s0):
    return [{"ativo": a, "e": s0, "x": len(v["c"]), "p_in": v["o"][s0], "p_out": v["c"][-1]} for a, v in velas.items()]


def sorteios_G(ops, velas, s0, n_draws=1000, seed=20261225):
    """Controle aleatório causal: por ativo, as MESMAS durações de A em ordem embaralhada, posicionadas de modo uniforme e sem sobreposição
    (como A, 1 posição por ativo) dentro do período. Só usa o calendário; nenhum preço decide nada. Giro e exposição iguais aos de A."""
    rng = np.random.default_rng(seed)
    n = len(velas["BTCUSDT"]["c"])
    por_ativo = {a: [o["x"] - o["e"] for o in ops if o["ativo"] == a] for a in velas}
    for _ in range(n_draws):
        tr = []
        for a, durs in por_ativo.items():
            d = np.array(durs)
            d = d[rng.permutation(len(d))]
            livre = (n - 1 - s0) - int(d.sum())
            cortes = np.sort(rng.integers(0, livre + 1, size=len(d)))
            ini = s0 + cortes + np.concatenate(([0], np.cumsum(d)[:-1]))
            ov = velas[a]["o"]
            for e, du in zip(ini, d):
                e, x = int(e), int(e + du)
                tr.append({"ativo": a, "e": e, "x": x, "p_in": float(ov[e]), "p_out": float(ov[x])})
        yield tr
