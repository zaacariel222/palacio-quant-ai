"""Laboratório isolado de fontes históricas (M9 missão 6). Só leitura de arquivos já baixados (fora do git); sem rede aqui.

Pergunta pré-declarada: a taxa de funding (informação NOVA) melhora a identificação de RISCO nas próximas 24 h além da volatilidade passada?
Evento de risco = queda máxima >= LIMIAR_QUEDA do fechamento em t até a mínima das 24 velas seguintes. Decisão a cada liquidação de funding t.
Features só com informação disponível em t: funding de t e dos 90 eventos anteriores (z-score) e a volatilidade realizada das 24 velas com abertura < t.
Teste temporal: ajuste da regressão logística SÓ no treino (até 2025-12-31); AUC no teste (2026-01-01 em diante); IC por bootstrap em blocos semanais;
3 hipóteses, Holm. Resultado = EXPLORATÓRIO (a janela já era conhecida), um ativo, um regime de 21 meses: não é prova de utilidade."""
from __future__ import annotations

import math
import random
from datetime import datetime, timezone

import numpy as np

from palacio.cognicao.metricas import holm

CORTE_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
FIM_TREINO_MS = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
H = 3_600_000
LIMIAR_QUEDA = 0.03
JANELA_Z = 90


class VazamentoError(Exception):
    pass


def cortar(registros, chave="t"):
    """Corte duro: nada com data >= 2026-12-16 entra."""
    return [r for r in registros if r[chave] < CORTE_MS]


def features_em(t_ms, funding, velas_ate_t):
    """Só dados anteriores/iguais a t. funding: lista [(tempo_ms, taxa)] ordenada; velas_ate_t: [(abertura_ms, o,h,l,c)] com abertura < t."""
    if any(v[0] >= t_ms for v in velas_ate_t):
        raise VazamentoError("vela com abertura >= t usada em feature")
    passado = [f for f in funding if f[0] <= t_ms]
    if len(passado) < JANELA_Z + 1:
        return None
    atual, hist = passado[-1][1], [f[1] for f in passado[-JANELA_Z - 1:-1]]
    sd = float(np.std(hist))
    z = (atual - float(np.mean(hist))) / sd if sd > 0 else 0.0
    ult = velas_ate_t[-24:]
    if len(ult) < 24:
        return None
    ret = [math.log(b[4] / a[4]) for a, b in zip(ult, ult[1:])]
    return {"vol24": float(np.std(ret)), "z": z, "abs_z": abs(z), "nivel": atual}


def montar(funding, velas):
    """Devolve linhas {t, x(features), y} usando índice por abertura. velas: [(abertura, o,h,l,c)] ordenadas e já cortadas."""
    idx = {v[0]: i for i, v in enumerate(velas)}
    linhas = []
    for t, _ in funding:
        t_h = (t // H) * H                                   # a liquidação ocorre na hora cheia (com milissegundos de atraso)
        if t_h not in idx:
            continue
        i = idx[t_h]
        if i < 30 or i + 24 >= len(velas):
            continue
        f = features_em(t_h, funding, velas[i - 30:i])
        if f is None:
            continue
        ref = velas[i - 1][4]
        minimo = min(v[3] for v in velas[i:i + 24])
        linhas.append({"t": t_h, **f, "y": int((ref - minimo) / ref >= LIMIAR_QUEDA)})
    return linhas


def auc(y, s) -> float:
    y, s = np.asarray(y), np.asarray(s)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ordem = np.argsort(np.concatenate([pos, neg]), kind="mergesort")
    ranks = np.empty(len(ordem))
    ranks[ordem] = np.arange(1, len(ordem) + 1)
    todos = np.concatenate([pos, neg])
    for v in np.unique(todos):                               # empates: posto médio
        m = todos == v
        if m.sum() > 1:
            ranks[m] = ranks[m].mean()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def _logit(X, y, l2=1.0, it=400, lr=0.1):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]
    w = np.zeros(Z.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-Z @ w))
        w -= lr * (Z.T @ (p - y) / len(y) + l2 * np.r_[0, w[1:]] / len(y))
    return lambda Xn: 1 / (1 + np.exp(-np.c_[np.ones(len(Xn)), (Xn - mu) / sd] @ w))


def avaliar(linhas, reps=1500, semente=20261221) -> dict:
    tr = [l for l in linhas if l["t"] < FIM_TREINO_MS]
    te = [l for l in linhas if l["t"] >= FIM_TREINO_MS]
    if min(len(tr), len(te)) < 100 or sum(l["y"] for l in tr) < 10 or sum(l["y"] for l in te) < 10:
        return {"estado": "insuficiente", "n_treino": len(tr), "n_teste": len(te)}
    def X(ls, cols):
        return np.array([[l[c] for c in cols] for l in ls])
    ytr, yte = np.array([l["y"] for l in tr]), np.array([l["y"] for l in te])
    base = ["vol24"]
    variantes = {"abs_z": base + ["abs_z"], "z_assinado": base + ["z"], "nivel_funding": base + ["nivel"]}
    m0 = _logit(X(tr, base), ytr)
    s0 = m0(X(te, base))
    a0 = auc(yte, s0)
    sem = np.array([l["t"] // (7 * 24 * H) for l in te])
    blocos = sorted(set(sem.tolist()))
    por_bloco = {b: np.where(sem == b)[0] for b in blocos}
    rng = random.Random(semente)
    saidas, ps = {}, {}
    amostras = [np.concatenate([por_bloco[rng.choice(blocos)] for _ in blocos]) for _ in range(reps)]
    for nome, cols in variantes.items():
        s1 = _logit(X(tr, cols), ytr)(X(te, cols))
        d = auc(yte, s1) - a0
        bs = []
        for ix in amostras:
            if yte[ix].min() == yte[ix].max():
                continue
            bs.append(auc(yte[ix], s1[ix]) - auc(yte[ix], s0[ix]))
        bs.sort()
        p = min(1.0, 2 * min(sum(1 for x in bs if x <= 0), sum(1 for x in bs if x >= 0)) / max(len(bs), 1))
        saidas[nome] = {"auc_baseline_vol": round(a0, 4), "auc_com_funding": round(auc(yte, s1), 4), "dif": round(d, 4), "ic95_bloco_semanal": (round(bs[int(0.025 * len(bs))], 4), round(bs[int(0.975 * len(bs))], 4)), "p_bootstrap": round(p, 4)}
        ps[nome] = p
    aj = holm(ps)
    for k in saidas:
        saidas[k]["p_holm"] = round(aj[k], 4)
        saidas[k]["veredito"] = "MELHORA_NAO_DEMONSTRADA" if aj[k] >= 0.05 or saidas[k]["dif"] <= 0 else "MELHORA_NO_TESTE (exploratório)"
    return {"estado": "ok", "n_treino": len(tr), "n_teste": len(te), "eventos_treino": int(ytr.sum()), "eventos_teste": int(yte.sum()), "taxa_evento_teste": round(float(yte.mean()), 4), "hipoteses": saidas,
            "rotulo": "EXPLORATÓRIO: um ativo, janela já conhecida, 3 hipóteses com Holm, eventos sobrepostos tratados por bootstrap em blocos semanais"}
