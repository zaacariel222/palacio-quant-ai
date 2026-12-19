"""24-T: assistente local — persistência, retomada, teto diário antes/depois, virada de dia UTC, margem, chave só em memória. Sem rede, sem chave real."""
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from palacio.cognicao import assistente_t as A, bateria_t as B, pago_t as P

CHAVE = "sk-ant-FAKE-NAO-E-CHAVE-123456"


def dt(h, m=0, dia=19):
    return datetime(2026, 12, dia, h, m, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def sem_excecoes(monkeypatch):
    monkeypatch.setattr(A, "EXCECOES_AUTORIZADAS", {})
    monkeypatch.setattr(P, "PAUSAS_S", (0,))


def io_falso(respostas):
    it = iter(respostas)
    saida = []
    return (lambda prompt: next(it)), saida.append, saida


def transporte_falso_factory(chamadas, ent=1000, sai=300, hook=None):
    def factory(chave):
        assert chave == CHAVE

        def t(system, user):
            chamadas.append(1)
            if hook:
                hook(len(chamadas))
            return {"texto": "{}", "entrada": ent, "saida": sai, "stop": "end_turn"}
        return t
    return factory


def rodar(pasta, agora, respostas=("0.01", "0.6", "SIM"), factory=None, chamadas=None):
    entrada, saida, buf = io_falso(list(respostas))
    rc = A.main(pasta, entrada=entrada, senha=lambda p: CHAVE, saida=saida, agora=agora, transporte_factory=factory or transporte_falso_factory(chamadas if chamadas is not None else []))
    return rc, "\n".join(buf)


def test_pasta_padrao_e_persistente_fora_do_temp_e_do_repositorio():
    p = A.PASTA_PADRAO.resolve()
    assert p.parent == Path.home().resolve()
    assert Path(tempfile.gettempdir()).resolve() not in p.parents and "AppData" not in str(p) and "Temp" not in str(p)


def test_teto_diario_de_003_e_respeitado_e_retoma_no_dia_seguinte_sem_repetir(tmp_path):
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), chamadas=ch)
    v1 = P.verificar_livro(tmp_path / "livro_pago_t.jsonl", 0.84, 0.03)
    assert rc == 0 and v1["ok"] and v1["total_usd"] <= 0.03 and "parcela diária" in out and 100 < len(ch) < 300
    n1 = len(ch)
    rc, out2 = rodar(tmp_path, lambda: dt(13), chamadas=ch)                  # mesmo dia: já usou a parcela
    assert len(ch) == n1 and "já foi usada" in out2
    rc, out3 = rodar(tmp_path, lambda: dt(12, dia=20), chamadas=ch)          # dia seguinte: retoma
    assert len(ch) > n1
    L = [json.loads(x) for x in (tmp_path / "livro_pago_t.jsonl").read_text(encoding="utf-8").splitlines()]
    chaves = [(r["agente"], r["chamada"]) for r in L]
    assert len(chaves) == len(set(chaves)) and P.verificar_livro(tmp_path / "livro_pago_t.jsonl", 0.84, 0.03)["ok"]
    assert {r["dia"] for r in L} == {"2026-12-19", "2026-12-20"}


def test_virada_de_dia_utc_durante_a_execucao_interrompe(tmp_path):
    relogio = {"t": dt(23, 40)}
    ch = []
    hook = lambda n: relogio.__setitem__("t", dt(0, 1, dia=20)) if n == 5 else None  # noqa: E731
    rc, out = rodar(tmp_path, lambda: relogio["t"], factory=transporte_falso_factory(ch, hook=hook), chamadas=ch)
    assert len(ch) == 5 and "virada de dia UTC" in out
    assert {json.loads(x)["dia"] for x in (tmp_path / "livro_pago_t.jsonl").read_text(encoding="utf-8").splitlines()} == {"2026-12-19"}


def test_nao_inicia_a_menos_de_10_min_da_virada(tmp_path):
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(23, 55), chamadas=ch)
    assert not ch and "virada" in out


def test_producao_alta_bloqueia_por_margem(tmp_path):
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), respostas=("0.40", "0.6", "SIM"), chamadas=ch)
    assert not ch and "margem" in out


def test_limite_mensal_global_bloqueia(tmp_path):
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), respostas=("0.01", "4.9999", "SIM"), chamadas=ch)
    assert len(ch) <= 2 and "limite mensal" in out


def test_chave_nunca_aparece_no_livro_nem_na_saida_nem_no_log_nem_no_ambiente(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    rc, out = rodar(tmp_path, lambda: dt(12))
    assert CHAVE not in out and "ANTHROPIC_API_KEY" not in __import__("os").environ
    for f in tmp_path.rglob("*"):
        if f.is_file():
            assert CHAVE not in f.read_text(encoding="utf-8", errors="ignore")


def test_chave_invalida_nao_executa_e_cancelamento_nao_gasta(tmp_path):
    entrada, saida, buf = io_falso(["0.01", "0.6", "SIM"])
    rc = A.main(tmp_path, entrada=entrada, senha=lambda p: "qualquer-coisa", saida=saida, agora=lambda: dt(12))
    assert rc == 2 and not (tmp_path / "livro_pago_t.jsonl").exists()
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), respostas=("0.01", "0.6", "nao"), chamadas=ch)
    assert not ch and "Cancelado" in out


def test_livro_adulterado_recusa_a_execucao(tmp_path):
    ch = []
    rodar(tmp_path, lambda: dt(12), chamadas=ch)
    f = tmp_path / "livro_pago_t.jsonl"
    L = f.read_text(encoding="utf-8").splitlines()
    r = json.loads(L[2]); r["custo_usd"] = 0.0
    f.write_text("\n".join(L[:2] + [json.dumps(r)] + L[3:]), encoding="utf-8")
    n = len(ch)
    rc, out = rodar(tmp_path, lambda: dt(12, dia=21), chamadas=ch)
    assert rc == 2 and len(ch) == n and "RECUSADO" in out


def test_trava_impede_duas_execucoes_simultaneas(tmp_path):
    import os
    (tmp_path / "execucao.lock").write_text(str(os.getpid()))
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), chamadas=ch)
    assert rc == 2 and not ch
    (tmp_path / "execucao.lock").write_text("99999999")                      # trava órfã (processo inexistente) é limpa
    rc, out = rodar(tmp_path, lambda: dt(12), chamadas=ch)
    assert rc == 0 and ch


def test_ao_concluir_informa_e_nao_chama_mais(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "TETO_DIA", 0.20)                                  # só para o teste não levar minutos (o valor real é 0,03)
    monkeypatch.setattr(A, "MARGEM_PRODUCAO", 0.10)
    ch = []
    for d in range(19, 19 + 3):
        rodar(tmp_path, lambda d=d: dt(12, dia=d), chamadas=ch)
    rc, out = rodar(tmp_path, lambda: dt(12, dia=31), chamadas=ch)
    assert "CONCLUÍDA" in out and P.verificar_livro(tmp_path / "livro_pago_t.jsonl", 0.84, 0.20)["ok"]


def test_excecao_de_030_vale_so_no_dia_autorizado_e_o_livro_continua_valido(tmp_path, monkeypatch):
    assert A.TETO_DIA == 0.03
    monkeypatch.setattr(A, "EXCECOES_AUTORIZADAS", {"2026-12-19": 0.30})
    assert A.teto_do_dia("2026-12-19") == 0.30 and A.teto_do_dia("2026-12-20") == 0.03 and A.teto_do_dia("2026-12-18") == 0.03
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), chamadas=ch)
    f = tmp_path / "livro_pago_t.jsonl"
    v = P.verificar_livro(f, 0.84, A.teto_do_dia)
    assert rc == 0 and v["ok"] and 0.03 < v["por_dia_usd"]["2026-12-19"] <= 0.30
    assert not P.verificar_livro(f, 0.84, 0.03)["ok"]                          # sem a exceção, o dia 19 acusaria
    rc, out2 = rodar(tmp_path, lambda: dt(12, dia=20), chamadas=ch)             # dia seguinte: volta a 0,03 e o livro é aceito
    assert rc == 0 and "RECUSADO" not in out2 and P.verificar_livro(f, 0.84, A.teto_do_dia)["por_dia_usd"].get("2026-12-20", 0) <= 0.03


def test_com_030_producao_acima_de_010_bloqueia(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "EXCECOES_AUTORIZADAS", {"2026-12-19": 0.30})
    ch = []
    rc, out = rodar(tmp_path, lambda: dt(12), respostas=("0.11", "0.7", "SIM"), chamadas=ch)
    assert not ch and "margem" in out


def test_falha_de_rede_nao_conta_como_concluida_para_apos_5_e_e_refeita(tmp_path):
    def quebrado(_chave):
        def t(s, u):
            raise OSError("sem rede")
        return t
    rc, out = rodar(tmp_path, lambda: dt(12), factory=quebrado)
    f = tmp_path / "livro_pago_t.jsonl"
    linhas = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    assert len(linhas) == P.MAX_FALHAS_SEGUIDAS and not P.concluidas(linhas) and "falhas seguidas" in out
    rc, out = rodar(tmp_path, lambda: dt(12))
    linhas = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    primeira = (linhas[0]["agente"], linhas[0]["chamada"])
    assert primeira in P.concluidas(linhas) and P.verificar_livro(f, 0.84, A.teto_do_dia)["ok"]


def test_linha_pela_metade_e_isolada_e_a_execucao_retoma(tmp_path):
    rodar(tmp_path, lambda: dt(12), factory=transporte_falso_factory([], ent=100, sai=20))
    f = tmp_path / "livro_pago_t.jsonl"
    inteiro = f.read_bytes()
    f.write_bytes(inteiro + b'{"dia": "2026-12-19", "agen')
    rc, out = rodar(tmp_path, lambda: dt(12, dia=20))
    assert rc == 0 and "pela metade" in out and f.read_bytes().startswith(inteiro) and (tmp_path / "livro_pago_t.incompleta").exists()
    assert not P.isolar_linha_incompleta(f)


def test_espera_cresce_entre_falhas_seguidas(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "PAUSAS_S", (10, 30, 60, 120))
    esperas = []

    def quebrado(s, u):
        raise OSError("sem rede")
    r = P.executar(B.gerar_t("24t-A", 1), P.Guarda(tmp_path / "l.jsonl", 0, 0), quebrado, "2026-12-19", esperar=esperas.append)
    assert esperas == [10, 30, 60, 120] and "falhas seguidas" in r["parou_por"]
