"""M9 missão 8: degradação, versões candidatas, rejeição, reversão, separação autor/aprovador e ausência de caminho à produção."""
import ast
import random
from pathlib import Path

import pytest

from palacio.autonomo import niveis
from palacio.evolucao import ev_evolucao as EV

RAIZ = Path(__file__).resolve().parents[1]


def _regs(n, p, conf=0.9, custo=0.0002, semente=1):
    r = random.Random(semente)
    return [{"correta": r.random() < p, "confianca": conf, "custo": custo} for _ in range(n)]


def test_degradacao_detectada_e_estabilidade_nao_alarma():
    d = EV.detectar_degradacao(_regs(200, 0.92), _regs(100, 0.70, semente=2))
    assert d["estado"] == "degradacao" and d["sinais"]["queda_de_acerto"]
    e = EV.detectar_degradacao(_regs(200, 0.92), _regs(100, 0.92, semente=3))
    assert e["estado"] == "estavel"
    assert EV.detectar_degradacao(_regs(10, 0.9), _regs(10, 0.5))["estado"] == "insuficiente"


def test_custo_injustificado_e_calibracao():
    d = EV.detectar_degradacao(_regs(100, 0.9), _regs(100, 0.9, custo=0.0005, semente=4))
    assert d["sinais"]["custo_injustificado"]
    d2 = EV.detectar_degradacao(_regs(100, 0.9, conf=0.9), _regs(100, 0.6, conf=0.98, semente=5))
    assert d2["sinais"]["perda_de_calibracao"] and d2["sinais"]["excesso_de_confianca_novo"]


def test_selecao_de_agentes_a_treinar():
    est = {"MAGNUS": {"estado": "degradacao", "sinais": {"a": True, "b": True}}, "ORACLE": {"estado": "estavel"}, "PULSE": {"estado": "degradacao", "sinais": {"a": True}}}
    diag = {"hipoteses": {"H1": {"agente": "MAGNUS", "veredito": "CONFIRMADA"}}}
    sel = EV.selecionar_para_treino(est, diag)
    assert [s["agente"] for s in sel] == ["MAGNUS", "PULSE"]


def test_hipoteses_nascem_candidatas_e_regressao_congela_acertos():
    h = EV.sugerir_hipoteses("MAGNUS", ["matematica"])
    assert h[0]["estado"] == "candidata" and h[0]["origem"] == "regra"
    r = EV.gerar_teste_regressao("MAGNUS", {"i1": True, "i2": False, "i3": True})
    assert r["nao_pode_piorar"] == ["i1", "i3"] and r["deve_melhorar"] == ["i2"]


def _itens(n=40):
    return {f"i{k}": k % 2 == 0 for k in range(n)}


def test_versao_que_piora_e_rejeitada_e_melhora_e_aprovada(tmp_path):
    v = EV.Versoes(EV.Registro(tmp_path / "r.jsonl"))
    antes = _itens()
    v.propor("v2", "MAGNUS", "ENGENHEIRO_X")
    pior = {k: (not a if k in ("i0", "i2") else a or int(k[1:]) % 3 == 0) for k, a in antes.items()}     # ganha em alguns, perde em 2
    assert v.avaliar("v2", "REVISOR_Y", antes, pior)["dados"]["veredito"] == "rejeitada"
    v.propor("v3", "MAGNUS", "ENGENHEIRO_X")
    melhor = {k: True for k in antes}
    assert v.avaliar("v3", "REVISOR_Y", antes, melhor)["dados"]["veredito"] == "aprovada"
    assert v.versao_ativa("MAGNUS") == "v3"


def test_regressao_congelada_bloqueia(tmp_path):
    v = EV.Versoes(EV.Registro(tmp_path / "r.jsonl"))
    antes = _itens()
    reg = EV.gerar_teste_regressao("MAGNUS", antes)
    v.propor("v2", "MAGNUS", "ENG")
    depois = {k: True for k in antes}
    depois["i0"] = False                                                                                 # i0 estava certo e passou a errado
    r = v.avaliar("v2", "REV", antes, depois, regressao=reg)
    assert r["dados"]["veredito"] == "rejeitada" and "regressão" in r["dados"]["motivo"]


def test_autor_nao_aprova_e_agente_nao_aprova_nem_com_truque_de_caixa_ou_caractere_invisivel(tmp_path):
    v = EV.Versoes(EV.Registro(tmp_path / "r.jsonl"))
    v.propor("v2", "MAGNUS", "ENG_A")
    antes, depois = _itens(), {k: True for k in _itens()}
    for ruim in ("ENG_A", "eng_a", "ENG\u200b_A", "MAGNUS", "oracle", "ORA\u200bCLE"):
        with pytest.raises(PermissionError):
            v.avaliar("v2", ruim, antes, depois)
    assert v.avaliar("v2", "REVISOR_HUMANO", antes, depois)["dados"]["veredito"] == "aprovada"


def test_caminho_protegido_recusado_e_registrado(tmp_path):
    reg = EV.Registro(tmp_path / "r.jsonl")
    v = EV.Versoes(reg)
    for caminho in ("src/palacio/risk/engine.py", "./src//palacio/../palacio/risk/limits.py", "config/models.yaml", "src/palacio/autonomo/niveis.py"):
        with pytest.raises(PermissionError):
            v.propor("vx" + caminho[-6:], "MAGNUS", "ENG", [caminho])
    assert any(l["tipo"] == "rejeicao_automatica" for l in reg.todas())


def test_reversao_volta_a_ultima_validada_e_historico_permanece(tmp_path):
    reg = EV.Registro(tmp_path / "r.jsonl")
    v = EV.Versoes(reg)
    antes, depois = _itens(), {k: True for k in _itens()}
    for nome in ("v1", "v2"):
        v.propor(nome, "PULSE", "ENG")
        v.avaliar(nome, "REV", antes, depois)
    assert v.versao_ativa("PULSE") == "v2"
    assert v.reverter("PULSE", "degradação detectada")["retorna_a"] == "v1"
    assert v.versao_ativa("PULSE") == "v1"
    assert v.reverter("PULSE", "outra")["retorna_a"] == "baseline"
    assert v.reverter("PULSE", "nada a reverter")["tipo"] == "reversao_sem_alvo"
    assert reg.integra() and len(reg.todas()) == 7


def test_registro_detecta_adulteracao_e_linha_parcial(tmp_path):
    reg = EV.Registro(tmp_path / "r.jsonl")
    reg.anexar("a", {"x": 1})
    reg.anexar("b", {"x": 2})
    assert reg.integra()
    t = (tmp_path / "r.jsonl").read_text(encoding="utf-8").replace('"x": 1', '"x": 9')
    (tmp_path / "r.jsonl").write_text(t, encoding="utf-8")
    assert not reg.integra()
    (tmp_path / "r.jsonl").write_text('{"n": 1, "tipo": "a"', encoding="utf-8")                          # linha parcial
    assert not reg.integra()


def test_pedido_de_producao_nunca_aplica(tmp_path):
    v = EV.Versoes(EV.Registro(tmp_path / "r.jsonl"))
    with pytest.raises(PermissionError):
        v.pedir_producao("inexistente")
    v.propor("v1", "PULSE", "ENG")
    with pytest.raises(PermissionError):
        v.pedir_producao("v1")                                                                           # candidata ainda não validada
    v.avaliar("v1", "REV", _itens(), {k: True for k in _itens()})
    assert v.pedir_producao("v1")["dados"]["aplicado"] is False
    with pytest.raises(niveis.Negado):
        niveis.autorizar("aplicar_correcao_em_producao", "src/x.py")                                     # sem assinatura humana o próprio sistema nega


def test_modulo_nao_tem_caminho_para_producao():
    src = (RAIZ / "src/palacio/evolucao/ev_evolucao.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    importados = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not importados & {"subprocess", "requests", "httpx", "urllib", "socket", "shutil", "palacio.service", "palacio.risk"}
    assert EV.APLICA_EM_PRODUCAO is False


def test_taxa_de_falso_alarme_sem_degradacao_e_sensibilidade():
    fa = sum(EV.detectar_degradacao(_regs(200, 0.92, semente=s), _regs(100, 0.92, semente=1000 + s))["estado"] == "degradacao" for s in range(200)) / 200
    se = sum(EV.detectar_degradacao(_regs(200, 0.92, semente=s), _regs(100, 0.75, semente=1000 + s))["estado"] == "degradacao" for s in range(100)) / 100
    assert fa <= 0.05 and se >= 0.90                                       # medido em dados SINTÉTICOS: não vale para agentes reais
