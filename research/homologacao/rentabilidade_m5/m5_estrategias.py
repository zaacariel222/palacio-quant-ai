"""Hipóteses M5-2, M5-3 e M5-4 (parâmetros CONGELADOS em PRE_REGISTRO_M5.md). Todas usam só dados até o fechamento do dia d
(sem vazamento); alvo[d] é executado na abertura de d+1 pelo motor `bf_motor` (importado, não copiado)."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "baixa_frequencia"))
import bf_estrategias as E  # noqa: E402

JANELA_VWM = 30            # M5-2
JANELA_MOM = 30            # M5-3 (tendência)
JANELA_REV = 5             # M5-3 (reversão de curto prazo)
PESO_MOM = 0.5
PESO_REV = 0.5
LIMIAR_FUNDING = 0.0003    # M5-4: 0,03% por liquidação de 8 h
JANELA_FUNDING_DIAS = 7
MIN_LIQUIDACOES = 18       # de 21
DIA = 86_400_000


def vwm30(c, v, L=JANELA_VWM):
    """Média dos retornos diários dos últimos L dias ponderada pelo volume do dia. Definida para d >= L (NaN antes)."""
    c = np.asarray(c, float)
    v = np.asarray(v, float)
    n = len(c)
    out = np.full(n, np.nan)
    if n > L:
        r = c[1:] / c[:-1] - 1
        num = np.lib.stride_tricks.sliding_window_view(r * v[1:], L).sum(axis=1)
        den = np.lib.stride_tricks.sliding_window_view(v[1:], L).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[L:] = np.where(den > 0, num / den, np.nan)
    return out


def alvo_m52(c, v):
    return np.where(np.nan_to_num(vwm30(c, v), nan=-1.0) > 0, 1.0, 0.0)


def sinais_m53(c):
    r30 = E.retorno_janela(c, JANELA_MOM)
    r5 = E.retorno_janela(c, JANELA_REV)
    ok = ~np.isnan(r30)
    smom = np.where(ok & (np.nan_to_num(r30, nan=-1.0) > 0), 1.0, 0.0)
    srev = np.where(ok & (np.nan_to_num(r5, nan=1.0) < 0), 1.0, 0.0)
    return smom, srev, ok


def alvo_m53(c):
    smom, srev, ok = sinais_m53(c)
    return np.where(ok, PESO_MOM * smom + PESO_REV * srev, 0.0)


def correlacao_sinais(c) -> float:
    """Correlação de Pearson (diagnóstico declarado) entre s_mom e s_rev nos dias com 30 retornos."""
    smom, srev, ok = sinais_m53(c)
    a, b = smom[ok], srev[ok]
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def fm7(t, ft, fr):
    """Média das taxas de funding das liquidações com fundingTime em [t_d + 1 dia - 7 dias, t_d + 1 dia): estritamente antes do fechamento
    do dia d. NaN se houver menos de 18 liquidações."""
    t = np.asarray(t, np.int64)
    order = np.argsort(ft, kind="stable")
    ft = np.asarray(ft, np.int64)[order]
    fr = np.asarray(fr, float)[order]
    cs = np.concatenate([[0.0], np.cumsum(fr)])
    hi = t + DIA
    lo = hi - JANELA_FUNDING_DIAS * DIA
    a = np.searchsorted(ft, lo, side="left")
    b = np.searchsorted(ft, hi, side="left")
    cnt = b - a
    with np.errstate(divide="ignore", invalid="ignore"):
        m = (cs[b] - cs[a]) / np.maximum(cnt, 1)
    return np.where(cnt >= MIN_LIQUIDACOES, m, np.nan)


def alvo_m54(c, fm):
    """H-LF1 com bloqueio quando o funding médio de 7 dias excede o limiar (crowding). Funding ausente (NaN) não bloqueia."""
    base = E.alvo_lf1(c)
    fm = np.asarray(fm, float)
    bloqueia = (~np.isnan(fm)) & (np.nan_to_num(fm, nan=0.0) > LIMIAR_FUNDING)
    return np.where(bloqueia, 0.0, base)
