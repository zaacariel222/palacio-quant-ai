"""Revisão da estimativa de ~10,5 anos para demonstrar rentabilidade. Aritmética + momentos amostrais dos retornos diários (descritivos).
NÃO testa estratégia, NÃO usa dados >= 2026-12-15 (corte). Dados locais fora do git: variável PALACIO_DADOS_1D (pasta com BTCUSDT_1d.csv).
Uso: PALACIO_DADOS_1D=... python research/homologacao/revisao_estimativa.py  -> docs/homologacao/dados/revisao_estimativa.json"""
from __future__ import annotations

import csv
import json
import os
from math import e, sqrt
from pathlib import Path
from statistics import NormalDist, mean, pstdev

N = NormalDist()
RAIZ = Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "revisao_estimativa.json"
CORTE_MS = 1797206400000          # 2026-12-14 00:00 UTC: último candle diário FECHADO usado
EULER = 0.5772156649015329


def anos_iid(sr: float, alpha: float, poder: float = 0.8) -> float:
    """T = ((z_{1-alpha} + z_{poder}) / SR)^2, SR anual, retornos i.i.d. normais, variância de SR^ = 1/T (ignora o termo SR^2/2)."""
    return ((N.inv_cdf(1 - alpha) + N.inv_cdf(poder)) / sr) ** 2


def anos_mertens(sr: float, alpha: float, assim: float, curt: float, poder: float = 0.8) -> float:
    """Variância de SR^ (Mertens 2002; Opdyke 2007) em unidade periódica: (1 - g3 SR + (g4-1)/4 SR^2)/T_periodos; convertido para anos
    (SR_per = SR_anual/raiz(365)). Resolve T: raiz(T_per) = (z_a + z_b) * raiz(1 - g3 SR_p + (g4-1)/4 SR_p^2) / SR_p."""
    srp = sr / sqrt(365)
    var = 1 - assim * srp + (curt - 1) / 4 * srp ** 2
    t_per = ((N.inv_cdf(1 - alpha) + N.inv_cdf(poder)) * sqrt(var) / srp) ** 2
    return t_per / 365


def fator_autocorrelacao(rho1: float, q: int = 1) -> float:
    """Inflação da variância do Sharpe por autocorrelação (Lo 2002, caso AR(1) truncado em q=1): 1 + 2 rho1 (aproximação; só para o lag 1)."""
    return 1 + 2 * rho1


def sr_minimo_detectavel(anos: float, alpha: float, poder: float = 0.8) -> float:
    return (N.inv_cdf(1 - alpha) + N.inv_cdf(poder)) / sqrt(anos)


def sr0_melhor_de_n(n: int, anos: float) -> float:
    if n < 2:
        return 0.0
    return sqrt(1 / anos) * ((1 - EULER) * N.inv_cdf(1 - 1 / n) + EULER * N.inv_cdf(1 - 1 / (n * e)))


def n_efetivo(n_ativos: int, rho_medio: float) -> float:
    """Ativos correlacionados valem menos que ativos independentes: N_ef = N / (1 + (N-1) rho). Aproximação para portfólio igualmente ponderado."""
    return n_ativos / (1 + (n_ativos - 1) * rho_medio)


def momentos(caminho: Path) -> dict:
    with caminho.open() as f:
        linhas = [(int(r[0]), float(r[4])) for r in csv.reader(f) if r and r[0].isdigit()]
    linhas = [x for x in linhas if x[0] <= CORTE_MS]
    ret = [b[1] / a[1] - 1 for a, b in zip(linhas, linhas[1:])]
    m, s = mean(ret), pstdev(ret)
    z = [(x - m) / s for x in ret]
    n = len(z)
    rho1 = sum(a * b for a, b in zip(z, z[1:])) / (n - 1)
    return {"n_dias": n, "anos": round(n / 365, 2), "primeiro_dia_ms": linhas[0][0], "ultimo_dia_ms": linhas[-1][0],
            "assimetria": round(sum(x ** 3 for x in z) / n, 3), "curtose": round(sum(x ** 4 for x in z) / n, 3),
            "autocorr_lag1": round(rho1, 4)}


def gerar(pasta: Path | None) -> dict:
    a05, a_holm = 0.05, 0.05 / 6
    out = {"formula": "T_anos = ((z_{1-alpha} + z_{poder}) / SR_anual)^2   (retornos i.i.d. normais; poder 80%)",
           "origem_do_10_5": {"sr": 1.0, "alpha": "0,05/6 (Holm, 6 testes, unilateral)", "anos": round(anos_iid(1.0, a_holm), 2)},
           "hipoteses": ["retornos diários i.i.d.", "Sharpe verdadeiro constante (estacionariedade)", "normalidade (sem caudas pesadas)",
                         "teste unilateral H0: SR = 0", "poder 80%", "sem custo de seleção entre estratégias (esse vem do Sharpe deflacionado)"],
           "tabela_anos_iid": {f"SR={s}": {"alpha_0,05": round(anos_iid(s, a05), 2), "alpha_Holm6": round(anos_iid(s, a_holm), 2)}
                               for s in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)}}
    hist = {}
    if pasta:
        for ativo in ("BTCUSDT", "ETHUSDT"):
            p = pasta / f"{ativo}_1d.csv"
            if p.exists():
                hist[ativo] = momentos(p)
    out["momentos_amostrais_retornos_diarios_buy_hold"] = hist or "NÃO VERIFICADO (dados locais não informados)"
    anos_disp = min((h["anos"] for h in hist.values()), default=None)
    if hist:
        h = hist["BTCUSDT"]
        out["com_caudas_e_autocorrelacao_BTC"] = {
            f"SR={s}": {"anos_mertens_holm6": round(anos_mertens(s, a_holm, h["assimetria"], h["curtose"]), 2),
                        "anos_mertens_e_autocorr_holm6": round(anos_mertens(s, a_holm, h["assimetria"], h["curtose"]) * max(1.0, fator_autocorrelacao(h["autocorr_lag1"])), 2)}
            for s in (0.5, 1.0, 1.5, 2.0)}
    if anos_disp:
        out["historico_local_anos"] = anos_disp
        out["sharpe_minimo_detectavel_com_historico_local"] = {k: round(sr_minimo_detectavel(anos_disp, a), 2) for k, a in (("alpha_0,05", a05), ("alpha_Holm6", a_holm))}
    out["sharpe_a_superar_por_acaso_do_melhor_de_N"] = {f"N={n}|{d}anos": round(sr0_melhor_de_n(n, d), 2) for n in (6, 145, 300) for d in (0.5, 2, 8)}
    out["correlacao_entre_ativos"] = {f"{k}_ativos_rho_{r}": round(n_efetivo(k, r), 2) for k in (2, 8) for r in (0.5, 0.7, 0.85)}
    out["o_que_NAO_reduz_o_tempo"] = ["aumentar a frequência dos dados (a precisão do Sharpe depende dos ANOS, não do nº de candles: a variância de SR^ é ~ 1/T_anos)",
                                      "empilhar ativos muito correlacionados (BTC/ETH: ver n_efetivo)", "afrouxar alpha, poder ou o número de testes declarados"]
    out["alternativas_legitimas"] = ["usar TODA a história pública disponível (a local já cobre 2019-2026; fontes anteriores a 2017 são outro mercado: NÃO VERIFICADO)",
                                     "testar efeitos MAIORES (Sharpe >= ~1,15 já é detectável com ~8 anos)", "testes sequenciais (SPRT/alpha-spending) para PARAR cedo se o efeito for grande, mantendo o erro tipo I",
                                     "modelo hierárquico/bayesiano com a priori cética (encolhe o Sharpe observado; não aprova mais rápido)",
                                     "estratificar por regime sem somar p-valores: cada regime tem T menor, logo menos poder",
                                     "painel de ativos com N_efetivo declarado, sem contar ativos correlacionados como independentes",
                                     "testar também no período prospectivo reservado (único dado realmente limpo), acumulando o tempo"]
    return out


if __name__ == "__main__":
    pasta = os.environ.get("PALACIO_DADOS_1D")
    r = gerar(Path(pasta) if pasta else None)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))
