"""Testes de cointegração (diagnóstico estatístico).

Não constitui evidência de retorno após custos. Uso exclusivo para pesquisa e
diagnóstico de relações de longo prazo entre séries I(1).

Implementação:
- Engle-Granger: usa statsmodels.tsa.stattools.coint (p-valor e valores críticos
  corretos para cointegração). O ADF convencional dos resíduos NÃO é usado para p-valor.
- Johansen: wrapper de statsmodels.tsa.vector_ar.vecm.coint_johansen.
  Resultado depende de termos determinísticos (det_order) e número de defasagens
  (k_ar_diff).

Referências:
- Engle & Granger (1987)
- Johansen (1988, 1991)

Simulação apenas. Não entra no fluxo de decisões de trading.
Caminhos CPCV que compartilham dados são dependentes; não tratar testes como independentes.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np
from statsmodels.tsa.stattools import coint
from statsmodels.tsa.vector_ar.vecm import coint_johansen


def engle_granger(
    y: Sequence[float],
    x: Sequence[float],
    trend: str = "c",
    autolag: str = "aic",
    maxlag: int | None = None,
) -> dict:
    """Teste de cointegração de Engle-Granger (two-step).

    H0: não há cointegração.
    Usa statsmodels.tsa.stattools.coint para estatística, p-valor e valores críticos.
    O p-valor do ADF convencional nos resíduos NÃO é utilizado.

    Args:
        y, x: Séries I(1) candidatas.
        trend: 'c' (constante), 'ct' (constante + tendência), 'n' (nenhum).
        autolag: critério de lag para o ADF residual ('aic', 'bic', etc.).
    """
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.asarray(x, dtype=float)
    if len(y_arr) < 20 or len(x_arr) < 20 or len(y_arr) != len(x_arr):
        return {"error": "séries curtas ou de tamanhos diferentes"}

    # statsmodels.coint retorna (stat, pvalue, crit_values)
    stat, pvalue, crit = coint(
        y_arr, x_arr, trend=trend, method="aeg", autolag=autolag, maxlag=maxlag
    )

    return {
        "test": "Engle-Granger",
        "statistic": float(stat),
        "pvalue": float(pvalue),
        "critical_values": {
            "1%": float(crit[0]),
            "5%": float(crit[1]),
            "10%": float(crit[2]),
        },
        "reject_no_cointegration_5pct": float(pvalue) < 0.05,
        "trend": trend,
        "note": (
            "p-valor e valores críticos provenientes de statsmodels.coint "
            "(distribuição correta para resíduos de cointegração). "
            "Não usar p-valor de ADF convencional."
        ),
        "diagnostic_only": True,
    }


def johansen(
    series: Sequence[Sequence[float]],
    det_order: int = 0,
    k_ar_diff: int = 1,
) -> dict:
    """Teste de cointegração de Johansen.

    H0: rank de cointegração <= r.
    Resultado depende de:
    - det_order: -1 (sem constante), 0 (constante), 1 (constante + tendência linear).
    - k_ar_diff: número de defasagens nas diferenças (ordem do VAR em níveis - 1).

    Expõe estatísticas de traço (trace) e de autovalor máximo (max eigenvalue).
    """
    data = np.asarray(series, dtype=float)
    if data.ndim == 1:
        data = data.reshape(-1, 1)
    if data.shape[0] < data.shape[1] + 10:
        return {"error": "amostra insuficiente para Johansen"}

    result = coint_johansen(data, det_order=det_order, k_ar_diff=k_ar_diff)

    # lr1 = trace statistics, lr2 = max eigenvalue statistics
    # cvt / cvm = critical values for trace / max-eig
    return {
        "test": "Johansen",
        "trace_statistics": result.lr1.tolist(),
        "max_eigenvalue_statistics": result.lr2.tolist(),
        "trace_critical_values": result.cvt.tolist(),
        "max_eigenvalue_critical_values": result.cvm.tolist(),
        "eigenvalues": result.eig.tolist(),
        "det_order": det_order,
        "k_ar_diff": k_ar_diff,
        "nobs": int(result.nobs) if hasattr(result, "nobs") else data.shape[0],
        "note": (
            "Resultado sensível a det_order e k_ar_diff. "
            "Seleção de lags deve ser justificada (AIC/BIC do VAR). "
            "Diagnóstico estatístico apenas."
        ),
        "diagnostic_only": True,
    }


def estimate_hedge_ratio(
    y: Sequence[float],
    x: Sequence[float],
    add_constant: bool = True,
) -> dict:
    """Estima hedge ratio via OLS (passo 1 de Engle-Granger).

    Uso: apenas em amostra de treino. Não reestimar em janelas futuras
    sem controle explícito de múltiplas comparações.
    """
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.asarray(x, dtype=float)
    n = len(y_arr)
    if n < 10 or len(x_arr) != n:
        return {"error": "dados insuficientes"}

    if add_constant:
        X = np.column_stack([np.ones(n), x_arr])
    else:
        X = x_arr.reshape(-1, 1)

    beta, residuals, _, _ = np.linalg.lstsq(X, y_arr, rcond=None)
    hedge = float(beta[-1])
    intercept = float(beta[0]) if add_constant else 0.0

    return {
        "hedge_ratio": hedge,
        "intercept": intercept,
        "residuals": residuals.tolist() if residuals.size else [],
        "nobs": n,
        "note": "Estimar apenas no treino. Avaliar estabilidade out-of-sample separadamente.",
    }
