"""A1 e A5 dos achados da Manu: só fazem sentido na branch de integração (M9/M10 presentes)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_a1_voto_cego_6x0():
    sys.path.insert(0, str(RAIZ / "research" / "homologacao" / "inteligencia_coletiva"))
    import ic_voto_cego_mcnemar as V
    r = V.calcular()
    assert (r["conselho_vs_voto_M9"]["ganha"], r["conselho_vs_voto_M9"]["perde"]) == (4, 0)
    assert (r["conselho_vs_voto_cego"]["ganha"], r["conselho_vs_voto_cego"]["perde"]) == (6, 0)
    assert abs(r["conselho_vs_voto_cego"]["p_mcnemar_exato"] - 0.03125) < 1e-9


def test_a5_nota_de_reconciliacao_no_m9():
    m9 = RAIZ / "docs" / "homologacao" / "M9_EVOLUCAO_COGNITIVA.md"
    assert "Nota de reconciliação M9/M10" in m9.read_text(encoding="utf-8")
