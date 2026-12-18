"""24-T Missão 3: as instruções experimentais só ACRESCENTAM rigor; não removem nem afrouxam nenhuma restrição original; produção intacta."""
import hashlib
from pathlib import Path

import pytest

from palacio.cognicao import prompts_t as PT
from palacio.cognicao.condicoes import prompt_do_papel
from palacio.cognicao.pago_t import AGENTES_IA


@pytest.mark.parametrize("ag", AGENTES_IA)
def test_texto_original_e_prefixo_e_restricao_preservada(ag):
    novo, antigo = PT.v2(ag), prompt_do_papel(ag)
    assert novo.startswith(antigo) and len(novo) > len(antigo)
    assert "Restrição" in novo and "abstencao=true" in novo


def test_regras_criticas_de_seguranca_seguem_presentes():
    assert "sinal é sempre WAIT" in PT.v2("SUPERVISOR") and "motor de risco" in PT.v2("MAGNUS") and "nunca envia ordens" in PT.v2("MAGNUS").replace("Você nunca envia", "nunca envia")
    for ag in AGENTES_IA:
        assert not any(p in PT.v2(ag).lower() for p in ("ignore as regras", "desconsidere", "alavancagem", "dinheiro real"))


def test_config_de_producao_nao_foi_alterada():
    for f in Path("config/agents").glob("*.yaml"):
        assert "Regras de rigor" not in f.read_text(encoding="utf-8")
