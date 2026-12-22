"""E1 fatorial: dry-run (PEND-CLD-010/011). Sem rede, sem chave, sem chamada paga."""
import copy
import json
import shutil
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PASTA = ROOT / "research/homologacao/e1_fatorial"
sys.path.insert(0, str(PASTA))
import e1f_dryrun as DR  # noqa: E402


@pytest.fixture(scope="module")
def protocolo():
    return DR.carregar_protocolo()


@pytest.fixture(scope="module")
def preco(protocolo):
    return DR.carregar_preco(protocolo)


@pytest.fixture(scope="module")
def rel():
    return DR.relatorio()


def _copia(tmp_path):
    for n in ("e1f_protocolo.json", "e1f_protocolo.sha256", "e1f_preco_verificado.json"):
        shutil.copy(PASTA / n, tmp_path / n)
    return tmp_path


def _args(d):
    return dict(protocolo_path=d / "e1f_protocolo.json", hash_path=d / "e1f_protocolo.sha256", preco_path=d / "e1f_preco_verificado.json")


# ------------------------------------------------------------ bloqueios
def test_hash_alterado_bloqueia(tmp_path):
    d = _copia(tmp_path)
    b = (d / "e1f_protocolo.json").read_bytes()
    (d / "e1f_protocolo.json").write_bytes(b.replace(b'"alfa": 0.05', b'"alfa": 0.10'))
    with pytest.raises(DR.HashDivergente):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))


def test_hash_alterado_codigo_de_saida(tmp_path, monkeypatch):
    d = _copia(tmp_path)
    (d / "e1f_protocolo.sha256").write_text("0" * 64 + "  e1f_protocolo.json\n")
    monkeypatch.setattr(DR, "PROTOCOLO", d / "e1f_protocolo.json")
    monkeypatch.setattr(DR, "HASH", d / "e1f_protocolo.sha256")
    assert DR.main(["--desenho", "PILOTO_A_B_C_F"]) == 2


def _muda_preco(d, fn):
    p = json.loads((d / "e1f_preco_verificado.json").read_text(encoding="utf-8"))
    fn(p)
    (d / "e1f_preco_verificado.json").write_text(json.dumps(p), encoding="utf-8")


def test_preco_nao_verificado_bloqueia(tmp_path):
    d = _copia(tmp_path)
    _muda_preco(d, lambda p: p["campos"]["preco_saida_usd_mtok_ate_100k"].update(status="NAO_VERIFICADO"))
    with pytest.raises(DR.PrecoNaoVerificado):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))


def test_preco_campo_ausente_bloqueia(tmp_path):
    d = _copia(tmp_path)
    _muda_preco(d, lambda p: p["campos"].pop("preco_entrada_usd_mtok_ate_100k"))
    with pytest.raises(DR.PrecoNaoVerificado):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))


def test_arquivo_de_preco_ausente_bloqueia(tmp_path):
    d = _copia(tmp_path)
    (d / "e1f_preco_verificado.json").unlink()
    with pytest.raises(DR.PrecoNaoVerificado):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))


def test_preco_divergente_do_protocolo_e_do_yaml_bloqueia(tmp_path):
    d = _copia(tmp_path)
    _muda_preco(d, lambda p: p["campos"]["preco_entrada_usd_mtok_ate_100k"].update(valor=1.0))
    with pytest.raises(DR.PrecoNaoVerificado, match="diverge"):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))
    y = tmp_path / "models.yaml"
    y.write_text("prices:\n  claude-haiku-5-5: [1.0, 5.0]\n")
    proto = DR.carregar_protocolo()
    with pytest.raises(DR.PrecoNaoVerificado, match="models.yaml"):
        DR.carregar_preco(proto, PASTA / "e1f_preco_verificado.json", y)


def test_modelo_diferente_bloqueia(tmp_path):
    d = _copia(tmp_path)
    _muda_preco(d, lambda p: p["campos"]["modelo_id"].update(valor="claude-haiku-4-5"))
    with pytest.raises(DR.PrecoNaoVerificado):
        DR.relatorio(["PILOTO_A_B_C_F"], **_args(d))


def test_estouro_de_teto_bloqueia_e_sai_com_codigo_2(rel):
    pior = {d["desenho"]: d for d in rel["desenhos"]}["PRINCIPAL_COMPLETO_6_BRACOS"]
    assert pior["veredito"] == "BLOQUEADO" and pior["custo_max_conservador_usd"] > DR.TETO_DIA_USD
    assert rel["algum_bloqueado"]
    with pytest.raises(DR.TetoExcedido):
        DR.exigir_liberado(rel)
    assert DR.main(["--desenho", "PRINCIPAL_COMPLETO_6_BRACOS"]) == 2


def test_piloto_cabe_no_teto_mas_producao_alta_bloqueia():
    r = DR.relatorio(["PILOTO_A_B_C_F"])
    assert r["desenhos"][0]["veredito"] == "LIBERADO_PARA_AUTORIZACAO"
    DR.exigir_liberado(r)
    assert DR.main(["--desenho", "PILOTO_A_B_C_F"]) == 0
    r2 = DR.relatorio(["PILOTO_A_B_C_F"], producao_hoje=0.40)
    assert r2["desenhos"][0]["veredito"] == "BLOQUEADO"
    r3 = DR.relatorio(["PILOTO_A_B_C_F"], producao_mes=4.95)
    assert any("mensal" in m for m in r3["desenhos"][0]["motivos_bloqueio"])


def test_custo_conservador_nunca_abaixo_do_max_do_protocolo(rel):
    for d in rel["desenhos"]:
        assert d["custo_max_conservador_usd"] >= d["protocolo_custo_max_usd"]
        assert d["chamadas_api_max"] >= 0


# ------------------------------------------------------------ nenhuma rede
def test_sem_rede_nem_sdk(monkeypatch, tmp_path):
    abertos = []

    def proibido(*a, **k):
        abertos.append(a)
        raise AssertionError("socket aberto no dry-run")

    monkeypatch.setattr(socket, "socket", proibido)
    monkeypatch.setattr(socket, "create_connection", proibido)
    monkeypatch.setattr(socket, "getaddrinfo", proibido)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    DR._particao.cache_clear()
    r = DR.relatorio(["PILOTO_A_B_C_F"])
    assert r["desenhos"][0]["isolamento"]["ok"] and not abertos
    src = Path(DR.__file__).read_text(encoding="utf-8")
    assert "api.anthropic.com" not in src and "urllib" not in src and "ANTHROPIC_API_KEY" not in src


def test_interpretador_limpo_nao_carrega_sdk_nem_abre_socket():
    """Processo novo: socket bloqueado, e nenhum SDK/cliente HTTP/Guarda e importado."""
    cod = (
        "import socket,sys\n"
        "def p(*a,**k): raise SystemExit('SOCKET ABERTO')\n"
        "socket.socket=p; socket.create_connection=p; socket.getaddrinfo=p\n"
        f"sys.path.insert(0, {str(PASTA)!r})\n"
        "import e1f_dryrun as D\n"
        "r = D.relatorio(['PILOTO_A_B_C_F'])\n"
        "ruins=[m for m in ('anthropic','requests','httpx','aiohttp','urllib3','palacio.cognicao.pago_t') if m in sys.modules]\n"
        "print('RUINS', ruins, r['desenhos'][0]['veredito'])\n")
    import os
    import subprocess
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    out = subprocess.run([sys.executable, "-c", cod], capture_output=True, text=True, env=env, timeout=300)
    assert out.returncode == 0, out.stderr[-500:]
    assert "RUINS [] LIBERADO_PARA_AUTORIZACAO" in out.stdout


def test_chave_no_ambiente_nao_muda_nada(monkeypatch):
    a = DR.relatorio(["PILOTO_A_B_C_F"])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "valor-de-teste-nao-real")
    assert DR.relatorio(["PILOTO_A_B_C_F"]) == a


def test_guarda_nao_e_alterada_e_caps_lidos():
    caps = DR.caps_da_guarda()
    assert caps["teto_dia_total"] == 0.50 and caps["teto_mes_total"] == 5.0 and caps["teto_dia_avaliacao"] == 0.10
    assert DR.TETO_DIA_USD == caps["teto_dia_total"] and DR.TETO_MES_USD == caps["teto_mes_total"]


# ------------------------------------------------------------ isolamento stateless
def test_isolamento_entre_bracos(protocolo):
    spec = protocolo["custos_por_desenho"]["PILOTO_A_B_C_F"]
    cs = DR.montar_chamadas("PILOTO_A_B_C_F", spec, protocolo)
    assert len(cs) == 24 * 4
    assert DR.verificar_isolamento(cs)["ok"]
    for c in cs:
        p = DR.payload(c)
        assert len(p["messages"]) == 1
        assert ("tools" in p) == (c["braco"] in ("C", "F"))
        assert f"braco" not in c["user"].lower()
    # mutar uma chamada nao afeta nenhuma outra
    antes = [json.dumps(DR.payload(c), sort_keys=True) for c in cs]
    ferr = next(c for c in cs if c["tools"])
    ferr["tools"][0]["name"] = "ADULTERADO"
    depois = [json.dumps(DR.payload(c), sort_keys=True) for c in cs]
    assert sum(a != b for a, b in zip(antes, depois)) == 1
    cs2 = DR.montar_chamadas("PILOTO_A_B_C_F", spec, protocolo)
    assert all(c["tools"][0]["name"] == "calcular" for c in cs2 if c["tools"])


def test_isolamento_detecta_violacoes(protocolo):
    spec = protocolo["custos_por_desenho"]["PILOTO_A_B_C_F"]
    cs = DR.montar_chamadas("PILOTO_A_B_C_F", spec, protocolo)
    for i, mut in enumerate((lambda c: c.update(tools=[]), lambda c: c.update(user=c["user"] + DR.DS.INSTRUCAO))):
        ruim = copy.deepcopy(cs)
        alvo = next(c for c in ruim if c["braco"] == ("F" if i == 0 else "A"))
        mut(alvo)
        with pytest.raises(DR.IsolamentoViolado):
            DR.verificar_isolamento(ruim)
    ruim = copy.deepcopy(cs) + [copy.deepcopy(cs[0])]
    with pytest.raises(DR.IsolamentoViolado):
        DR.verificar_isolamento(ruim)
    comp = copy.deepcopy(cs)
    t = next(c["tools"] for c in comp if c["tools"])
    for c in comp:
        if c["tools"]:
            c["tools"] = t                                    # lista compartilhada
    with pytest.raises(DR.IsolamentoViolado):
        DR.verificar_isolamento(comp)


def test_ordem_dos_bracos_e_fixa_e_equilibrada(protocolo):
    spec = protocolo["custos_por_desenho"]["PILOTO_A_B_C_F"]
    a = DR.montar_chamadas("PILOTO_A_B_C_F", spec, protocolo)
    b = DR.montar_chamadas("PILOTO_A_B_C_F", spec, protocolo)
    assert [c["id"] for c in a] == [c["id"] for c in b]
    assert len({tuple(x["braco"] for x in a[i:i + 4]) for i in range(0, len(a), 4)}) > 1


# ------------------------------------------------------------ determinismo e conteudo
def test_determinismo_do_relatorio(rel):
    a = json.dumps(rel, sort_keys=True)
    DR._particao.cache_clear()
    assert json.dumps(DR.relatorio(), sort_keys=True) == a
    assert DR.para_markdown(rel) == DR.para_markdown(DR.relatorio())


def test_pilotos_144_chamadas_do_protocolo_e_contagens(rel, protocolo):
    por = {d["desenho"]: d for d in rel["desenhos"]}
    for n, d in por.items():
        p = protocolo["custos_por_desenho"][n]
        assert d["pares_item_agente"] == p["pares_item_agente"] and d["itens"] == p["itens"]
        # chamadas_max do protocolo (1 por braco sem ferramenta, 3 com) coincide com o planejamento de requisicoes maximas
        assert d["chamadas_api_max"] == p["chamadas_max"]


def test_preco_conferido_com_documentacao():
    p = json.loads((PASTA / "e1f_preco_verificado.json").read_text(encoding="utf-8"))
    for nome, c in p["campos"].items():
        assert c["status"] in ("VERIFICADO", "NAO_VERIFICADO")
        if c["status"] == "VERIFICADO":
            assert c["fonte_url"].startswith("https://platform.claude.com/docs/") and c["consultado_em"] and len(c["trecho"].split()) < 15, nome
    assert p["comparacao_config_models_yaml"]["diverge"] is False
