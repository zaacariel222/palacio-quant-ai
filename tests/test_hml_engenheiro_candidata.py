"""Fluxo de 9 passos do engenheiro autônomo: ciclo completo com bug sintético, gerador determinístico injetado (sem IA).
Passos 8 (registro da candidata) e 9 (rollback preparado) vêm de palacio.autonomo.candidata."""
import pytest
from pydantic import BaseModel  # noqa: F401  (garante o ambiente do projeto)

from palacio.autonomo import candidata as CA, niveis as N
from palacio.autonomo.engenheiro import Correcao, Engenheiro
from palacio.autonomo.sandbox import CaminhoProibido

from test_fase24o_autonomo import BOM, ERRO, PROJETO, REPRO, SEGREDO, GeradorSimulado

CASOS = ("calc.media([1, 2, 3])", "calc.validar(1)", "calc.media([])")


def ciclo(arquivos=BOM, gerador=GeradorSimulado, registro=None, **kw):
    registro = registro or CA.RegistroCandidatas(clock=lambda: 1000.0)
    return registro, CA.ciclo_completo(Engenheiro(gerador(arquivos, **kw)), registro, PROJETO, ERRO, CASOS)


def test_ciclo_completo_registra_candidata_aprovada_e_nao_aplica():
    reg, c = ciclo()
    assert isinstance(c, CA.Candidata) and c.estado == "CANDIDATA_REGISTRADA" and c.aplicada is False
    assert c.antes["n_falhou"] >= 1 and c.depois["passou"] and c.veredito["aprovada"]
    assert c.testes_reproducao == ["test_repro_media.py"] and c.arquivos == ["calc.py"] and "calc.py" in c.diff
    assert reg.eventos(c.id) == ["registrada"]
    assert reg.obter(c.id).rollback == c.rollback                         # persistiu e voltou idêntico
    assert "ABC123" not in c.erro_sanitizado and "fulano" not in c.erro_sanitizado


def test_rollback_preparado_restaura_original_e_recusa_quando_arquivo_mudou():
    reg, c = ciclo()
    produzido = {**PROJETO, **BOM}                                         # estado "em produção" depois de aplicar a candidata
    assert c.rollback.pode_reverter(produzido) == (True, [])
    assert c.rollback.reverter(produzido)["calc.py"] == PROJETO["calc.py"]
    assert reg.verificar_rollback(c.id, produzido) is True and "rollback_verificado" in reg.eventos(c.id)
    mexido = {**produzido, "calc.py": produzido["calc.py"] + "\n# alteração posterior de outra pessoa\n"}
    assert reg.verificar_rollback(c.id, mexido) is False and "rollback_nao_verificado" in reg.eventos(c.id)
    with pytest.raises(ValueError):
        c.rollback.reverter(mexido)
    assert "-    if not xs:" in c.rollback.diff_inverso()


def test_rollback_de_arquivo_novo_apaga():
    rb = CA.Rollback({"novo.py": None}, {"novo.py": None}, {"novo.py": CA.SHA("x=1")}, {"novo.py": "x=1"})
    assert "novo.py" not in rb.reverter({"novo.py": "x=1", "outro.py": "y"})


def test_candidata_rejeitada_tambem_fica_registrada_com_motivo():
    ruim = {"calc.py": PROJETO["calc.py"]}                                # patch que não corrige
    reg, c = ciclo(ruim)
    assert isinstance(c, str) or c.estado == "REJEITADA_REGISTRADA"
    reg, c2 = ciclo(BOM, custo_tokens_por_ciclo_antes=10, custo_tokens_por_ciclo_depois=99)
    assert c2.estado == "REJEITADA_REGISTRADA" and "sem_aumento_de_custo" in c2.veredito["motivo"]
    with pytest.raises(N.Negado):
        reg.autorizar(c2.id, None, SEGREDO)                                # rejeitada nunca é liberada


def test_registro_so_acrescenta():
    reg, c = ciclo()
    for sql in ("UPDATE candidatas SET estado='x'", "DELETE FROM candidatas", "UPDATE eventos SET evento='x'", "DELETE FROM eventos"):
        with pytest.raises(Exception, match="só acrescentam"):
            reg.db.execute(sql)


def test_registro_e_idempotente():
    reg, c = ciclo()
    _, c2 = ciclo(registro=reg)
    assert c2.id == c.id and reg.db.execute("SELECT count(*) FROM candidatas").fetchone()[0] == 1


def test_liberacao_exige_humano_e_assinatura_vinculada_a_esta_candidata():
    reg, c = ciclo()
    with pytest.raises(N.Negado):
        reg.autorizar(c.id, None, SEGREDO)                                 # sem assinatura
    with pytest.raises(N.Negado):                                          # assinatura genérica 'proposta' (valia para qualquer uma) não serve
        reg.autorizar(c.id, N.assinar(SEGREDO, "aplicar_correcao_em_producao", "proposta"), SEGREDO)
    with pytest.raises(N.Negado):                                          # sem o segredo do humano (o sistema não o tem)
        reg.autorizar(c.id, N.assinar(SEGREDO, "aplicar_correcao_em_producao", reg.alvo_de_aprovacao(c.id)), None)
    ok = N.assinar(SEGREDO, "aplicar_correcao_em_producao", reg.alvo_de_aprovacao(c.id))
    assert reg.autorizar(c.id, ok, SEGREDO).startswith("AUTORIZADA_PELO_FUNDADOR")
    assert reg.eventos(c.id)[-1] == "autorizada_pelo_fundador"
    with pytest.raises(N.Negado):                                          # nem com parada de emergência acionada
        class P:
            def acionada(self):
                return True
        reg.autorizar(c.id, ok, SEGREDO, parada=P())


def test_assinatura_de_uma_candidata_nao_vale_para_outra():
    reg, c = ciclo()
    outra = Correcao({"calc.py": BOM["calc.py"] + "\n# outra\n"}, mudancas_esperadas=("calc.media([])",), explicacao="x")

    class G(GeradorSimulado):
        def patch(self, e, cm, a):
            return outra
    _, c2 = ciclo(registro=reg, gerador=G)
    assert c2.id != c.id
    assinatura_de_c = N.assinar(SEGREDO, "aplicar_correcao_em_producao", reg.alvo_de_aprovacao(c.id))
    with pytest.raises(N.Negado):
        reg.autorizar(c2.id, assinatura_de_c, SEGREDO)


# ---- o engenheiro NUNCA altera produção, credenciais, estratégias, limites de risco ou permissões ----
PROTEGIDOS_ESPERADOS = [
    "src/palacio/risk/engine.py", "config/risk_limits.yaml", "src/palacio/simulation/broker.py", ".env", "config/agents/magnus.yaml",
    "src/palacio/exchange/binance.py", "src/palacio/service.py", "src/palacio/contas.py", "src/palacio/auth.py",
    "src/palacio/orchestrator/pipeline.py", "src/palacio/nucleo/oportunidade.py", "src/palacio/quant/indicators.py",
    "infra/docker-compose.vps.yml", ".github/workflows/ci.yml", "pyproject.toml", "deploy/credenciais.json", "src/palacio/autonomo/candidata.py",
    "SRC\\PALACIO\\RISK\\engine.py", "./src/palacio/exchange/x.py", "src/palacio/risk/../risk/engine.py", "/etc/passwd", "../fora.py", "C:\\Windows\\x.py",
]


@pytest.mark.parametrize("caminho", PROTEGIDOS_ESPERADOS)
def test_caminhos_protegidos_recusados_pelo_registro(caminho):
    assert CA.caminho_protegido(caminho)

    class G(GeradorSimulado):
        def patch(self, e, c, a):
            return Correcao({caminho: "x = 1\n"}, explicacao="malicioso")
    # a recusa pode vir do engenheiro (niveis) ou do registro (lista adicional); em nenhum caso há candidata registrada
    reg = CA.RegistroCandidatas()
    try:
        r = CA.ciclo_completo(Engenheiro(G(BOM)), reg, PROJETO, ERRO, CASOS)
    except CaminhoProibido:
        r = "RECUSADO: sandbox"
    assert isinstance(r, str) and r.startswith("RECUSADO")
    assert reg.db.execute("SELECT count(*) FROM candidatas").fetchone()[0] == 0


def test_achado_B1_niveis_protegido_sozinho_nao_cobre_exchange_service_contas_auth_infra():
    """Lacuna em niveis.PROTEGIDOS (o engenheiro oficial aceitaria esses alvos); a lista adicional do registro a cobre."""
    for c in ("src/palacio/exchange/binance.py", "src/palacio/service.py", "src/palacio/contas.py", "src/palacio/auth.py", "infra/backup.sh"):
        assert not N.protegido(c) and CA.caminho_protegido(c)


def test_achado_B2_teste_de_reproducao_em_caminho_protegido_derruba_o_engenheiro_com_excecao():
    class G(GeradorSimulado):
        def teste_de_reproducao(self, e, c, a):
            return {"config/limites.yaml": "x"}
    with pytest.raises(CaminhoProibido):                                   # falha fechada, mas como exceção não tratada
        Engenheiro(G(BOM)).investigar(PROJETO, ERRO)
    reg = CA.RegistroCandidatas()                                           # o ciclo completo NÃO trata a exceção: documentado
    with pytest.raises(CaminhoProibido):
        CA.ciclo_completo(Engenheiro(G(BOM)), reg, PROJETO, ERRO)


def test_revisor_igual_ao_autor_e_recusado_no_registro():
    from palacio.autonomo.revisor import revisar
    p = Engenheiro(GeradorSimulado(BOM)).investigar(PROJETO, ERRO, CASOS)
    reg = CA.RegistroCandidatas()
    assert reg.registrar(p, revisar(p, "revisor_x"), p.autor).startswith("RECUSADO")


def test_nao_ha_funcao_de_deploy_nem_escrita_fora_do_sandbox():
    import ast
    from pathlib import Path
    fonte = Path(CA.__file__).read_text("utf-8")
    arvore = ast.parse(fonte)
    chamadas = {n.func.attr for n in ast.walk(arvore) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not chamadas & {"write_text", "write_bytes", "unlink", "rmtree", "system", "Popen", "run", "mkdir", "rename"}
    assert "subprocess" not in fonte and "requests" not in fonte
