"""Testes da operação contínua (Fase 06.3): instância única, consumo, alertas, saúde, registro prospectivo, backup."""
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "operacao"))
sys.path.insert(0, str(HERE.parent / "fase06"))
sys.path.insert(0, str(HERE.parent / "fase06" / "ops"))
sys.path.insert(0, str(HERE.parent / "fase061"))
import backup_pesquisa as bk  # noqa: E402
import preservacao as pv  # noqa: E402
import registro_prospectivo as rp  # noqa: E402
import supervisao as sv  # noqa: E402
from forward import Forward  # noqa: E402

H = 3_600_000
D = 86_400_000


def test_instancia_unica(tmp_path):
    with sv.InstanciaUnica(tmp_path):
        with pytest.raises(sv.InstanciaJaAtiva):
            with sv.InstanciaUnica(tmp_path):
                pass
    with sv.InstanciaUnica(tmp_path):  # liberada ao sair
        pass


def test_instancia_unica_entre_processos(tmp_path):
    code = ("import sys; sys.path.insert(0, %r); import supervisao as sv\n"
            "try:\n  sv.InstanciaUnica(%r).__enter__(); print('obteve')\n"
            "except sv.InstanciaJaAtiva: print('recusou')") % (str(HERE / "operacao"), str(tmp_path))
    with sv.InstanciaUnica(tmp_path):
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()
    assert out == "recusou"


def test_consumo_limita_e_zera_no_dia_seguinte(tmp_path):
    t = [1_800_000_000.0]
    c = sv.Consumo(tmp_path, max_requisicoes=2, max_bytes=10**9, relogio=lambda: t[0])
    for _ in range(2):
        c.antes()
        c.depois(100)
    with pytest.raises(sv.LimiteDeConsumo):
        c.antes()
    assert c.estado()["bloqueado"] and c.estado()["bytes"] == 200
    t[0] += 86400
    c.antes()  # novo dia UTC
    assert c.estado()["requisicoes"] == 0


def test_alerta_so_sai_com_webhook_do_proprietario(tmp_path, monkeypatch):
    monkeypatch.delenv("PALACIO_ALERTA_WEBHOOK", raising=False)
    assert sv.alertar(tmp_path, "teste") is False
    enviados = []
    monkeypatch.setenv("PALACIO_ALERTA_WEBHOOK", "https://exemplo.invalid/gancho")
    assert sv.alertar(tmp_path, "caiu", enviar=lambda url, m: enviados.append(m)) is True
    assert enviados == ["caiu"]
    linhas = (tmp_path / "alertas.jsonl").read_text("utf-8").splitlines()
    assert [json.loads(l)["alerta"] for l in linhas] == ["teste", "caiu"]


def test_saude(tmp_path):
    assert sv.saude(tmp_path)[0] is False
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time(), "estado": "ok"}), "utf-8")
    sv.registrar_falha(tmp_path, "hora", "OSError('x')")
    ok, info = sv.saude(tmp_path)
    assert ok and info["falhas_24h"] == 1
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time() - 3 * 3600, "estado": "ok"}), "utf-8")
    assert sv.saude(tmp_path)[0] is False


def test_saude_pela_linha_de_comando(tmp_path):
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time(), "estado": "ok"}), "utf-8")
    env = {"PALACIO_PESQUISA_DIR": str(tmp_path), "PATH": ""}
    worker = HERE.parent / "fase06" / "ops" / "worker.py"
    r = subprocess.run([sys.executable, str(worker), "--saude"], capture_output=True, text=True, env={**__import__("os").environ, **env})
    assert r.returncode == 0 and json.loads(r.stdout)["saudavel"] is True
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time(), "estado": "parado"}), "utf-8")
    r = subprocess.run([sys.executable, str(worker), "--saude"], capture_output=True, text=True, env={**__import__("os").environ, **env})
    assert r.returncode == 1


def test_log_rotativo(tmp_path):
    log = sv.log_rotativo(tmp_path)
    log.info("linha")
    for h in log.handlers:
        h.flush()
    assert "linha" in (tmp_path / "trabalhador.log").read_text("utf-8")
    assert log.handlers[0].maxBytes == 5 * 1024 * 1024 and log.handlers[0].backupCount == 5


# ---------------------------------------------------------------- registro prospectivo
def forward_com_previsao(tmp_path, inicio=0):
    fw = Forward(tmp_path / "p.sqlite")
    fw.start(inicio)
    pid = fw.predict(now_ms=inicio + 10, config="tendencia/1d/BTCUSDT/[20, 50]", version="abc", hypothesis="h",
                     target_start_ms=inicio + D, target_end_ms=inicio + 2 * D, position=1.0, probability=None,
                     evidence={"decidido_no_fechamento_de": inicio, "familia": "tendencia", "parametro": [20, 50]})
    return fw, pid


def test_previsao_antiga_ganha_detalhe_derivado_sem_ser_alterada(tmp_path):
    fw, pid = forward_com_previsao(tmp_path)
    antes = fw.db.execute("SELECT * FROM previsoes").fetchall()
    assert rp.completar_antigas(fw.db) == 1 and rp.completar_antigas(fw.db) == 0
    assert fw.db.execute("SELECT * FROM previsoes").fetchall() == antes
    linha = rp.linhas(fw.db)[0]
    assert linha["origem"] == "derivado_do_registro_original" and linha["ativo"] == "BTCUSDT" and linha["horizonte"] == "1d"
    assert linha["estado"] == "aguardando_fim_do_periodo" and linha["resultado_observado"] is None
    with pytest.raises(sqlite3.DatabaseError):
        fw.db.execute("UPDATE previsoes_detalhe SET motivo = 'outro'")
    with pytest.raises(sqlite3.DatabaseError):
        fw.db.execute("DELETE FROM previsoes_detalhe")


def test_detalhe_completo_e_resultado_so_depois_do_fim(tmp_path):
    fw, pid = forward_com_previsao(tmp_path)
    rp.preparar(fw.db)
    rp.detalhar(fw.db, pid, dados={"candles_considerados": 400, "sha256_fechamentos": "ab"}, motivo="regra", agentes=["ATLAS"])
    with pytest.raises(sqlite3.DatabaseError):
        fw.settle(now_ms=D + 5, prediction_id=pid, gross_return=0.01, cost=0.001)  # antes do fim do alvo
    fw.settle(now_ms=2 * D, prediction_id=pid, gross_return=0.02, cost=0.0015)
    l = rp.linhas(fw.db)[0]
    assert l["origem"] == "registro_original" and l["agentes"] == ["ATLAS"] and l["dados_considerados"]["candles_considerados"] == 400
    assert abs(l["resultado_observado"]["liquido_da_posicao_pct"] - 1.85) < 1e-9
    for k in ("registrado_utc", "ativo", "horizonte", "versao_estrategia", "previsao", "motivo"):
        assert l[k]


def test_relatorios_incluem_72h_e_nao_mostram_periodo_incompleto(tmp_path):
    fw, pid = forward_com_previsao(tmp_path)
    fw.settle(now_ms=2 * D, prediction_id=pid, gross_return=0.02, cost=0.0015)
    r = rp.relatorios(fw.db, 2 * D + 1)
    assert list(r["horizontes"]) == ["24h", "48h", "72h", "7d", "15d", "30d", "60d", "90d"]
    assert r["horizontes"]["72h"]["estado"] == "nao_transcorrido" and "por_configuracao" not in r["horizontes"]["72h"]
    assert r["horizontes"]["48h"]["estado"] == "concluido"
    cfg = r["horizontes"]["48h"]["por_configuracao"]["tendencia/1d/BTCUSDT/[20, 50]"]
    assert abs(cfg["retorno_liquido_pct"] - 1.85) < 1e-9 and abs(cfg["comprar_e_manter_mesmo_periodo_pct"] - 2.0) < 1e-9
    cmp = cfg["comparacao"]                                   # Fase 06.4: caixa e comprar e manter com custos
    assert cmp["caixa_pct"] == 0.0 and abs(cmp["comprar_e_manter_liquido_pct"] - (1.02 * 0.9985 ** 2 - 1) * 100) < 1e-9
    assert cmp["exposicao_pct"] == 100.0 and cmp["drawdown_max_regra_pct"] == 0.0
    # 100% exposta: a referência de exposição equivalente é o próprio comprar e manter líquido
    assert abs(cmp["comprar_e_manter_exposicao_equivalente_pct"] - cmp["comprar_e_manter_liquido_pct"]) < 1e-12
    assert cmp["aleatorio_custos_equivalentes"]["sorteios"] == 1000
    assert cfg["amostra"] == {"suficiente_para_conclusao": False, "minimo": 30, "leitura": "inconclusivo"}


def test_previsao_retroativa_e_recusada(tmp_path):
    fw, _ = forward_com_previsao(tmp_path)
    with pytest.raises(sqlite3.DatabaseError):
        fw.predict(now_ms=5 * D, config="x/1d/BTCUSDT/1", version="v", hypothesis="h", target_start_ms=4 * D,
                   target_end_ms=5 * D, position=1.0, probability=None, evidence={})


def test_trabalhador_nao_duplica_previsao_nem_passo(tmp_path, monkeypatch):
    import lab
    import worker
    monkeypatch.setattr(worker, "RUNTIME", tmp_path)
    fw = Forward(tmp_path / "p.sqlite")
    fw.start(0)
    rp.preparar(fw.db)
    n = 24 * 60
    t = np.arange(n, dtype=np.int64) * H
    c = 100 + np.cumsum(np.sin(np.arange(n) / 50))
    b = lab.Bars("BTCUSDT", "1h", t, c, c + 1, c - 1, c, np.ones(n), np.full(n, 1e6))
    cfg = {"familia": "tendencia", "tf": "1d", "ativo": "BTCUSDT", "parametro": [5, 10]}
    d = lab.resample(b, "1d")
    target = lab.signal("tendencia", d, (5, 10))
    agora = int(d.t[-1]) + D + 60_000
    for _ in range(3):
        worker.forward_step(fw, cfg, "tendencia/1d/BTCUSDT/[5, 10]", d, target, agora)
    assert fw.db.execute("SELECT COUNT(*) FROM previsoes").fetchone()[0] == 1
    assert fw.db.execute("SELECT COUNT(*) FROM previsoes_detalhe").fetchone()[0] == 1
    det = rp.linhas(fw.db)[0]
    assert det["ativo"] == "BTCUSDT" and det["origem"] == "registro_original"
    assert det["dados_considerados"]["candles_considerados"] == len(d) and len(det["dados_considerados"]["sha256_fechamentos"]) == 64


# ---------------------------------------------------------------- backup
def test_backup_verifica_retem_e_restaura(tmp_path):
    rt = tmp_path / "rt"
    rt.mkdir()
    con = sqlite3.connect(rt / "prospectivo.sqlite")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE x(a)")
    con.execute("INSERT INTO x VALUES (1)")
    con.commit()
    (rt / "checkpoint.json").write_text('{"carteiras": {}}', "utf-8")
    (rt / "trabalhador.lock").write_text("{}", "utf-8")
    dest = tmp_path / "bk"
    feitos = []
    for i in range(3):
        p = bk.uma_vez(rt, dest, manter=2)
        feitos.append(p)
        time.sleep(1.1)  # nomes por segundo
    assert len(list(dest.glob("*.tar.gz"))) == 2 and len(list(dest.glob("*.manifest.json"))) == 2
    assert not feitos[0].exists()
    man = pv.verificar(feitos[-1])
    assert not any(k.endswith(".lock") for k in man["arquivos"])
    out = tmp_path / "volta"
    pv.restaurar(feitos[-1], out)
    assert sqlite3.connect(out / "worker_prospectivo" / "prospectivo.sqlite").execute("SELECT a FROM x").fetchone() == (1,)
    con.close()


def test_vigia_alerta_uma_vez_por_mudanca(tmp_path, monkeypatch):
    import vigia
    monkeypatch.delenv("PALACIO_ALERTA_WEBHOOK", raising=False)
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time(), "estado": "ok"}), "utf-8")
    assert vigia.verificar(tmp_path)["alertou"] is False          # começou saudável: nada a avisar
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time() - 5 * 3600, "estado": "ok"}), "utf-8")
    assert vigia.verificar(tmp_path)["alertou"] is True           # caiu
    assert vigia.verificar(tmp_path)["alertou"] is False          # continua caído: não repete
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": time.time(), "estado": "ok"}), "utf-8")
    assert vigia.verificar(tmp_path)["alertou"] is True           # voltou
    msgs = [json.loads(l)["alerta"] for l in (tmp_path / "alertas.jsonl").read_text("utf-8").splitlines()]
    assert len(msgs) == 2 and "indisponível" in msgs[0] and "normal" in msgs[1]


def test_arquivos_de_implantacao_sao_coerentes():
    import yaml
    dep = HERE / "deploy"
    comp = yaml.safe_load((dep / "docker-compose.pesquisa.yml").read_text("utf-8"))
    assert set(comp["services"]) == {"trabalhador", "backup", "vigia"}
    for s in comp["services"].values():
        assert s["restart"] == "unless-stopped" and s["logging"]["options"]["max-size"]
        assert "no-new-privileges:true" in s["security_opt"]
    texto = (dep / "docker-compose.pesquisa.yml").read_text("utf-8") + (dep / "Dockerfile.pesquisa").read_text("utf-8")
    for proibido in ("BINANCE_API", "SECRET", "PASSWORD=", "api_key"):
        assert proibido not in texto
    docker = (dep / "Dockerfile.pesquisa").read_text("utf-8")
    raiz = HERE.parent.parent
    for linha in docker.splitlines():
        if linha.startswith("COPY "):
            for origem in linha.split()[1:-1]:
                assert (raiz / origem).exists(), origem
    assert "--saude" in docker and json.loads((dep / "configs.json").read_text("utf-8")) == {"configuracoes": []}


def test_registro_das_regras_nao_muda_a_chave_das_previsoes():
    reg = json.loads((HERE / "observacao" / "regras_em_observacao.json").read_text("utf-8"))
    chaves = [f'{c["familia"]}/{c["tf"]}/{c["ativo"]}/{json.dumps(c["parametro"])}' for c in reg["configuracoes"]]
    assert chaves == ["tendencia/1d/BTCUSDT/[20, 50]", "regime/4h/ETHUSDT/200"]  # chaves das 4 previsões gravadas
    for c in reg["configuracoes"]:
        for campo in ("nome", "versao", "parametro", "custos", "referencias", "inicio_observacao_utc"):
            assert c[campo], campo
        assert c["estado"].startswith("observacao")


# ---------------------------------------------------------------- Fase 06.4: retomada e prontidão
def _sintetico(con, simbolo, ate_ms, inicio_ms):
    rows = []
    for t in range(inicio_ms, ate_ms - H + 1, H):
        p = 100 + 10 * np.sin(t / H / 90)
        rows.append((simbolo, t, p, p + 1, p - 1, p * 1.001, 10.0, 1e6))
    con.executemany("INSERT OR IGNORE INTO candles VALUES (?,?,?,?,?,?,?,?)", rows)
    con.commit()


def _rodar(pasta, monkeypatch, horas, cair_depois_de=None):
    """Roda o laço do trabalhador hora a hora; cair_depois_de simula queda entre gravar passos e gravar o checkpoint."""
    import importlib
    import worker
    importlib.reload(worker)
    monkeypatch.setattr(worker, "RUNTIME", pasta)
    inicio = horas[0] - 400 * H
    monkeypatch.setattr(worker, "fetch_missing", lambda con, s, now: _sintetico(con, s, now, inicio))
    con = worker.db()
    state = worker.load_checkpoint()
    cfgs = [{"familia": "tendencia", "tf": "4h", "ativo": "BTCUSDT", "parametro": [5, 20]}]
    for h in horas:
        con.execute("INSERT OR IGNORE INTO fila (hora, estado) VALUES (?, 'pendente')", (h,))
        for (hh,) in con.execute("SELECT hora FROM fila WHERE estado != 'feito' ORDER BY hora").fetchall():
            worker.step(con, hh, cfgs, state, None)
            if cair_depois_de == hh:
                con.close()
                return None  # queda: passos gravados, checkpoint e fila NÃO
            worker.save_checkpoint(state)
            con.execute("UPDATE fila SET estado='feito' WHERE hora=?", (hh,))
            con.commit()
    passos = con.execute("SELECT config, hora, posicao, retorno_liquido, patrimonio FROM passos ORDER BY 1,2").fetchall()
    fila = con.execute("SELECT hora, estado FROM fila ORDER BY hora").fetchall()
    con.close()
    return state, passos, fila


def test_reinicio_retoma_do_checkpoint_sem_duplicar(tmp_path, monkeypatch):
    base = 1_790_000_000_000 - 1_790_000_000_000 % (4 * H)
    horas = [base + i * H for i in range(30)]
    ref_state, ref_passos, ref_fila = _rodar(tmp_path / "continuo", monkeypatch, horas)
    assert len(ref_passos) >= 5 and ref_state["carteiras"]  # houve passos de carteira de fato
    pasta = tmp_path / "com_queda"
    assert _rodar(pasta, monkeypatch, horas[:20], cair_depois_de=horas[12]) is None   # cai no meio
    state, passos, fila = _rodar(pasta, monkeypatch, horas)                            # reinicia do checkpoint
    assert passos == ref_passos                       # nenhum passo duplicado nem diferente
    assert state == ref_state                         # carteira de papel idêntica à execução sem queda
    assert fila == ref_fila and all(e == "feito" for _, e in fila) and len(fila) == len(set(h for h, _ in fila))


def test_status_distingue_iniciado_de_pronto(tmp_path, monkeypatch):
    agora = 1_790_000_000_000
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": agora / 1000, "estado": "iniciado"}), "utf-8")
    st = sv.status(tmp_path, agora)
    assert st["processo_ativo"] and not st["pronto_para_analisar"] and "banco" in st["motivo_nao_pronto"]
    horas = [agora - agora % H - (5 - i) * H for i in range(5)]
    _rodar(tmp_path, monkeypatch, horas)
    st = sv.status(tmp_path, agora)
    assert st["processo_ativo"] and not st["pronto_para_analisar"]
    assert st["motivo_nao_pronto"].startswith("processo iniciado")
    (tmp_path / "heartbeat.json").write_text(json.dumps({"ts": agora / 1000, "estado": "ok"}), "utf-8")
    st = sv.status(tmp_path, agora)
    assert st["pronto_para_analisar"] and st["ultimo_ciclo_concluido"]["hora_do_candle_ms"] == horas[-1]
    assert st["proxima_execucao_ms"] > agora and st["duplicacoes"] == {"ciclos_por_hora": 0, "passos_por_config_hora": 0}
    assert 0 <= st["idade_dos_dados_s"]["BTCUSDT"] <= 7200
    st = sv.status(tmp_path, agora + 5 * H)                       # dados velhos: processo vivo, mas não pronto
    assert not st["pronto_para_analisar"]


def test_espera_usa_relogio_de_parede_e_sobrevive_a_suspensao(tmp_path, monkeypatch):
    """Fase 06.4: com o PC suspenso o tempo suspenso não pode ser perdido (ciclo de 04:02 de 14/12 não rodou)."""
    monkeypatch.setenv("PALACIO_PESQUISA_DIR", str(tmp_path))
    import worker
    H = 3_600_000
    assert worker.proximo_ciclo_ms(10 * H + 5) == 11 * H + 120_000
    relogio = {"t": 10 * 3600.0}
    chamadas = []

    def dormir(s):  # a primeira "soneca" volta 2 h depois: o PC ficou suspenso
        chamadas.append(s)
        relogio["t"] += 7200 if len(chamadas) == 1 else s

    worker._esperar_ate(worker.proximo_ciclo_ms(int(relogio["t"] * 1000)), agora=lambda: relogio["t"], dormir=dormir)
    assert len(chamadas) == 1            # acordou, viu que o horário passou e saiu na hora


def test_exposicao_equivalente_usa_a_fracao_comprada(tmp_path):
    """Regra em caixa metade do tempo: a referência justa fica metade no ativo, com os mesmos custos."""
    fw, pid = forward_com_previsao(tmp_path)
    pid2 = fw.predict(now_ms=D + 1, config="tendencia/1d/BTCUSDT/[20, 50]", version="v1", hypothesis="h",
                      target_start_ms=2 * D, target_end_ms=3 * D, position=0.0, probability=None, evidence={})
    fw.settle(now_ms=2 * D, prediction_id=pid, gross_return=0.02, cost=0.0015)
    fw.settle(now_ms=3 * D, prediction_id=pid2, gross_return=-0.01, cost=0.0)
    cmp = rp.relatorios(fw.db, 3 * D + 1)["horizontes"]["72h"]["por_configuracao"]["tendencia/1d/BTCUSDT/[20, 50]"]["comparacao"]
    assert cmp["exposicao_pct"] == 50.0
    esperado = 0.5 * (1.02 * 0.99 * 0.9985 ** 2 - 1) * 100
    assert abs(cmp["comprar_e_manter_exposicao_equivalente_pct"] - esperado) < 1e-9


def test_referencia_aleatoria_tem_mesma_exposicao_custos_e_e_reproduzivel():
    pos, ret = [1.0, 0.0, 1.0, 0.0], [0.02, -0.01, 0.01, 0.03]
    a = rp.aleatorio_custos_equivalentes(pos, ret, "cfg", regra_pct=1.0)
    assert a == rp.aleatorio_custos_equivalentes(pos, ret, "cfg", regra_pct=1.0)        # semente fixa
    assert a["sorteios"] == 1000 and a["p5_pct"] <= a["p50_pct"] <= a["p95_pct"]
    assert 0 <= a["regra_acima_de_pct_dos_sorteios"] <= 100
    # sempre comprado: todo sorteio é igual ao comprar e manter com entrada e saída
    b = rp.aleatorio_custos_equivalentes([1.0] * 3, [0.01, 0.01, 0.01], "x", regra_pct=0.0)
    esperado = ((1 + 0.01 - 0.0015) * 1.01 * 1.01 * (1 - 0.0015) - 1) * 100   # mesma contabilidade da regra
    assert abs(b["p5_pct"] - esperado) < 1e-9 and b["p5_pct"] == b["p95_pct"]
    # sempre em caixa: zero, sem custo
    assert rp.aleatorio_custos_equivalentes([0.0] * 3, [0.05, -0.05, 0.0], "y", regra_pct=0.0)["p95_pct"] == 0.0
