"""Fase 16: Telegram somente leitura, só o proprietário, vínculo por código + painel com 2FA, fila persistente."""
import re
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from palacio.api.app import create_app  # noqa: E402
from palacio.auth import Auth  # noqa: E402
from palacio.telegram_bot import Bot, Telegram, TelegramErro  # noqa: E402
from test_access import URL, bearer, jwks  # noqa: E402
from test_service_api import make  # noqa: E402

TOKEN = "123456789:" + "A" * 35
DONO, OUTRO = 111, 222


class FakeTG:
    def __init__(self):
        self.enviadas, self.updates, self.fora_do_ar = [], [], False

    def __call__(self, url, payload, timeout):
        assert TOKEN in url                                   # o token só vai na URL da API, nunca no texto
        metodo = url.rsplit("/", 1)[1]
        if self.fora_do_ar:
            raise OSError(f"rede caiu ao chamar {url}")         # o erro contém o token: tem de sair limpo
        if metodo == "getUpdates":
            ups = [u for u in self.updates if u["update_id"] >= payload.get("offset", 0)]
            return {"ok": True, "result": ups}
        if metodo == "sendMessage":
            self.enviadas.append((payload["chat_id"], payload["text"]))
            return {"ok": True, "result": {"message_id": len(self.enviadas)}}
        if metodo == "getMe":
            return {"ok": True, "result": {"username": "palacio_bot"}}
        return {"ok": False, "error_code": 404, "description": "Not Found"}


def msg(chat, texto, uid=1, tipo="private"):
    return {"update_id": uid, "message": {"chat": {"id": chat, "type": tipo}, "from": {"username": "dono"}, "text": texto}}


@pytest.fixture
def ambiente(tmp_path):
    svc = make(tmp_path)
    svc.run_once()
    fake = FakeTG()
    agora = [datetime.now(timezone.utc).replace(microsecond=0)]   # a API usa o relógio real
    bot = Bot(svc, Telegram(TOKEN, post=fake), env={}, clock=lambda: agora[0])
    client = TestClient(create_app(svc, token="segredo", start_worker=False,
                                   auth=Auth(svc.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"}, "segredo", jwks)))
    return svc, fake, bot, client, agora


def vincular(fake, bot, client):
    fake.updates.append(msg(DONO, "/start", 1))
    bot.ciclo(timeout=0)
    codigo = re.search(r"\b(\d{6})\b", fake.enviadas[-1][1]).group(1)
    r = client.put("/api/telegram/vinculo", json={"codigo": codigo}, headers=bearer("proprietario"))
    assert r.status_code == 200, r.text
    return codigo


def test_token_invalido_e_erro_sem_token():
    with pytest.raises(TelegramErro):
        Telegram("abc")
    fake = FakeTG()
    fake.fora_do_ar = True
    with pytest.raises(TelegramErro) as e:
        Telegram(TOKEN, post=fake).call("getMe")
    assert TOKEN not in str(e.value) and "<token>" in str(e.value)


def test_vinculo_exige_codigo_e_proprietario_com_2fa(ambiente):
    svc, fake, bot, client, agora = ambiente
    fake.updates.append(msg(DONO, "/start", 1))
    bot.ciclo(timeout=0)
    assert "Código de vínculo" in fake.enviadas[-1][1]
    assert client.put("/api/telegram/vinculo", json={"codigo": "000000"}, headers=bearer("administrador")).status_code == 403
    assert client.put("/api/telegram/vinculo", json={"codigo": "000000"}, headers=bearer("proprietario", aal="aal1")).status_code in (401, 403)
    r = client.put("/api/telegram/vinculo", json={"codigo": "999999"}, headers=bearer("proprietario"))
    assert r.status_code == 409 and "incorreto" in r.json()["detail"]
    codigo = re.search(r"\b(\d{6})\b", fake.enviadas[-1][1]).group(1)
    assert client.put("/api/telegram/vinculo", json={"codigo": codigo}, headers=bearer("proprietario")).status_code == 200
    st = client.get("/api/telegram", headers=bearer("proprietario")).json()
    assert st["vinculado"] and st["chat"]["final"] == str(DONO)[-4:] and "token" not in str(st).lower().replace("token_configurado", "")


def test_codigo_expira_e_grupo_recusado(ambiente):
    svc, fake, bot, client, agora = ambiente
    fake.updates.append(msg(-5, "/start", 1, tipo="group"))
    bot.ciclo(timeout=0)
    assert "privada" in fake.enviadas[-1][1]
    fake.updates.append(msg(DONO, "/start", 2))
    bot.ciclo(timeout=0)
    codigo = re.search(r"\b(\d{6})\b", fake.enviadas[-1][1]).group(1)
    agora[0] += timedelta(minutes=11)
    with pytest.raises(ValueError, match="nenhum pedido"):
        bot.vincular(codigo, "u1")


def test_so_o_chat_vinculado_consulta_e_nenhuma_acao_existe(ambiente):
    svc, fake, bot, client, agora = ambiente
    vincular(fake, bot, client)
    n = len(fake.enviadas)
    fake.updates.append(msg(OUTRO, "/carteira", 5))
    bot.ciclo(timeout=0)
    assert len(fake.enviadas) == n                           # estranho: nenhuma informação
    for i, cmd in enumerate(("/status", "/carteira", "/agentes", "/lucro", "/risco", "/reunioes", "/estrategias",
                             "/custos", "/relatorio", "/ajuda"), start=10):
        fake.updates.append(msg(DONO, cmd, i))
    bot.ciclo(timeout=0)
    respostas = [t for c, t in fake.enviadas[n:] if c == DONO]
    assert len(respostas) == 10 and not any("indisponível agora" in t for t in respostas), respostas
    fake.updates.append(msg(DONO, "/comprar BTC", 30))
    fake.updates.append(msg(DONO, "/autorizar_gastos", 31))
    bot.ciclo(timeout=0)
    assert all("só existem consultas" in t for _, t in fake.enviadas[-2:])
    assert not svc.store.fills()                              # nada foi negociado


def test_notificacoes_sem_repeticao_com_recuperacao_e_reinicio(ambiente):
    svc, fake, bot, client, agora = ambiente
    vincular(fake, bot, client)
    bot.enviar_fila()                                         # mensagem de confirmação do vínculo
    svc.store.log("meeting", {"id": "m1", "at": agora[0].isoformat(), "symbol": "BTCUSDT", "reports": [],
                              "decision": {"action": "BUY", "rationale": "tendência confirmada"}})
    bot.verificar()
    bot.verificar()                                           # segunda rodada: nada repetido
    fake.fora_do_ar = True
    assert bot.enviar_fila() == 0                             # falha: fica guardada com nova tentativa
    pend = svc.store.db.execute("SELECT tentativas, erro FROM telegram_saida WHERE enviada_em IS NULL")
    assert pend and any(t == 1 for t, _ in pend) and not any(TOKEN in (e or "") for _, e in pend)
    fake.fora_do_ar = False
    novo = Bot(svc, Telegram(TOKEN, post=fake), env={}, clock=lambda: agora[0] + timedelta(minutes=2))   # "reinício"
    while novo.enviar_fila():                                 # entrega tudo o que ficou na fila
        pass
    magnus = [t for _, t in fake.enviadas if "MAGNUS decidiu BUY" in t]
    assert len(magnus) == 1
    assert novo.enviar_fila() == 0                            # nada reenviado


def test_relatorio_as_21h_brt_uma_vez(ambiente):
    svc, fake, bot, client, agora = ambiente
    vincular(fake, bot, client)
    agora[0] = datetime(2026, 12, 16, 0, 5, tzinfo=timezone.utc)   # 21:05 BRT de 15/12
    bot.verificar()
    bot.verificar()
    chaves = [r[0] for r in svc.store.db.execute("SELECT chave FROM telegram_saida WHERE chave LIKE 'relatorio:%'")]
    assert chaves == ["relatorio:2026-12-15"]


def test_limite_de_envios_por_hora(ambiente):
    svc, fake, bot, client, agora = ambiente
    vincular(fake, bot, client)
    for i in range(30):
        bot.enfileirar(f"x:{i}", f"m{i}")
    assert bot.enviar_fila() == 20 and bot.enviar_fila() == 0     # 20 por hora; o resto espera na fila
    assert svc.store.db.execute("SELECT COUNT(*) FROM telegram_saida WHERE enviada_em IS NULL")[0][0] > 0


def test_fase17_relatorio_da_manha_gerado_salvo_e_servido(ambiente, tmp_path, monkeypatch):
    from palacio import relatorio_manha as rm
    svc, fake, bot, client, agora = ambiente
    monkeypatch.setenv("PALACIO_RELATORIOS_DIR", str(tmp_path / "manha"))
    r = rm.gerar(svc, env={"PALACIO_RELATORIOS_DIR": str(tmp_path / "manha")})
    assert len(r["agentes"]) == 24 and r["dinheiro_real"] is False and "## 12. Próximas melhorias" in r["texto"]
    assert any("Telegram" in p for p in r["pendencias_do_proprietario"])
    rm.salvar(r, env={"PALACIO_RELATORIOS_DIR": str(tmp_path / "manha")})
    resp = client.get("/api/relatorio-manha", headers=bearer("administrador"))
    assert resp.status_code == 200 and resp.json()["reunioes"]["total"] >= 1
    assert client.get("/api/relatorio-manha", headers=bearer("operador")).status_code == 403


def test_fase17_cli_despacha_cada_comando_para_o_modulo_certo(monkeypatch):
    import sys
    from palacio import __main__ as cli, relatorio_manha, telegram_bot
    chamados = []
    monkeypatch.setattr(relatorio_manha, "main", lambda: chamados.append("manha") or 0)
    monkeypatch.setattr(telegram_bot, "main", lambda verificar_so=False: chamados.append(("tg", verificar_so)) or 0)
    for cmd in ("relatorio-manha", "telegram", "telegram-verificar"):
        monkeypatch.setattr(sys, "argv", ["palacio", cmd])
        assert cli.main() == 0
    assert chamados == ["manha", ("tg", False), ("tg", True)]
