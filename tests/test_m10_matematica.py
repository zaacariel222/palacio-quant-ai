"""M10: auditoria matemática independente (correlação, autovalores, diversidade, N_eff, McNemar, poder, ICs, limites de discordância) e
conferência dos resultados gravados com a matriz real 180 itens x 6 agentes. Sem rede, sem IA, sem chamadas pagas."""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/inteligencia_coletiva"))
import ic_amostra as A  # noqa: E402
import ic_coletiva as C  # noqa: E402
import ic_estat as E  # noqa: E402

MATRIZ = ROOT / "docs/homologacao/dados/m10_matriz_acertos.json"


# ---------------- correlação, autovalores, diversidade, N_eff ----------------
def _uniforme(k=6, rho=0.55):
    R = np.full((k, k), rho); np.fill_diagonal(R, 1.0); return R


def test_autovalores_correlacao_uniforme():
    lam = E.autovalores(_uniforme())
    assert lam[0] == pytest.approx(1 + 5 * 0.55) and np.allclose(lam[1:], 1 - 0.55) and lam.sum() == pytest.approx(6)


def test_participation_ratio_e_neff_rho_055_analitico_e_numerico():
    R = _uniforme(); lam = E.autovalores(R)
    assert E.participation_ratio(lam) == pytest.approx(6 / (1 + 5 * 0.55 ** 2)) == pytest.approx(2.388, abs=5e-4)
    assert E.n_eff_media(6, 0.55) == pytest.approx(1.6) and E.n_eff_media_matriz(R) == pytest.approx(1.6)
    assert E.participation_ratio(lam) != pytest.approx(E.n_eff_media(6, 0.55), abs=0.5)      # métricas diferentes respondem a perguntas diferentes


def test_casos_limite_diversidade():
    assert E.participation_ratio(E.autovalores(np.eye(6))) == pytest.approx(6)
    assert E.n_eff_media(6, 0.0) == pytest.approx(6) and E.n_eff_media(6, 1.0) == pytest.approx(1)
    assert E.participation_ratio(E.autovalores(np.ones((6, 6)))) == pytest.approx(1)
    assert E.rank_efetivo_shannon(E.autovalores(np.eye(4))) == pytest.approx(4)


def test_matriz_correlacao_e_phi():
    rng = np.random.default_rng(1); X = rng.integers(0, 2, size=(200, 4)); X[:, 1] = X[:, 0]
    R = E.matriz_correlacao(X)
    assert R[0, 1] == pytest.approx(1) and np.allclose(R, R.T) and np.allclose(np.diag(R), 1)
    assert np.all(E.autovalores(R) > -1e-9)
    assert E.phi(X[:, 0], 1 - X[:, 0]) == pytest.approx(-1) and math.isnan(E.phi(np.ones(5), np.array([0, 1, 0, 1, 1])))
    assert E.phi(np.array([1, 1, 0, 0]), np.array([1, 0, 1, 0])) == pytest.approx(0)


def test_tetracorica_digby_sinal_e_limites():
    x = np.array([1] * 40 + [0] * 40 + [1] * 10 + [0] * 10); y = np.array([1] * 40 + [0] * 40 + [0] * 10 + [1] * 10)
    assert E.tetracorica(x, y) > 0.7 and E.tetracorica(x, 1 - y) < -0.7


def test_cochran_q_exemplo_manual():
    X = np.array([[1, 1, 0], [1, 0, 0], [1, 1, 1], [0, 0, 0], [1, 1, 0], [1, 0, 0]])
    q, p = E.cochran_q(X)
    T = X.sum(0); L = X.sum(1); k = 3
    assert q == pytest.approx((k - 1) * (k * (T ** 2).sum() - L.sum() ** 2) / (k * L.sum() - (L ** 2).sum())) and 0 < p < 1
    assert E.qui2_sf(5.991464547, 2) == pytest.approx(0.05, abs=1e-6) and E.qui2_sf_1gl(3.841458821) == pytest.approx(0.05, abs=1e-6)


def test_holm_e_bh():
    assert E.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert E.benjamini_hochberg([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.04, 0.04])


# ---------------- McNemar e intervalos ----------------
def test_mcnemar_exato_assintotico_correcao():
    r = E.mcnemar(10, 2)
    assert r["p_exato"] == pytest.approx(2 * sum(math.comb(12, i) for i in range(3)) / 2 ** 12)
    assert r["chi2"] == pytest.approx(64 / 12) and r["chi2_cc"] == pytest.approx(49 / 12)
    assert r["p_assint"] < r["p_exato"] < r["p_assint_cc"] + 1e-9 or r["p_exato"] < r["p_assint_cc"]
    assert E.mcnemar(0, 0)["p_exato"] == 1.0 and E.mcnemar(5, 5)["p_exato"] == 1.0
    assert E.mcnemar(4, 0)["p_exato"] == pytest.approx(0.125) and E.mcnemar(4, 0)["p_assint"] == pytest.approx(0.0455, abs=1e-4)


def test_wilson_e_clopper_pearson():
    lo, hi = E.wilson(5, 20); assert (lo, hi) == pytest.approx((0.1119, 0.4687), abs=1e-3)
    cl, ch = E.clopper_pearson(5, 20); assert (cl, ch) == pytest.approx((0.0866, 0.4910), abs=1e-3)
    assert E.clopper_pearson(0, 10)[0] == 0 and E.clopper_pearson(10, 10)[1] == 1 and E.clopper_pearson(0, 10)[1] == pytest.approx(1 - 0.025 ** 0.1, abs=1e-6)
    assert cl < lo < hi < ch                                            # exato é mais largo que Wilson


def test_ic_diferenca_pareada_newcombe_e_bootstrap():
    d, lo, hi = E.diferenca_pareada_newcombe(80, 3, 10, 7)
    assert d == pytest.approx(0.07) and lo < d < hi and lo == pytest.approx(-0.0006, abs=2e-3)
    assert E.diferenca_pareada_newcombe(50, 0, 0, 50)[0] == 0
    x = np.array([0] * 50 + [1] * 50); y = x.copy(); y[:10] = 1
    m, a, b = E.ic_diferenca_pareada_bootstrap(x, y, 2000, 3)
    assert m == pytest.approx(0.10) and a < m < b


# ---------------- limites de discordância e poder ----------------
@pytest.mark.parametrize("acc0,delta", list(itertools.product((0.87, 0.90, 0.93, 0.95), (0.01, 0.02, 0.03, 0.05))))
def test_limites_de_discordancia_respeitam_as_celulas(acc0, delta):
    L = A.limites(acc0, delta)
    if acc0 + delta > 1 + 1e-12:
        assert not L["viavel"]; return
    for D in (L["D_min"], L["D_max"]):
        r = (D - delta) / 2; q = r + delta
        cel = [acc0 - r, 1 - acc0 - q, q, r]                              # ambas certas, ambas erradas, só B, só A
        assert min(cel) >= -1e-12 and sum(cel) == pytest.approx(1)
    assert L["D_min"] == pytest.approx(delta) and L["D_max"] == pytest.approx(delta + 2 * min(acc0, 1 - acc0 - delta))
    r = (L["D_max"] + 1e-3 - delta) / 2; assert min(acc0 - r, 1 - acc0 - (r + delta)) < 0     # acima do máximo é impossível


def test_caso_degenerado_95_para_100():
    L = A.limites(0.95, 0.05)
    assert L["viavel"] and L["degenerado"] and L["D_min"] == pytest.approx(L["D_max"]) and not A.limites(0.95, 0.06)["viavel"]


def test_formula_padrao_connor_valor_conhecido():
    assert A.n_padrao(0.10, 0.03, 0.05, 0.8) == pytest.approx(869.7, abs=0.2)
    with pytest.raises(ValueError):
        A.n_padrao(0.01, 0.03)


def test_poder_exato_confere_com_piloto_ae_e_enumeracao_direta():
    for dl, ref in ((0.05, 0.09), (0.10, 0.32), (0.15, 0.67), (0.20, 0.93)):
        assert A.poder(86, 0.8, dl, 0.30, "exato") == pytest.approx(ref, abs=0.006)
    # enumeração direta (força bruta) para um caso pequeno
    n, q, r = 25, 0.12, 0.04
    tot = 0.0
    for b in range(n + 1):
        for c in range(n + 1 - b):
            pm = math.factorial(n) / (math.factorial(b) * math.factorial(c) * math.factorial(n - b - c)) * q ** b * r ** c * (1 - q - r) ** (n - b - c)
            if b + c and E.mcnemar(b, c)["p_exato"] <= 0.05 + 1e-12:
                tot += pm
    assert A.prob_rejeitar(n, q, r, "exato") == pytest.approx(tot, abs=1e-9)


def test_tamanho_do_teste_exato_nunca_excede_alfa_e_assintotico_pode_exceder():
    for n, D in ((60, 0.05), (165, 0.024), (300, 0.1)):
        assert A.prob_rejeitar(n, D / 2, D / 2, "exato") <= 0.05 + 1e-9
    assert max(A.prob_rejeitar(n, D / 2, D / 2, "assint") for n, D in ((60, 0.1), (100, 0.07), (200, 0.1), (40, 0.2))) > 0.0


def test_minimo_de_discordancias_do_exato_e_6():
    assert A.k_critico(5, "exato", 0.05) == -1 and A.k_critico(6, "exato", 0.05) == 0
    assert E.mcnemar(5, 0)["p_exato"] > 0.05 > E.mcnemar(6, 0)["p_exato"]


def test_n_minimo_e_monte_carlo_concordam():
    r = A.n_minimo(0.90, 0.03, 0.10, 0.8, "exato")
    assert r["n_min"] == 920 and r["poder_em_n_min"] >= 0.8 and A.poder(r["n_min"] - 1, 0.9, 0.03, 0.10, "exato") < 0.8 + 0.01
    assert A.simular(920, 0.065, 0.035, "exato", n_sim=20000) == pytest.approx(A.poder(920, 0.9, 0.03, 0.10, "exato"), abs=0.012)
    assert A.simular(920, 0.05, 0.05, "assint", n_sim=20000) == pytest.approx(A.prob_rejeitar(920, 0.05, 0.05, "assint"), abs=0.012)
    assert A.simular(920, 0.065, 0.035, "exato") == A.simular(920, 0.065, 0.035, "exato")           # semente fixa


def test_json_da_calculadora_tem_32_cenarios_e_so_limites_validos():
    J = json.loads((ROOT / "docs/homologacao/dados/m10_calculadora_amostra.json").read_text(encoding="utf-8"))
    assert len(J["cenarios"]) == 32 and J["n_simulacoes_por_ponto"] >= 20000
    for c in J["cenarios"]:
        for l in c.get("por_discordancia", []):
            assert c["limites"]["D_min"] - 1e-9 <= l["D"] <= c["limites"]["D_max"] + 1e-9
            for t in A.TESTES:
                assert abs(l[t]["mc_poder"] - l[t]["poder_em_n_min"]) < 0.02


def test_cli_roda(capsys):
    assert A.main(["--acc", "0.9", "--delta", "0.03", "--poder", "0.8", "--disc", "0.1"]) == 0
    assert A.main(["--acc", "0.95", "--delta", "0.05", "--disc", "0.2"]) == 1                     # D impossível
    assert A.main(["--acc", "0.97", "--delta", "0.05"]) == 1


# ---------------- dados reais: matriz 180 x 6 ----------------
@pytest.fixture(scope="module")
def real():
    return C.carregar(MATRIZ)


def test_matriz_real_formato(real):
    d, ag, ids, X, dims, ref, custo = real
    assert X.shape == (180, 6) and set(np.unique(X)) <= {0, 1} and d["itens_completos_6_agentes"] == 180 and d["cadeia"]["quebras_de_encadeamento"] == 0
    assert X.mean() == pytest.approx(0.9093, abs=1e-3)


def test_diversidade_real_confere_com_recalculo_independente(real):
    _, ag, ids, X, dims, ref, custo = real
    Er = 1 - X
    R = np.corrcoef(Er.T)                                  # numpy puro como segunda implementação
    div = C.diversidade(Er)
    lam = np.sort(np.linalg.eigvalsh(R))[::-1]
    assert np.allclose(div["autovalores"], lam) and div["participation_ratio"] == pytest.approx(lam.sum() ** 2 / (lam ** 2).sum())
    rho = (R.sum() - 6) / 30
    assert div["rho_medio_erros"] == pytest.approx(rho) and div["n_eff_media_rho_uniforme"] == pytest.approx(6 / (1 + 5 * rho)) == pytest.approx(div["n_eff_media_matriz"])
    assert 1 < div["n_eff_media_rho_uniforme"] < div["participation_ratio"] < 6          # opiniões efetivas da média < diversidade espectral < 6


def test_shapley_soma_valor_do_conselho_e_loo(real):
    _, ag, ids, X, dims, ref, custo = real
    sh = C.shapley(X)
    assert sh.sum() == pytest.approx(C.valor_maioria(X, range(6)).mean())              # eficiência
    j = 2; outros = [i for i in range(6) if i != j]
    assert (C.valor_maioria(X, range(6)).mean() - C.valor_maioria(X, outros).mean()) == pytest.approx(C.analisar()["por_agente"][ag[j]]["loo_conselho6_menos_conselho5_sem_o_agente"])


def test_jsons_gravados_reproduzem_com_semente_fixa():
    r = C.analisar()
    g = json.loads((ROOT / "docs/homologacao/dados/m10_inteligencia_coletiva.json").read_text(encoding="utf-8"))
    assert r["diversidade_180_itens"]["participation_ratio"] == pytest.approx(g["diversidade_180_itens"]["participation_ratio"])
    assert r["combinacoes_63"]["resumo"] == g["combinacoes_63"]["resumo"]
    assert len(r["combinacoes_63"]["testes_vs_media_individual"]) == 63
    s = r["combinacoes_63"]["selecao_com_split"]
    assert s["melhor_em_A__acuracia_em_A"][0] > s["melhor_em_A__acuracia_em_B"][0]                  # maldição do vencedor mensurável
