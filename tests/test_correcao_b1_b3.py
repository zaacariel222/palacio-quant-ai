"""Correção dirigida B-1 (caminhos protegidos incompletos) e B-3 (assinatura de produção com alvo fixo)."""
import pytest

from palacio.autonomo import niveis as N
from palacio.autonomo import revisor as RV
from test_fase24o_autonomo import BOM, SEGREDO, investigar

CRITICOS = ["src/palacio/exchange/contas_testnet.py", "src/palacio/service.py", "src/palacio/contas.py", "src/palacio/auth.py",
            "src/palacio/orchestrator/pipeline.py", "src/palacio/data/coerencia.py", "infra/docker-compose.vps.yml",
            ".github/workflows/validacao-24r.yml", "scripts/deploy.sh", "src/palacio/protecao_nativa/x.py",
            "src/palacio/store.py", "src/palacio/db.py", "src/palacio/custos.py", "Dockerfile", "docker-compose.yml"]


@pytest.mark.parametrize("caminho", CRITICOS)
def test_b1_caminho_critico_e_protegido(caminho):
    assert N.protegido(caminho), caminho
    with pytest.raises(N.Negado):
        N.autorizar("propor_correcao_de_codigo", caminho, aprovacao=N.assinar(SEGREDO, "propor_correcao_de_codigo", caminho),
                    segredo_humano=SEGREDO)


@pytest.mark.parametrize("caminho", ["calc.py", "src/palacio/coletivo/avaliacao_agentes.py", "docs/x.md", "tests/test_x.py"])
def test_b1_nao_bloqueia_o_que_o_engenheiro_pode_propor(caminho):
    assert not N.protegido(caminho)


def _aprovada():
    p = investigar(BOM)
    return p, RV.revisar(p)


def test_b3_assinatura_com_alvo_generico_nao_libera():
    p, v = _aprovada()
    with pytest.raises(N.Negado):
        RV.liberar_para_producao(p, v, N.assinar(SEGREDO, "aplicar_correcao_em_producao", "proposta"), SEGREDO)


def test_b3_assinatura_vale_so_para_a_proposta_e_o_diff_assinados():
    p, v = _aprovada()
    ap = N.assinar(SEGREDO, "aplicar_correcao_em_producao", RV.alvo_de_proposta(p))
    assert RV.liberar_para_producao(p, v, ap, SEGREDO).startswith("AUTORIZADA_PELO_FUNDADOR")
    outra, v2 = _aprovada()
    outra.diff = outra.diff + "\n+ os.system('x')"           # outro conteúdo, mesma assinatura
    with pytest.raises(N.Negado):
        RV.liberar_para_producao(outra, v2, ap, SEGREDO)
