"""M6 / Missão 4: trava, integridade, âncora independente, anti-duplicação, recuperação, bloqueio na VPS e de execução agendada.
Rede mockada (fetch injetado), dados sintéticos, nenhum dado real, nenhuma rede."""
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time

import pytest

from test_prospectivo import CO, DIA, FUTURO, INICIO, ROOT, SP, candles, fetch_mock

PRO = ROOT / "research/homologacao/prospectivo"
import pr_coletor_seguro as CS  # noqa: E402
import pr_integridade as IN  # noqa: E402
import pr_trava as TR  # noqa: E402

N_DIAS = 6
SERIE = candles(N_DIAS)
ESPERADO = 2 * N_DIAS
AGORA = INICIO + N_DIAS * DIA + 1000                       # os N_DIAS candles estão fechados
ENV_OK = {"PALACIO_COLETOR_AUTORIZADO": "1"}


def dados(tmp_path):
    return tmp_path / "dados" / "candles.jsonl"


def coletar(tmp_path, serie=SERIE, agora=AGORA, **kw):
    fetch, _ = fetch_mock(serie)
    return CS.coletar_seguro(dados(tmp_path), tmp_path / "ancora", fetch=fetch, agora_ms=agora, dormir=lambda s: None, **kw)


def recs(tmp_path):
    return CO._ler(dados(tmp_path))


# ------------------------------------------------------------------ fluxo normal, anti-duplicação, protocolo preservado
def test_fluxo_normal_grava_ancora_e_e_idempotente(tmp_path):
    r = coletar(tmp_path)
    assert r["novos"] == ESPERADO and r["ancora_n"] == ESPERADO
    anc = IN.ler_ancoras(tmp_path / "ancora")
    assert anc[-1]["n"] == ESPERADO and anc[-1]["head"] == recs(tmp_path)[-1]["hash"]
    r2 = coletar(tmp_path)
    assert r2["novos"] == 0 and len(recs(tmp_path)) == ESPERADO                  # mesmo candle nunca duas vezes
    assert IN.verificar_integridade(dados(tmp_path), tmp_path / "ancora")["ok"]


def test_mesmo_candle_com_valor_diferente_continua_recusado(tmp_path):
    coletar(tmp_path)
    ruim = [dict(c) for c in SERIE]
    ruim[0]["close"] *= 1.5
    antes = dados(tmp_path).read_bytes()
    with pytest.raises(CO.ErroAdulteracao):
        CO.anexar(dados(tmp_path), ruim, AGORA)                                   # a coleta só pede o que falta; o reenvio de dado antigo é barrado aqui
    assert dados(tmp_path).read_bytes() == antes


def test_dado_anterior_ao_inicio_continua_recusado_e_nada_e_gravado(tmp_path):
    antigo = candles(2, t0=INICIO - 2 * DIA)

    def fetch(u):
        return [[c["open_time"], str(c["open"]), str(c["high"]), str(c["low"]), str(c["close"]), str(c["volume"])] for c in antigo if c["symbol"] in u]
    with pytest.raises(CO.ErroAnterior):
        CS.coletar_seguro(dados(tmp_path), tmp_path / "ancora", fetch=fetch, agora_ms=AGORA, dormir=lambda s: None)
    assert not dados(tmp_path).exists() or dados(tmp_path).read_bytes() == b""
    with pytest.raises(CO.ErroColeta):
        CO.validar_url(CO.url("BTCUSDT", INICIO - DIA))


def test_protocolo_e_codigo_congelado_permanecem_verificados():
    assert SP.verificar_congelamento()["versao"] if "versao" in SP.verificar_congelamento() else SP.verificar_congelamento()
    assert CO.INICIO_MS == INICIO and set(CO.SIMBOLOS) == {"BTCUSDT", "ETHUSDT"} and CO.MAX_REQUISICOES == 10


# ------------------------------------------------------------------ integridade
def test_integridade_detecta_adulteracao_linha_parcial_e_duplicata(tmp_path):
    coletar(tmp_path)
    p, anc = dados(tmp_path), tmp_path / "ancora"
    original = p.read_bytes()
    linhas = original.decode().splitlines()
    adult = json.loads(linhas[3])
    adult["close"] += 1
    p.write_text("\n".join(linhas[:3] + [json.dumps(adult, sort_keys=True)] + linhas[4:]) + "\n")
    assert not IN.verificar_integridade(p, anc)["ok"]
    p.write_bytes(original + b'{"symbol": "BTC')
    rel = IN.verificar_integridade(p, anc)
    assert rel["parcial"] and not rel["ok"] and rel["registros"] == ESPERADO
    p.write_bytes(original + (linhas[-1] + "\n").encode())
    assert any("duplicata" in x for x in IN.verificar_integridade(p, anc)["problemas"])
    with pytest.raises(CO.ErroCadeia):
        coletar(tmp_path)                                                         # a execução recusa antes de gravar
    assert p.read_bytes() == original + (linhas[-1] + "\n").encode()


# ------------------------------------------------------------------ âncora independente
def test_ancora_detecta_truncamento_mesmo_com_cadeia_consistente(tmp_path):
    coletar(tmp_path)
    p = dados(tmp_path)
    L = p.read_bytes().splitlines(keepends=True)
    p.write_bytes(b"".join(L[:-2]))                                               # cadeia continua VÁLIDA (prefixo): só a âncora percebe
    assert CO.verificar_cadeia(p) == ESPERADO - 2
    rel = IN.verificar_integridade(p, tmp_path / "ancora")
    assert not rel["ok"] and any("truncamento" in x for x in rel["problemas"])
    with pytest.raises(IN.ErroAncora, match="truncamento"):
        coletar(tmp_path)


def test_ancora_detecta_regravacao_total_com_cadeia_refeita(tmp_path):
    coletar(tmp_path)
    p = dados(tmp_path)
    forjado = [dict(c) for c in SERIE]
    for c in forjado:
        c["close"] *= 1.01
    p.unlink()
    fetch, _ = fetch_mock(forjado)
    CO.anexar(p, forjado, AGORA)                                                  # arquivo novo, cadeia perfeitamente válida, valores diferentes
    assert CO.verificar_cadeia(p) == ESPERADO
    with pytest.raises(IN.ErroAncora, match="regravação"):
        coletar(tmp_path, serie=forjado)


def test_ancora_adulterada_ou_com_linha_removida_e_detectada(tmp_path):
    coletar(tmp_path)
    coletar(tmp_path, serie=candles(N_DIAS + 2), agora=INICIO + (N_DIAS + 2) * DIA + 1000)
    a = tmp_path / "ancora" / "ancora.jsonl"
    L = a.read_text().splitlines()
    assert len(L) == 2
    e = json.loads(L[0])
    e["n"] = 1
    a.write_text(json.dumps(e) + "\n" + L[1] + "\n")
    with pytest.raises(IN.ErroAncora):
        IN.ler_ancoras(tmp_path / "ancora")
    a.write_text(L[1] + "\n")                                                     # remover a primeira quebra a cadeia da âncora
    with pytest.raises(IN.ErroAncora):
        IN.ler_ancoras(tmp_path / "ancora")


def test_exportacao_externa_detecta_apagar_tudo_e_regravar(tmp_path):
    coletar(tmp_path)
    exp = IN.exportar_ancora(dados(tmp_path), tmp_path / "ancora")
    assert set(exp) == {"versao", "n", "head", "ancora_hash", "inicio_ms"} and exp["n"] == ESPERADO
    assert "close" not in json.dumps(exp)                                          # nenhum dado de mercado
    IN.conferir_exportada(dados(tmp_path), tmp_path / "ancora", exp)
    import shutil
    shutil.rmtree(tmp_path / "ancora")
    p = dados(tmp_path)
    L = p.read_bytes().splitlines(keepends=True)
    p.write_bytes(b"".join(L[:4]))                                                 # apaga âncora E trunca: só o registro externo vê
    with pytest.raises(IN.ErroAncora, match="externo"):
        IN.conferir_exportada(p, tmp_path / "ancora", exp)


# ------------------------------------------------------------------ recuperação após interrupção (kill real)
def _kill_no_meio_da_gravacao(arq, anc):
    fetch, _ = fetch_mock(SERIE)
    orig = CO.anexar

    def morre(caminho, candles_, agora):
        orig(caminho, candles_[:4], agora)                                         # 4 linhas completas do lote...
        with open(caminho, "ab") as f:
            f.write(b'{"close": 1.0, "hash": "cort')                              # ...e uma meia linha
            f.flush()
        os._exit(9)
    CO.anexar = morre
    CS.coletar_seguro(arq, anc, fetch=fetch, agora_ms=AGORA, dormir=lambda s: None)


def _kill_depois_de_gravar_antes_da_ancora(arq, anc):
    fetch, _ = fetch_mock(SERIE)

    def morre(*a, **k):
        os._exit(9)
    IN.gravar_ancora = morre
    CS.coletar_seguro(arq, anc, fetch=fetch, agora_ms=AGORA, dormir=lambda s: None)


@pytest.mark.parametrize("alvo", [_kill_no_meio_da_gravacao, _kill_depois_de_gravar_antes_da_ancora])
def test_kill_no_meio_do_lote_reverte_so_o_lote_e_retoma_sem_perder_nem_duplicar(tmp_path, alvo):
    coletar(tmp_path, serie=candles(2), agora=INICIO + 2 * DIA + 1000)             # ponto íntegro anterior (4 registros)
    antes = dados(tmp_path).read_bytes()
    ctx = mp.get_context("spawn")
    p = ctx.Process(target=alvo, args=(str(dados(tmp_path)), str(tmp_path / "ancora")))
    p.start()
    p.join(120)
    assert p.exitcode == 9
    assert dados(tmp_path).read_bytes() != antes                                   # a interrupção deixou o arquivo "sujo"
    r = coletar(tmp_path)                                                          # retomada
    assert r["recuperacao"]["lote_revertido_bytes"] > 0 and r["novos"] == ESPERADO - 4
    assert len(recs(tmp_path)) == ESPERADO and CO.verificar_cadeia(dados(tmp_path)) == ESPERADO
    assert dados(tmp_path).read_bytes().startswith(antes)                          # prefixo íntegro preservado byte a byte
    q = (tmp_path / "ancora" / "incompletas.bin").read_bytes()
    assert b"lote-nao-confirmado" in q and (b"cort" in q or alvo is _kill_depois_de_gravar_antes_da_ancora)    # nada apagado: foi para a quarentena
    assert IN.verificar_integridade(dados(tmp_path), tmp_path / "ancora")["ok"]
    assert not (tmp_path / "ancora" / "intencao.json").exists()


def test_linha_parcial_sem_intencao_e_isolada_e_nunca_apagada(tmp_path):
    coletar(tmp_path, serie=candles(2), agora=INICIO + 2 * DIA + 1000)
    with dados(tmp_path).open("ab") as f:
        f.write(b'{"symbol": "ETH')
    r = coletar(tmp_path)
    assert r["recuperacao"]["parcial_isolada"] and len(recs(tmp_path)) == ESPERADO
    assert b'{"symbol": "ETH' in (tmp_path / "ancora" / "incompletas.bin").read_bytes()


def test_arquivo_menor_que_o_da_execucao_interrompida_nao_e_alterado(tmp_path):
    coletar(tmp_path)
    IN.registrar_intencao(dados(tmp_path), tmp_path / "ancora")
    p = dados(tmp_path)
    p.write_bytes(p.read_bytes()[:100])
    antes = p.read_bytes()
    with pytest.raises(IN.ErroAncora, match="truncamento"):
        coletar(tmp_path)
    assert p.read_bytes() == antes


# ------------------------------------------------------------------ trava contra execuções simultâneas (processos reais)
def _segura_a_trava(pasta, pronto, solta):
    with TR.trava_exclusiva(pasta):
        pronto.set()
        solta.wait(60)


def _morre_com_a_trava(pasta, pronto):
    with TR.trava_exclusiva(pasta):
        pronto.set()
        time.sleep(0.5)
        os._exit(7)                                                                # kill: o arquivo de dono fica para trás


def test_trava_recusa_segunda_execucao_e_libera_ao_terminar(tmp_path):
    ctx = mp.get_context("spawn")
    pronto, solta = ctx.Event(), ctx.Event()
    p = ctx.Process(target=_segura_a_trava, args=(str(tmp_path / "t"), pronto, solta))
    p.start()
    assert pronto.wait(60)
    with pytest.raises(TR.ErroTrava, match="em andamento"):
        with TR.trava_exclusiva(tmp_path / "t"):
            pass
    solta.set()
    p.join(60)
    with TR.trava_exclusiva(tmp_path / "t") as info:
        assert info["dono_morto"] is None


def test_dono_morto_e_detectado_a_trava_nao_fica_presa_e_nenhum_dado_e_apagado(tmp_path):
    coletar(tmp_path)
    antes = dados(tmp_path).read_bytes()
    ctx = mp.get_context("spawn")
    pronto = ctx.Event()
    p = ctx.Process(target=_morre_com_a_trava, args=(str(tmp_path / "ancora"), pronto))
    p.start()
    p.join(60)
    assert p.exitcode == 7 and (tmp_path / "ancora" / "coletor.dono").exists()
    r = coletar(tmp_path)
    assert r["dono_anterior_morto"] is True and dados(tmp_path).read_bytes() == antes


def _coleta_concorrente(arq, anc, barreira, fila):
    fetch, _ = fetch_mock(SERIE)
    barreira.wait()
    try:
        r = CS.coletar_seguro(arq, anc, fetch=fetch, agora_ms=AGORA, dormir=lambda s: time.sleep(0.05))
        fila.put(("ok", r["novos"]))
    except TR.ErroTrava:
        fila.put(("trava", 0))


def test_varios_processos_coletando_ao_mesmo_tempo_nao_duplicam_nem_corrompem(tmp_path):
    ctx = mp.get_context("spawn")
    n = 5
    barreira, fila = ctx.Barrier(n), ctx.Queue()
    ps = [ctx.Process(target=_coleta_concorrente, args=(str(dados(tmp_path)), str(tmp_path / "ancora"), barreira, fila)) for _ in range(n)]
    for p in ps:
        p.start()
    res = [fila.get(timeout=180) for _ in ps]
    for p in ps:
        p.join(60)
        assert p.exitcode == 0
    assert sum(x for _, x in res) == ESPERADO                                      # cada candle entrou exatamente uma vez
    assert any(k == "ok" for k, _ in res)
    assert CO.verificar_cadeia(dados(tmp_path)) == ESPERADO
    assert IN.verificar_integridade(dados(tmp_path), tmp_path / "ancora")["ok"]


# ------------------------------------------------------------------ bloqueio técnico na VPS / produção
def test_sem_autorizacao_explicita_recusa_falha_fechada():
    with pytest.raises(TR.ErroAmbiente, match="PALACIO_COLETOR_AUTORIZADO"):
        TR.verificar_ambiente({}, "notebook-dev")
    with pytest.raises(TR.ErroAmbiente):
        TR.verificar_ambiente({"PALACIO_COLETOR_AUTORIZADO": "true"}, "notebook-dev")


def test_maquina_de_desenvolvimento_autorizada_passa():
    TR.verificar_ambiente(ENV_OK, "notebook-dev", existe=lambda p: False)


@pytest.mark.parametrize("extra", [{"PALACIO_AMBIENTE": "vps"}, {"PALACIO_AMBIENTE": "Production"}, {"PALACIO_API_TOKEN": "x"}, {"PALACIO_WORKER": "1"},
                                   {"PALACIO_RELEASE": "r1"}, {"PALACIO_CREDENCIAIS_CHAVE": "k"}])
def test_ambiente_ou_variaveis_de_producao_recusam(extra):
    with pytest.raises(TR.ErroAmbiente):
        TR.verificar_ambiente({**ENV_OK, **extra}, "notebook-dev", existe=lambda p: False)


def test_marcador_de_servico_no_disco_recusa_e_falha_ao_checar_tambem():
    with pytest.raises(TR.ErroAmbiente, match="marcador"):
        TR.verificar_ambiente(ENV_OK, "notebook-dev", existe=lambda p: p.startswith("/opt/palacio"))

    def quebra(p):
        raise OSError("sem acesso")
    with pytest.raises(TR.ErroAmbiente, match="falha fechada"):
        TR.verificar_ambiente(ENV_OK, "notebook-dev", existe=quebra)


@pytest.mark.parametrize("nome", ["srv1.hstgr.exemplo", "meu-vps-01", "palacio-prod", "", "HOSTINGER-X"])
def test_nome_de_maquina_de_servidor_ou_indeterminado_recusa_sem_vazar_o_nome(nome):
    with pytest.raises(TR.ErroAmbiente) as e:
        TR.verificar_ambiente(ENV_OK, nome, existe=lambda p: False)
    assert (nome.lower() not in str(e.value)) or not nome


def test_hostname_indeterminado_recusa(monkeypatch):
    def quebra():
        raise OSError("x")
    monkeypatch.setattr(TR.socket, "gethostname", quebra)
    with pytest.raises(TR.ErroAmbiente, match="falha fechada"):
        TR.verificar_ambiente(ENV_OK, existe=lambda p: False)


# ------------------------------------------------------------------ bloqueio de execução agendada / não interativa
@pytest.mark.parametrize("var", ["INVOCATION_ID", "JOURNAL_STREAM", "CRON", "CI", "GITHUB_ACTIONS", "KUBERNETES_SERVICE_HOST", "PALACIO_AGENDADO"])
def test_lancadores_agendados_conhecidos_recusam_mesmo_com_terminal(var):
    with pytest.raises(TR.ErroAmbiente, match="agendada"):
        TR.verificar_nao_agendado({var: "1"}, True, True)


def test_sem_terminal_recusa_e_com_terminal_passa():
    with pytest.raises(TR.ErroAmbiente, match="não interativa"):
        TR.verificar_nao_agendado({}, False, True)
    with pytest.raises(TR.ErroAmbiente, match="não interativa"):
        TR.verificar_nao_agendado({}, True, False)
    TR.verificar_nao_agendado({}, True, True)


def test_confirmacao_exige_o_desafio_aleatorio():
    assert TR.confirmar(lambda _: "CONFIRMO abc123", "abc123")
    assert not TR.confirmar(lambda _: "CONFIRMO", "abc123")
    assert not TR.confirmar(lambda _: "CONFIRMO outro", "abc123")
    assert not TR.confirmar(lambda _: (_ for _ in ()).throw(EOFError()), "abc123")
    vistos = set()
    for _ in range(5):
        TR.confirmar(lambda msg: vistos.add(msg) or "", None)
    assert len(vistos) > 1                                                         # o código muda a cada execução


def _main(tmp_path, **kw):
    fetch, _ = fetch_mock(SERIE)
    base = dict(env=ENV_OK, hostname="notebook-dev", stdin_tty=True, stdout_tty=True, desafio="k9k9k9", fetch=fetch, agora_ms=AGORA, dormir=lambda s: None)
    base.update(kw)
    return CS.main(["--arquivo", str(dados(tmp_path)), "--ancora-dir", str(tmp_path / "ancora")], **base)


def test_main_caminho_feliz_e_recusas(tmp_path):
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO") == 2                      # sem o código do desafio
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO k9k9k9", stdin_tty=False) == 3     # `echo CONFIRMO |` (sem TTY)
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO k9k9k9", env={}) == 3               # sem autorização explícita
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO k9k9k9", env={**ENV_OK, "INVOCATION_ID": "x"}) == 3
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO k9k9k9", hostname="srv9") == 3
    assert not dados(tmp_path).exists()                                            # nada foi gravado nas recusas
    assert _main(tmp_path, entrada=lambda _: "CONFIRMO k9k9k9") == 0
    assert CO.verificar_cadeia(dados(tmp_path)) == ESPERADO
    saida = tmp_path / "exp.json"
    assert CS.main(["--arquivo", str(dados(tmp_path)), "--ancora-dir", str(tmp_path / "ancora"), "--exportar-ancora", str(saida)], entrada=lambda _: "CONFIRMO k9k9k9",
                   env=ENV_OK, hostname="notebook-dev", stdin_tty=True, stdout_tty=True, desafio="k9k9k9") == 0
    assert json.loads(saida.read_text())["n"] == ESPERADO


def test_main_recusa_arquivo_dentro_do_repositorio_e_ancora_na_mesma_pasta(tmp_path):
    base = dict(env=ENV_OK, hostname="notebook-dev", stdin_tty=True, stdout_tty=True, desafio="k9k9k9", entrada=lambda _: "CONFIRMO k9k9k9")
    assert CS.main(["--arquivo", str(ROOT / "x.jsonl")], **base) == 4
    assert CS.main(["--arquivo", str(dados(tmp_path)), "--ancora-dir", str(dados(tmp_path).parent)], **base) == 4


def test_echo_confirmo_por_pipe_em_processo_real_e_recusado(tmp_path):
    env = {**os.environ, "PALACIO_COLETOR_AUTORIZADO": "1"}
    for v in ("INVOCATION_ID", "CI", "GITHUB_ACTIONS", "PALACIO_AMBIENTE"):
        env.pop(v, None)
    r = subprocess.run([sys.executable, str(PRO / "pr_coletor_seguro.py"), "--arquivo", str(dados(tmp_path))], input="CONFIRMO\n", capture_output=True, text=True, env=env,
                       timeout=60)
    assert r.returncode != 0 and not dados(tmp_path).exists()
    assert "não interativa" in r.stderr or "recusado" in r.stderr


def test_modulos_novos_nao_tem_rede_nem_segredos():
    for nome in ("pr_trava.py", "pr_integridade.py", "pr_coletor_seguro.py"):
        t = (PRO / nome).read_text(encoding="utf-8")
        assert "urllib" not in t and "requests" not in t and "socket.socket" not in t


def test_codigo_e_protocolo_originais_intactos_e_modulos_novos_ancorados():
    h = {k: SP.hash_canonico((PRO.parent / k).read_bytes()) for k in SP.HASHES_CODIGO_CONGELADO}
    assert h == SP.HASHES_CODIGO_CONGELADO
    assert SP.HASHES_CODIGO_CONGELADO["prospectivo/pr_coletor.py"] == "202956464deb28e8be4888a9d830b12018b7f53d1d799f2e065bfde34745a350"      # valor de 2026-12-21
    assert SP.HASHES_CODIGO_CONGELADO["prospectivo/pr_avaliador.py"] == "74cc27af5a62442bcb78d839844de8b080971774fa7ef3b4f49d8180e4d12ded"
    assert SP.HASH_PROTOCOLO_ANCORA == "e708f12a59ac1da1b87f18e24cde34159e5addb0cccaa44da32a66493f4f195f"
    assert {"prospectivo/pr_trava.py", "prospectivo/pr_integridade.py", "prospectivo/pr_coletor_seguro.py"} <= set(SP.HASHES_CODIGO_CONGELADO)
