"""Regressões dos achados da Manu (A1, A4, A5) com o que existe no repositório."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tools" / "conhecimento"))
import kc_central as CE  # noqa: E402


def test_a1_voto_cego_6x0():
    ic = RAIZ / "research" / "homologacao" / "inteligencia_coletiva" / "ic_voto_cego_mcnemar.py"
    if not ic.exists():
        pytest.skip("módulo de inteligência coletiva só existe na branch de integração")
    sys.path.insert(0, str(ic.parent))
    import ic_voto_cego_mcnemar as V
    r = V.calcular()
    assert (r["conselho_vs_voto_M9"]["ganha"], r["conselho_vs_voto_M9"]["perde"]) == (4, 0)
    assert (r["conselho_vs_voto_cego"]["ganha"], r["conselho_vs_voto_cego"]["perde"]) == (6, 0)
    assert abs(r["conselho_vs_voto_cego"]["p_mcnemar_exato"] - 0.03125) < 1e-9


def test_a4_estado_gerado_sem_horario_futuro():
    mem = {"gerado_em_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "participantes": {"claude": {"fonte_canonica": "origin/claude/knowledge", "ultimo_publicado": "a" * 40,
           "ultimo_efetivamente_estudado": {"manu/knowledge": {"ultimo_estudado": "b" * 40}}, "memoria_desatualizada": []}}}
    e = CE.estado_json(mem)
    assert datetime.fromisoformat(e["gerado_em_utc"].replace("Z", "+00:00")) <= datetime.now(timezone.utc)
    assert e["ultimo_efetivamente_estudado"] == {"manu/knowledge": "b" * 40} and e["monitoramento_recorrente"] is False


def test_a5_nota_de_reconciliacao_no_m9():
    m9 = RAIZ / "docs" / "homologacao" / "M9_EVOLUCAO_COGNITIVA.md"
    if not m9.exists():
        pytest.skip("documento M9 só existe na branch de integração")
    assert "Nota de reconciliação M9/M10" in m9.read_text(encoding="utf-8")


def test_matriz_cobre_todos_os_achados():
    m = json.loads((RAIZ / "docs" / "central" / "MATRIZ_ACHADOS_MANU.json").read_text(encoding="utf-8"))
    assert {x["id"] for x in m} >= {"A1", "A2", "A3", "A4", "A5"}
    assert all(x[c] for x in m for c in ("descricao", "gravidade", "evidencia", "reproducao", "correcao", "teste", "situacao"))
