"""E2E operacional em ambiente isolado (ver research/homologacao/operacao/e2e_cenarios.py). Grava e2e_evidencias.json."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
RAIZ = Path(__file__).resolve().parents[1] / "research" / "homologacao" / "operacao"
sys.path.insert(0, str(RAIZ))
import e2e_cenarios as E  # noqa: E402


@pytest.fixture(scope="module")
def relatorio():
    r = E.executar_todos()
    (RAIZ / "e2e_evidencias.json").write_text(json.dumps(r, indent=2, ensure_ascii=False, default=str), "utf-8")
    return r


@pytest.mark.parametrize("indice", range(len(E.CENARIOS)))
def test_cenario_e2e(relatorio, indice):
    c = relatorio["cenarios"][indice]
    assert c["cenario"] and not c.get("erro"), c
    assert c["verificacoes"], "cenário sem nenhuma verificação não prova nada"
    assert [v for v in c["verificacoes"] if not v["ok"]] == []
    assert c["resultado"] == "APROVADO"


def test_nenhum_dinheiro_real_e_todos_os_cenarios_obrigatorios(relatorio):
    assert relatorio["dinheiro_real"] is False
    nomes = {c["cenario"] for c in relatorio["cenarios"]}
    obrigatorios = {"perda_de_conexao", "processo_interrompido_e_retomada", "dados_incorretos", "ordem_duplicada", "saldo_insuficiente",
                    "retorno_apos_reinicializacao", "falha_parcial_preenchimento", "parada_global", "restauracao_de_backup", "venda_duplicada"}
    assert obrigatorios <= nomes
