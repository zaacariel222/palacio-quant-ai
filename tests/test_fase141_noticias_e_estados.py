"""Fase 14.1: notícias de várias fontes gratuitas (atualidade + deduplicação) e estados reais dos agentes."""
import time
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

from palacio.data.intelligence import Intelligence, deduplicar


def _rss(*itens):
    corpo = "".join(f"<item><title>{t}</title><link>{u}</link><pubDate>{format_datetime(d)}</pubDate></item>" for t, u, d in itens)
    return f"<rss><channel>{corpo}</channel></rss>".encode()


def test_noticias_alternativas_atuais_deduplicadas_e_429_nao_insiste():
    agora = datetime.now(timezone.utc)
    chamadas = {"coindesk": 0}

    def get(url):
        if "coindesk" in url:
            chamadas["coindesk"] += 1
            import urllib.error
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
        if "decrypt" in url:
            return _rss(("Bitcoin ETF sees record inflows as price climbs", "https://decrypt.co/1", agora - timedelta(hours=1)),
                        ("Old story", "https://decrypt.co/old", agora - timedelta(hours=30)),
                        ("Future dated", "https://decrypt.co/fut", agora + timedelta(hours=2)))
        if "theblock" in url:
            return _rss(("Bitcoin ETF sees record inflows as price climbs higher", "https://www.theblock.co/9", agora - timedelta(minutes=30)))
        return _rss()

    intel = Intelligence(get=get)
    noticias = intel.news()
    assert [n["title"] for n in noticias] == ["Bitcoin ETF sees record inflows as price climbs"]   # velha/futura fora
    n = noticias[0]
    assert n["fontes"] == ["Decrypt", "The Block"] and n["corroborada"] and n["confiabilidade"] == "imprensa especializada"
    assert 55 <= n["idade_min"] <= 65
    assert "429" in intel.errors["rss:CoinDesk"]
    intel.news()
    assert chamadas["coindesk"] == 1          # 429 fica em cache pelo TTL inteiro: não insiste a cada ciclo


def test_deduplicar_pela_url_sem_parametros():
    d = datetime.now(timezone.utc).isoformat()
    out = deduplicar([{"title": "A", "url": "https://x.org/n?utm=1", "source": "Decrypt", "published_at": d},
                      {"title": "Outro título", "url": "https://x.org/n", "source": "CryptoSlate", "published_at": d}])
    assert len(out) == 1 and out[0]["fontes"] == ["Decrypt", "CryptoSlate"]


def test_estados_reais_dos_conselheiros(tmp_path, monkeypatch):
    from palacio.events import AgentStatus, Office
    from palacio.store import Store
    from palacio.agents.registry import load_agents

    class G:
        def __init__(self, on): self.on = on
        def connected(self, n): return self.on
        def model_for(self, n): return "claude:x"
        def why_disconnected(self, n): return "chamadas pagas não autorizadas pelo proprietário"
        def usage(self): return {"by_agent": {}}

    st = Store(tmp_path / "s.db")
    st.save_agent("MAGNUS", {"status": AgentStatus.DISCONNECTED})       # gravado antes da chave
    st.save_agent("STRATEGIST", {"status": AgentStatus.WAITING_EVENT})
    st.save_agent("CHALLENGER", {"status": AgentStatus.IDLE})
    ag = {a["name"]: a for a in Office(st, load_agents("config"), G(True)).snapshot()}
    assert ag["MAGNUS"]["status"] == "ready" and ag["MAGNUS"]["unavailable_reason"] is None
    assert ag["STRATEGIST"]["status"] == "waiting_event" and ag["CHALLENGER"]["status"] == "idle"
    assert ag["SUPERVISOR"]["status"] == "ready"                              # nunca executou, conectado
    ag = {a["name"]: a for a in Office(st, load_agents("config"), G(False)).snapshot()}
    assert {ag[n]["status"] for n in ("MAGNUS", "STRATEGIST", "CHALLENGER", "SUPERVISOR")} == {"disconnected"}
    assert "não autorizadas" in ag["CHALLENGER"]["unavailable_reason"]
