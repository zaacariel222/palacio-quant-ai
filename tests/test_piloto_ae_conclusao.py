import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "homologacao"))
import piloto_ae_conclusao as C  # noqa: E402


def test_probabilidade_de_conclusao_e_monotona_e_limitada():
    p = [C.prob_conclusao(1.475, m, 0.3) for m in (0.5, 1.0, 1.5, 2.5)]
    assert all(0 <= x <= 1 for x in p) and p == sorted(p, reverse=True)
    assert abs(C.prob_conclusao(1.475, 1.475, 0.3) - 0.5) < 1e-9          # mediana = limite -> 50%


def test_provedor_que_cobra_acima_do_reservado_estoura_no_maximo_o_excesso_daquela_chamada_e_bloqueia_a_seguinte():
    r = C.provedor_cobra_acima_do_maximo()
    assert r["excesso_sobre_teto_usd"] > 0 and r["comportamento"] == "bloqueou a chamada seguinte"   # limite honesto da trava


def test_sem_livro_de_ia_nao_inventa_distribuicao():
    assert C.distribuicao_saida_empirica(None)["disponivel"] is False
