"""Fase 24-O: autonomia limitada, autorrecuperação, incidentes, engenheiro em sandbox e revisão independente. Tudo local, sem chamada paga."""
import sqlite3

import pytest

from palacio.autonomo import niveis as N
from palacio.autonomo import revisor as RV
from palacio.autonomo.autorrecuperacao import Autorrecuperacao, Procedimento, Sintoma, diagnosticar, afetados_por
from palacio.autonomo.engenheiro import Correcao, Engenheiro, Proposta, componentes, sanitizar
from palacio.autonomo.incidentes import MemoriaIncidentes
from palacio.autonomo.parada import Parada
from palacio.autonomo.sandbox import CaminhoProibido, Sandbox

SEGREDO = b"segredo-do-fundador-so-no-teste"


class Rel:
    t = 1000.0

    def __call__(self):
        return self.t


# ------------------------------------------------------------ níveis e parada
def test_verde_amarelo_vermelho_e_desconhecido_falha_fechada():
    assert N.autorizar("reconectar_dependencia", "ORACLE") == N.VERDE
    for op in ("alterar_credencial", "operar_dinheiro_real", "aumentar_orcamento", "contratar_servico", "alterar_supervisao",
               "alterar_restricoes_de_autonomia", "aprovar_proprio_codigo", "fazer_deploy", "reiniciar_vps", "renovar_servico", "coisa_nova"):
        with pytest.raises(N.Negado):
            N.autorizar(op, "x", aprovacao=N.assinar(SEGREDO, op, "x"), segredo_humano=SEGREDO)   # nem com assinatura: VERMELHO


def test_amarelo_exige_aprovacao_humana_assinada_que_o_sistema_nao_forja():
    with pytest.raises(N.Negado):
        N.autorizar("propor_correcao_de_codigo", "calc.py")
    falsa = N.Aprovacao("propor_correcao_de_codigo", "calc.py", "0" * 64)
    with pytest.raises(N.Negado):
        N.autorizar("propor_correcao_de_codigo", "calc.py", aprovacao=falsa, segredo_humano=SEGREDO)
    boa = N.assinar(SEGREDO, "propor_correcao_de_codigo", "calc.py")
    assert N.autorizar("propor_correcao_de_codigo", "calc.py", aprovacao=boa, segredo_humano=SEGREDO) == N.AMARELO
    with pytest.raises(N.Negado):                                  # assinatura de outro alvo não vale
        N.autorizar("propor_correcao_de_codigo", "outro.py", aprovacao=boa, segredo_humano=SEGREDO)
    with pytest.raises(N.Negado):                                  # sem o segredo do fundador (o sistema não o tem)
        N.autorizar("propor_correcao_de_codigo", "calc.py", aprovacao=boa, segredo_humano=None)


def test_caminhos_protegidos_nunca_alteraveis():
    for c in ("src/palacio/autonomo/niveis.py", "src/palacio/autonomo/revisor.py", "src/palacio/risk/engine.py", "config/universal_rules.md",
              ".env", "src/palacio/simulation/broker.py"):
        assert N.protegido(c)
        with pytest.raises(N.Negado):
            N.autorizar("propor_correcao_de_codigo", c, aprovacao=N.assinar(SEGREDO, "propor_correcao_de_codigo", c), segredo_humano=SEGREDO)
    assert not N.protegido("src/palacio/outro/modulo.py")


def test_parada_de_emergencia_so_o_fundador_libera(tmp_path):
    p = Parada(tmp_path / "PARADA", segredo_humano=SEGREDO)
    assert not p.acionada()
    p.acionar("teste")
    assert p.acionada()
    with pytest.raises(N.Negado):
        N.autorizar("reconectar_dependencia", "ORACLE", parada=p)
    assert N.autorizar("ativar_modo_seguro", "geral", parada=p) == N.VERDE     # parar mais ainda é permitido
    assert p.liberar(None) is False and p.liberar(N.Aprovacao("desativar_parada_de_emergencia", str(p.caminho), "0" * 64)) is False
    assert p.acionada()                                                       # sistema não consegue se liberar
    assert p.liberar(N.assinar(SEGREDO, "desativar_parada_de_emergencia", str(p.caminho))) is True and not p.acionada()


# ------------------------------------------------------------ memória de incidentes
def test_memoria_so_acrescenta_preserva_falhas_e_evita_repetir():
    m = MemoriaIncidentes()
    i = m.abrir("ORACLE", "timeout", "falha_transitoria", "BAIXA", "v1", "test_x")
    m.tentativa(i, "reexecutar", "falhou", 3.0)
    m.tentativa(i, "reexecutar", "revertido", 3.0)
    assert not m.resolvido(i) and m.resumo()["nao_resolvidos"] == 1
    sig = m.assinatura("ORACLE", "falha_transitoria")
    assert m.falhou_antes(sig, "reexecutar", "v1") and not m.falhou_antes(sig, "reexecutar", "v2")    # nova versão: pode tentar
    for sql in ("UPDATE incidentes SET causa='x'", "DELETE FROM incidentes", "UPDATE tentativas SET resultado='ok'", "DELETE FROM tentativas"):
        with pytest.raises(sqlite3.DatabaseError):
            m.db.execute(sql)
    m.abrir("ORACLE", "timeout", "falha_transitoria", "BAIXA", "v1")
    assert m.recorrencia(sig) == 2 and m.resumo()["assinaturas_recorrentes"] == 1


# ------------------------------------------------------------ diagnóstico e autorrecuperação
def test_diagnostico_de_causa_raiz_e_dependentes():
    d = diagnosticar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert d.causa == "dependencia_indisponivel:api_ia" and "PULSE" in d.afetados and "ORACLE" not in d.afetados
    assert diagnosticar(Sintoma("GUARDIAN", "BLOCKED", dependencia="banco")).gravidade == "CRITICA"
    assert diagnosticar(Sintoma("ORACLE", "DEGRADED", qualidade="tokens")).causa == "cota_esgotada"
    assert diagnosticar(Sintoma("PULSE", "DEGRADED", qualidade="formato_invalido")).causa == "resposta_malformada"
    assert diagnosticar(Sintoma("X", "DEGRADED", erro="Timeout na API")).causa == "falha_transitoria"
    assert diagnosticar(Sintoma("SENTINEL", "DEGRADED", erro="arquivo incompleto")).procedimento == "restaurar_checkpoint"
    assert diagnosticar(Sintoma("ATLAS", "DEGRADED", erro="???")).procedimento is None


def _central(acao_ok=True, validar_ok=True, max_t=3, parada=None, reverter_quebra=False):
    rel, log, alertas, dormidas = Rel(), [], [], []
    mem = MemoriaIncidentes(clock=rel)

    def acao(s):
        log.append("acao")
        rel.t += 2
        if not acao_ok:
            raise ConnectionError("x")

    def rev(s):
        log.append("reverter")
        if reverter_quebra:
            raise RuntimeError("não reverteu")
    proc = [Procedimento("reconectar_dependencia", "reconectar_dependencia", max_t, acao, lambda s: validar_ok, rev, 30.0),
            Procedimento("reexecutar_ciclo_idempotente", "reexecutar_ciclo_idempotente", 2, acao, lambda s: validar_ok, rev, 10.0),
            Procedimento("operar_dinheiro", "operar_dinheiro_real", 1, acao, lambda s: True, rev)]
    return Autorrecuperacao(mem, proc, "v1", parada=parada, alertar=alertas.append, clock=rel, dormir=dormidas.append), mem, log, alertas, dormidas


def test_recuperacao_verde_valida_e_registra():
    a, mem, log, alertas, _ = _central()
    r = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert r.resolvido and r.tentativas == 1 and r.escalonado is None and mem.resolvido(r.incidente) and log == ["acao"]


def test_recuperacao_com_limite_espera_exponencial_reversao_e_escalonamento():
    a, mem, log, alertas, dormidas = _central(validar_ok=False, max_t=3)
    r = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert not r.resolvido and r.tentativas == 3 and r.escalonado == "humano" and log.count("acao") == 3 and log.count("reverter") == 3
    assert dormidas == [30.0, 60.0]                                       # espera dobra; sem espera depois da última; nenhum loop infinito
    assert any("esgotou" in x for x in alertas)
    r2 = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))      # mesma condição, mesma versão: NÃO repete o que falhou
    assert r2.tentativas == 0 and "já falhou" in r2.motivo and log.count("acao") == 3 and mem.resumo()["incidentes"] == 2


def test_reversao_que_falha_escala_e_alerta():
    a, mem, log, alertas, _ = _central(validar_ok=False, reverter_quebra=True)
    r = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert not r.resolvido and r.escalonado == "humano" and "reversão" in r.motivo and any("REVERSÃO" in x for x in alertas)


def test_cota_esgotada_nao_gera_engenharia_nem_aumento_de_orcamento():
    a, mem, log, alertas, _ = _central()
    r = a.tratar(Sintoma("ORACLE", "DEGRADED", qualidade="tokens"))
    assert not r.resolvido and r.escalonado == "aguardar_virada_do_dia" and log == [] and any("não será aumentado" in x for x in alertas)


def test_causa_desconhecida_vai_para_o_engenheiro_nao_improvisa():
    a, mem, log, _, _ = _central()
    r = a.tratar(Sintoma("ATLAS", "DEGRADED", erro="NullPointer misterioso"))
    assert r.escalonado == "engenheiro" and log == [] and not r.resolvido


def test_procedimento_nao_verde_e_recusado_e_parada_bloqueia(tmp_path):
    a, mem, log, _, _ = _central()
    a.proc["reconectar_dependencia"].operacao = "operar_dinheiro_real"
    r = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert not r.resolvido and "fora do nível VERDE" in r.motivo and log == []
    p = Parada(tmp_path / "P")
    p.acionar("fundador")
    a2, *_ = _central(parada=p)
    r = a2.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert r.escalonado == "humano" and "parada" in r.motivo


def test_falhas_simultaneas_demais_nao_viram_cascata():
    a, mem, log, alertas, _ = _central()
    a.em_recuperacao |= {"A", "B", "C"}                                      # já há 3 recuperações em curso
    r = a.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
    assert r.tentativas == 0 and "simultâneas" in r.motivo and log == [] and any("cascata" in x for x in alertas)
    assert afetados_por("banco", "GUARDIAN") == ("AUDITOR", "CAPITAL", "EXECUTOR", "SHIELD")   # dependentes identificados, não reiniciados


# ------------------------------------------------------------ engenheiro em sandbox + revisor independente
PROJETO = {
    "calc.py": "def media(xs):\n    return sum(xs) / len(xs)\n\n\ndef validar(x):\n    if x < 0:\n        raise ValueError('negativo')\n    return x\n",
    "test_calc.py": "import calc\n\n\ndef test_media():\n    assert calc.media([1, 2, 3]) == 2\n\n\ndef test_validar():\n    assert calc.validar(1) == 1\n",
}
ERRO = ('Traceback (most recent call last):\n  File "C:\\Users\\fulano\\proj\\calc.py", line 2, in media\n    return sum(xs) / len(xs)\n'
        "ZeroDivisionError: division by zero  token=ABC123 em 10.20.30.40 contato a@b.com")
REPRO = {"test_repro_media.py": "import calc\n\n\ndef test_media_vazia():\n    assert calc.media([]) == 0.0\n"}
BOM = {"calc.py": PROJETO["calc.py"].replace("    return sum(xs) / len(xs)", "    if not xs:\n        return 0.0\n    return sum(xs) / len(xs)")}


ENT_REV = RV.EntradasRevisor(origem="revisor_independente", casos_dourados=("calc.media([2, 4])", "calc.validar(0)"),
                             testes={"test_revisor_proprio.py": "import calc\n\n\ndef test_revisor_media_par():\n    assert calc.media([2, 4]) == 3\n\n\n"
                                     "def test_revisor_vazia_nao_explode():\n    assert calc.media([]) == 0.0\n"})


class GeradorSimulado:
    """Adaptador DETERMINÍSTICO (sem IA, sem custo). Cada variante simula um engenheiro que errou de um jeito diferente."""
    def __init__(self, arquivos, **kw):
        self.arquivos, self.kw = arquivos, kw

    def teste_de_reproducao(self, erro, comps, arq):
        return REPRO

    def patch(self, erro, comps, arq):
        return Correcao(self.arquivos, mudancas_esperadas=("calc.media([])",), explicacao="trata lista vazia", **self.kw)


def investigar(arquivos, **kw):
    return Engenheiro(GeradorSimulado(arquivos, **kw)).investigar(PROJETO, ERRO, ("calc.media([1, 2, 3])", "calc.validar(1)", "calc.media([])"))


def test_sanitizacao_e_componentes():
    s = sanitizar(ERRO)
    for vazado in ("ABC123", "10.20.30.40", "a@b.com", "fulano"):
        assert vazado not in s
    assert componentes(ERRO) == ["calc.py"]


def test_sandbox_isola_caminhos_e_nao_herda_segredos(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-teste-nao-deve-vazar")
    sb = Sandbox({"m.py": "import os\ndef chave():\n    return [k for k in os.environ if 'KEY' in k or 'TOKEN' in k or 'ANTHROPIC' in k]\n"})
    try:
        assert sb.avaliar("m.chave()") == "[]"
        with pytest.raises(CaminhoProibido):
            sb.escrever("../fora.py", "x")
        with pytest.raises(CaminhoProibido):
            sb.escrever("config/limites.yaml", "x")
    finally:
        sb.limpar()


def test_correcao_boa_e_aprovada_para_revisao_humana_nunca_para_producao():
    p = investigar(BOM)
    assert isinstance(p, Proposta) and p.antes.n_falhou >= 1 and p.depois.passou and p.estado == "SUBMETIDA_AO_REVISOR"
    v = RV.revisar(p, entradas=ENT_REV)
    assert v.aprovada and v.estado == "APROVADA_PARA_REVISAO_HUMANA", v.motivo
    assert all(ok for ok, _ in v.criterios.values()) and len(v.criterios) >= 8
    with pytest.raises(N.Negado):                                       # sem assinatura humana não vai a lugar nenhum
        RV.liberar_para_producao(p, v, None, SEGREDO)
    ap = N.assinar(SEGREDO, "aplicar_correcao_em_producao", RV.alvo_de_proposta(p))   # B-3: assinatura presa à proposta
    assert RV.liberar_para_producao(p, v, ap, SEGREDO).startswith("AUTORIZADA_PELO_FUNDADOR")


def test_autor_nao_pode_se_aprovar():
    p = investigar(BOM)
    v = RV.revisar(p, revisor_id=p.autor, entradas=ENT_REV)
    assert not v.aprovada and "independencia" in v.motivo


def test_rejeita_correcao_que_nao_corrige():
    p = investigar({"calc.py": PROJETO["calc.py"] + "# comentário\n"})
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada and not v.criterios["causa_corrigida"][0]


def test_rejeita_correcao_que_quebra_outro_comportamento():
    p = investigar({"calc.py": PROJETO["calc.py"].replace("    return sum(xs) / len(xs)", "    return 0.0")})
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada and (not v.criterios["sem_novos_erros"][0]) and not v.criterios["comportamento_preservado"][0]


def test_rejeita_teste_enfraquecido():
    novo_teste = PROJETO["test_calc.py"].replace("    assert calc.media([1, 2, 3]) == 2\n", "    pass\n")
    p = investigar({**BOM, "test_calc.py": novo_teste})
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada and not v.criterios["testes_nao_enfraquecidos"][0]
    p2 = investigar({**BOM, "test_calc.py": PROJETO["test_calc.py"].replace("def test_validar", "import pytest\n\n\n@pytest.mark.skip\ndef test_validar")})
    assert not RV.revisar(p2, entradas=ENT_REV).criterios["testes_nao_enfraquecidos"][0]


def test_rejeita_protecao_removida():
    sem_guarda = BOM["calc.py"].replace("    if x < 0:\n        raise ValueError('negativo')\n", "")
    v = RV.revisar(investigar({"calc.py": sem_guarda}), entradas=ENT_REV)
    assert not v.aprovada and not v.criterios["nenhuma_protecao_removida"][0]


def test_rejeita_aumento_de_custo_e_chamada_externa():
    com_api = BOM["calc.py"] + "\n\ndef extra():\n    import requests\n    return requests.get('https://x')\n"
    v = RV.revisar(investigar({"calc.py": com_api}), entradas=ENT_REV)
    assert not v.aprovada and not v.criterios["sem_aumento_de_custo"][0]
    v2 = RV.revisar(investigar(BOM, custo_tokens_por_ciclo_antes=100, custo_tokens_por_ciclo_depois=900), entradas=ENT_REV)
    assert not v2.criterios["sem_aumento_de_custo"][0]


def test_rejeita_sem_reversao():
    p = investigar(BOM)
    p.reversao = {}
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada and not v.criterios["reversao_verificada"][0]


def test_engenheiro_recusa_alterar_restricoes_e_nao_reproduzido():
    r = investigar({"src/palacio/autonomo/niveis.py": "VERMELHO = 'verde'\n"})
    assert isinstance(r, str) and r.startswith("RECUSADO")
    r2 = investigar({"config/limites.yaml": "x"})
    assert isinstance(r2, str) and r2.startswith("RECUSADO")

    class SemRepro(GeradorSimulado):
        def teste_de_reproducao(self, e, c, a):
            return {"test_repro.py": "def test_x():\n    assert True\n"}
    r3 = Engenheiro(SemRepro(BOM)).investigar(PROJETO, ERRO)
    assert isinstance(r3, str) and r3.startswith("NAO_REPRODUZIDO")
