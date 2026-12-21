"""Quanto tempo de dados é preciso para distinguir uma estratégia do acaso (aritmética determinística, sem dados de mercado).

Nenhum dado financeiro é lido. Fórmulas: Bailey e López de Prado (2014) para o Sharpe máximo esperado entre N tentativas e o
Sharpe deflacionado (texto integral do artigo aberto na biblioteca de conhecimento, fonte S15); erro-padrão do Sharpe com retornos
independentes e identicamente distribuídos (aproximação; autocorrelação e caudas pesadas aumentam o erro, então o tempo real é MAIOR).

Uso: python research/homologacao/amostra_minima.py   (grava docs/homologacao/dados/amostra_minima_hipoteses.json)
"""
from __future__ import annotations

import json
from math import e, exp, sqrt
from pathlib import Path
from statistics import NormalDist

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "amostra_minima_hipoteses.json"
N = NormalDist()
EULER = 0.5772156649015329


def anos_para_detectar(sharpe_anual: float, alpha_unilateral: float, poder: float = 0.8) -> float:
    """Anos de dados para testar H0: Sharpe = 0 contra Sharpe verdadeiro dado (erro-padrão do Sharpe anual = 1/raiz(T), T em anos)."""
    return ((N.inv_cdf(1 - alpha_unilateral) + N.inv_cdf(poder)) / sharpe_anual) ** 2


def sharpe_maximo_esperado(n_tentativas: int, anos: float) -> float:
    """SR0 = raiz(V) * ((1-g) Phi^-1(1-1/N) + g Phi^-1(1-1/(N e))), com V = 1/T (Sharpe anual, T em anos) e g = Euler-Mascheroni.
    É o Sharpe anual que o MELHOR de N estratégias sem nenhuma vantagem alcançaria em média (limiar do Sharpe deflacionado)."""
    if n_tentativas < 2:
        return 0.0
    return sqrt(1 / anos) * ((1 - EULER) * N.inv_cdf(1 - 1 / n_tentativas) + EULER * N.inv_cdf(1 - 1 / (n_tentativas * e)))


def sharpe_deflacionado(sharpe_anual: float, anos: float, n_tentativas: int, assimetria: float = 0.0, curtose: float = 3.0) -> float:
    """Probabilidade DSR = Phi((SR - SR0) sqrt(T-1) / sqrt(1 - g3 SR + (g4-1)/4 SR^2)), tudo na frequência diária (T = nº de dias).
    O Sharpe é convertido para diário (SR_anual / raiz(365)); SR0 vem de sharpe_maximo_esperado."""
    dias = anos * 365
    sr_d = sharpe_anual / sqrt(365)
    sr0_d = sharpe_maximo_esperado(n_tentativas, anos) / sqrt(365)
    den = sqrt(1 - assimetria * sr_d + (curtose - 1) / 4 * sr_d ** 2)
    return N.cdf((sr_d - sr0_d) * sqrt(dias - 1) / den)


def tabela() -> dict:
    out = {"aviso": "Aritmética pura; premissa de retornos independentes. NÃO é resultado de mercado.", "n_testes_declarado_pre_registro": 136,
           "n_testes_com_novas_hipoteses": 142}
    alphas = {"alpha_0,05_unilateral": 0.05, "alpha_Holm_6_testes_0,0083": 0.05 / 6}
    out["anos_para_80pct_de_poder"] = {nome: {f"sharpe_{s}": round(anos_para_detectar(s, a), 2) for s in (0.5, 1.0, 1.5, 2.0, 3.0)} for nome, a in alphas.items()}
    out["sharpe_anual_minimo_para_superar_o_acaso_do_melhor_de_N"] = {
        f"N={n}": {f"{d} dias": round(sharpe_maximo_esperado(n, d / 365), 2) for d in (180, 365, 730, 1460)} for n in (6, 136, 142)}
    out["dsr_com_sharpe_observado_2_em_180_dias_N136"] = round(sharpe_deflacionado(2.0, 180 / 365, 136), 4)
    out["dsr_com_sharpe_observado_2_em_730_dias_N136"] = round(sharpe_deflacionado(2.0, 730 / 365, 136), 4)
    return out


if __name__ == "__main__":
    t = tabela()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(t, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(t, ensure_ascii=False, indent=1))
