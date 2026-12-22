"""Fase 24-M: ORACLE otimizado, memória experimental, conselho, pesquisa, avaliação, triagem e painel.

Sem rede e sem IA paga: a IA é sempre um analisador falso injetado."""
import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from palacio.data.binance import Candle
from palacio.mega_brain import avaliacao as AV
from palacio.mega_brain import conselho as C
from palacio.mega_brain import pesquisa as P
from palacio.mega_brain import triagem_local as T
from palacio.mega_brain.memoria import MemoriaExperimental
from palacio.mega_brain.oracle_otimizado import Disjuntor, OracleOtimizado, OrcamentoDistribuido
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import Portfolio
from palacio.risk.limits import load_limits
from palacio.schemas import Quote

ROOT = Path(__file__).resolve().parents[1]
DIA = datetime(2026, 12, 16, tzinfo=timezone.utc)


class Relogio:
    def __init__(self, t: datetime):
        self.t = t.timestamp()

    def __call__(self):
        return self.t

    def avancar(self, horas=0.0, minutos=0.0):
        self.t += horas * 3600 + minutos * 60


def noticia(titulo, horas_atras=1.0, agora=DIA, fonte="Fonte", url=None):
    return {"title": titulo, "source": fonte, "url": url or f"https://n/{abs(hash(titulo))}",
            "published_at": (agora - timedelta(hours=horas_atras)).isoformat()}


def analisador(tokens_por_item=150, falhar=False, incompleto=False):
    chamadas = []

    def f(lote):
        chamadas.append([i["_id"] for i in lote])
        if falhar:
            raise RuntimeError("HTTP 529 sobrecarregado")
        itens = lote[:-1] if incompleto else lote
        return ([{"id": i["_id"], "ativos": ["ETHUSDT"] if "Ethereum" in i["title"] else ["BTCUSDT"],
                  "assuntos": ["mercado"], "tom": 1, "relevancia": 0.8} for i in itens],
                1300 + tokens_por_item * len(lote))
    f.chamadas = chamadas
    return f


# ---------------- ORACLE otimizado ----------------

def test_oracle_mesmas_noticias_btc_e_eth_uma_unica_chamada():
    rel = Relogio(DIA.replace(hour=10))
    a = analisador()
    o = OracleOtimizado(a, clock=rel)
    itens = [noticia("Bitcoin ETF inflows rise", agora=DIA.replace(hour=10)),
             noticia("Ethereum upgrade launches on mainnet", agora=DIA.replace(hour=10))]
    assert o.atualizar(itens)["chamou_ia"] is True
    btc, eth = o.sintese("BTCUSDT"), o.sintese("ETHUSDT")
    assert len(a.chamadas) == 1                        # uma chamada para os dois ativos
    assert btc["especificas_do_ativo"] == 1 and eth["especificas_do_ativo"] == 1   # análise específica preservada
    rel.avancar(horas=1)
    assert o.atualizar(itens) == {"chamou_ia": False, "novos": 0, "motivo": "sem notícia nova"}
    assert len(a.chamadas) == 1                        # nada novo, nenhuma chamada


def test_oracle_so_envia_noticias_novas_e_deduplica_fontes():
    rel = Relogio(DIA.replace(hour=10))
    a = analisador()
    o = OracleOtimizado(a, clock=rel)
    agora = DIA.replace(hour=10)
    o.atualizar([noticia("Bitcoin ETF inflows rise", agora=agora, url="https://a/x?utm=1")])
    rel.avancar(horas=1)
    agora = DIA.replace(hour=11)
    r = o.atualizar([noticia("Bitcoin ETF inflows rise", agora=agora, fonte="Outra", url="https://a/x"),
                     noticia("Bitcoin ETF inflows rise sharply", agora=agora, fonte="Terceira", url="https://b/y"),
                     noticia("SEC delays decision on crypto rule", agora=agora)])
    assert r["novos"] == 1                              # a mesma notícia (URL e reescrita) não volta para a IA
    assert a.chamadas[1] == [T.identificador(noticia("SEC delays decision on crypto rule", agora=agora))]


def test_oracle_nao_reutiliza_noticia_vencida():
    rel = Relogio(DIA.replace(hour=10))
    o = OracleOtimizado(analisador(), clock=rel, max_idade_h=24, validade_h=12)
    o.atualizar([noticia("Bitcoin hits record", horas_atras=1, agora=DIA.replace(hour=10))])
    assert o.sintese("BTCUSDT")["noticias_relevantes"] == 1
    rel.avancar(horas=13)                               # análise passou da validade
    assert o.sintese("BTCUSDT")["noticias_relevantes"] == 0
    assert o.metricas["vencidas_descartadas"] == 1
    velha = noticia("Bitcoin old story", horas_atras=30, agora=DIA.replace(hour=23))
    assert o.atualizar([velha])["novos"] == 0           # fora da janela de 24 h: nem entra


def test_orcamento_distribuido_ao_longo_do_dia_e_virada():
    rel = Relogio(DIA.replace(hour=0, minute=30))
    orc = OrcamentoDistribuido(100_000, folga_horas=2, clock=rel)
    assert orc.liberado() == int(100_000 * 3.5 / 24)
    assert orc.pode(10_000) and not orc.pode(20_000)     # madrugada não gasta a cota da tarde
    orc.registrar(14_000)
    rel.avancar(horas=23)                                # 23:30 do mesmo dia
    assert orc.pode(80_000)
    orc.registrar(80_000)
    rel.avancar(horas=1)                                 # 00:30 do dia seguinte: o gasto de ontem não conta
    assert orc.pode(10_000)
    e = orc.estado()
    assert e["usados"] == 0 and e["restantes"] == 100_000 and e["recusas_por_ritmo"] == 1


def test_oracle_api_indisponivel_disjuntor_e_regras_no_lugar():
    rel = Relogio(DIA.replace(hour=10))
    a = analisador(falhar=True)
    o = OracleOtimizado(a, clock=rel)
    agora = DIA.replace(hour=10)
    o.atualizar([noticia("Bitcoin price soars", agora=agora)])
    rel.avancar(minutos=1)
    o.atualizar([noticia("Bitcoin price soars", agora=agora), noticia("Bitcoin miners sell", agora=agora)])
    assert len(a.chamadas) == 2 and o.disjuntor.falhas == 2 and not o.disjuntor.fechado()
    rel.avancar(minutos=1)
    r = o.atualizar([noticia("Bitcoin price soars", agora=agora), noticia("Bitcoin miners sell", agora=agora)])
    assert len(a.chamadas) == 2 and "API indisponível" in r["motivo"]     # aberto: não chama
    s = o.sintese("BTCUSDT")
    assert s["por_regras"] == 2 and s["por_ia"] == 0 and s["uncertainties"]
    rel.avancar(minutos=10)                                               # espera venceu: tenta de novo
    assert o.disjuntor.fechado()


def test_oracle_resposta_incompleta_nao_e_aceita_pela_metade():
    rel = Relogio(DIA.replace(hour=10))
    o = OracleOtimizado(analisador(incompleto=True), clock=rel)
    agora = DIA.replace(hour=10)
    r = o.atualizar([noticia("Bitcoin a", agora=agora), noticia("Ethereum b", agora=agora)])
    assert r["motivo"] == "resposta incompleta da IA" and not o.analises


def test_oracle_monitor_de_tokens():
    rel = Relogio(DIA.replace(hour=12))
    o = OracleOtimizado(analisador(tokens_por_item=100), clock=rel)
    o.atualizar([noticia("Bitcoin a", agora=DIA.replace(hour=12))])
    e = o.estado()
    assert e["orcamento"]["usados"] == 1400 and e["orcamento"]["restantes"] == 98_600
    assert e["orcamento"]["projecao_fim_do_dia"] > 1400 and e["metricas"]["chamadas"] == 1


def test_replay_reproduz_falha_da_producao_e_elimina_no_novo(tmp_path):
    saida = tmp_path / "r.json"
    pasta = ROOT / "research" / "fase24" / "mega_brain_24m"
    subprocess.run([sys.executable, str(pasta / "replay_oracle.py"), "rodar",
                    str(pasta / "fixtures" / "noticias_producao.json"), str(saida)], check=True, capture_output=True)
    r = json.loads(saida.read_text(encoding="utf-8"))
    obs = r["observado_producao_por_dia"]
    assert r["antigo"]["por_dia"]["2026-12-16"]["falhas"] == obs["2026-12-16"]["erro:calculo"] == 19
    assert r["antigo"]["por_dia"]["2026-12-17"]["falhas"] == obs["2026-12-17"]["erro:calculo"] == 13
    for cenario in r["novo"].values():
        assert cenario["adiadas_pelo_ritmo_do_orcamento"] == 0
        assert max(d["tokens"] for d in cenario["por_dia"].values()) < 100_000
        assert cenario["economia_tokens_pct"] > 30


# ---------------- triagem local ----------------

def test_triagem_identifica_ativos_assunto_e_tom():
    r = T.classificar({"title": "Bitcoin price soars above $46,000 as ETF inflows jump"})
    assert "BTCUSDT" in r["ativos"] and r["tom"] == 1 and "mercado" in r["assuntos"]
    r = T.classificar({"title": "Hackers drain $9 million from Ethereum DeFi protocol"})
    assert r["ativos"] == ["ETHUSDT"] and "seguranca" in r["assuntos"]
    assert T.similaridade("Bitcoin ETF inflows rise", "Bitcoin ETF inflows rise sharply") > 0.72
    assert T.similaridade("Bitcoin ETF inflows rise", "Fed holds interest rates") < 0.4


# ---------------- memória experimental ----------------

def test_memoria_sem_vazamento_e_sem_reescrita():
    m = MemoriaExperimental()
    t = DIA
    m.prever("p1", t, "MEGA_BRAIN", "BTCUSDT", "x+", 1, 0.7, 24, 100.0)
    with pytest.raises(ValueError):
        m.resolver("p1", t + timedelta(hours=23), 101.0)        # antes do horizonte: resultado ainda desconhecido
    m.resolver("p1", t + timedelta(hours=24), 101.0)
    assert m.resolvidas_ate(t + timedelta(hours=23)) == []      # quem consulta antes não vê o futuro
    assert len(m.resolvidas_ate(t + timedelta(hours=24))) == 1
    with pytest.raises(ValueError):
        m.resolver("p1", t + timedelta(hours=30), 90.0)         # não reescreve o resultado
    with pytest.raises(ValueError):
        m.prever("p1", t, "MEGA_BRAIN", "BTCUSDT", "x+", -1, 0.9, 24, 100.0)
    with pytest.raises(sqlite3.DatabaseError):
        m.db.execute("UPDATE previsoes SET direcao=-1")         # só acréscimo, garantido pelo banco
    with pytest.raises(sqlite3.DatabaseError):
        m.db.execute("DELETE FROM resultados")
    assert m.cadeia_integra()


def test_memoria_evidencia_vencida_erro_conhecido_e_calibracao():
    m = MemoriaExperimental()
    m.evidencia("e1", DIA, DIA + timedelta(hours=6), "fonte", "noticia", "x", 0.8)
    assert len(m.evidencias_validas(DIA + timedelta(hours=5))) == 1
    assert m.evidencias_validas(DIA + timedelta(hours=7)) == []
    for k in range(12):
        t = DIA + timedelta(hours=k)
        m.prever(f"q{k}", t, "MEGA_BRAIN", "ETHUSDT", "sinal-ruim", 1, 0.9, 1, 100.0)
        m.resolver(f"q{k}", t + timedelta(hours=1), 99.0 if k < 10 else 101.0)
    erro = m.erros_conhecidos(DIA + timedelta(days=1), "sinal-ruim")
    assert erro == {"casos": 12, "acerto": round(2 / 12, 3)}
    cal = m.calibracao(DIA + timedelta(days=1), "MEGA_BRAIN")
    assert cal["casos"] == 12 and cal["brier"] > 0.5            # confiança 0,9 com acerto de 17%: excesso de confiança


def test_memoria_hipotese_criterio_fixo_e_sem_dados_futuros():
    m = MemoriaExperimental()
    m.registrar_hipotese("H1", "TREND sem vantagem bruta", DIA, DIA - timedelta(days=1), "acerto > 55%",
                         "acerto <= 50%", "v1")
    with pytest.raises(ValueError):
        m.registrar_hipotese("H1", "outra", DIA, DIA, "acerto > 40%", "x", "v2")
    with pytest.raises(ValueError):
        m.registrar_hipotese("H2", "x", DIA, DIA + timedelta(days=1), "a", "b", "v1")
    m.prever("antes", DIA - timedelta(hours=1), "X", "BTCUSDT", "s", 1, 0.5, 1, 100, hipotese="H1")
    m.prever("depois", DIA + timedelta(hours=1), "X", "BTCUSDT", "s", 1, 0.5, 1, 100, hipotese="H1")
    m.resolver("antes", DIA, 101); m.resolver("depois", DIA + timedelta(hours=2), 101)
    assert m.avaliar_hipotese("H1", DIA + timedelta(days=1))["casos_posteriores_ao_registro"] == 1


# ---------------- conselho ----------------

def _ctx(closes, volumes=None, agora=None):
    agora = agora or DIA
    t0 = int(agora.timestamp() * 1000) - len(closes) * 3_600_000
    velas = [Candle(open_time=t0 + i * 3_600_000, open=c * 0.999, high=c * 1.002, low=c * 0.997, close=c,
                    volume=(volumes or [100.0] * len(closes))[i]) for i, c in enumerate(closes)]
    q = {s: Quote(symbol=s, price=Decimal(str(closes[-1])), volatility_pct=Decimal("1"), observed_at=agora,
                  source="t") for s in ("BTCUSDT", "ETHUSDT")}
    return Context(symbol="BTCUSDT", interval="1h", candles=velas, quotes=q, source="t", now=agora,
                   portfolio=Portfolio(cash=Decimal("10000"), peak_equity=Decimal("10000")),
                   limits=load_limits(ROOT / "config" / "risk_limits.yaml"))


def test_conselho_sem_hipotese_quando_trend_nao_esta_em_alta():
    ata = C.deliberar(_ctx([100 - i * 0.1 for i in range(200)]), pesadas=False)
    assert ata.conclusao == "SEM_HIPOTESE" and ata.hipotese is None


def test_conselho_registra_argumentos_contradicoes_ausentes_e_audita():
    closes = [100 + i * 0.05 for i in range(170)] + [108.5 + i * 0.6 for i in range(30)]
    vol = [100.0] * 199 + [50.0]
    ata = C.deliberar(_ctx(closes, vol), pesadas=False)
    assert ata.hipotese and ata.conclusao in ("APOIAR", "ABSTER")
    assert "volume" in ata.contra                                # volume abaixo da média é argumento contrário
    assert ata.conclusao == "ABSTER"                             # qualquer família contra => abstenção
    assert any("inconclusiva" in a or "NEURAL" in a for a in ata.ausentes)
    assert len(ata.auditoria) == 64 and ata.versao == C.VERSAO
    assert all({"familia", "agente", "direcao"} <= set(e) for e in ata.evidencias)


def test_conselho_veto_de_protecao_e_memoria_de_erro():
    closes = [100 + i * 0.3 for i in range(200)]
    vol = [100.0] * 199 + [500.0]
    ctx = _ctx(closes, vol)
    ctx.quotes["ETHUSDT"] = ctx.quotes["ETHUSDT"].model_copy(update={"observed_at": DIA - timedelta(hours=2)})
    ata = C.deliberar(ctx, pesadas=False)
    assert ata.vetos and ata.conclusao == "ABSTER"
    ctx = _ctx(closes, vol)
    sem_memoria = C.deliberar(ctx, pesadas=False)
    m = MemoriaExperimental()
    for k in range(10):
        t = DIA - timedelta(days=3, hours=-k)
        m.prever(f"x{k}", t, "MEGA_BRAIN", "BTCUSDT", sem_memoria.assinatura, 1, 0.8, 1, 100.0)
        m.resolver(f"x{k}", t + timedelta(hours=1), 99.0)
    com_memoria = C.deliberar(ctx, m, pesadas=False)
    assert any(c.startswith("memoria: erro conhecido") for c in com_memoria.contra)
    assert com_memoria.conclusao == "ABSTER"


def test_conselho_nao_toca_no_executor():
    fonte = (ROOT / "src" / "palacio" / "mega_brain" / "conselho.py").read_text(encoding="utf-8")
    for proibido in ("broker", "execute(", "SimulatedBroker", "risk_limits", "Decision("):
        assert proibido not in fonte
    experimentais = ("mega_brain", "resiliencia", "autonomo", "homologacao", "aprimoramento", "sombra", "cognicao", "verificacao", "coletivo", "evolucao")      # pacotes experimentais das fases 24-M, 24-N, 24-O e 24-P
    oficiais = [p for p in (ROOT / "src" / "palacio").rglob("*.py") if not any(e in p.parts for e in experimentais)]
    for e in experimentais:                                        # nada OFICIAL importa nenhum pacote experimental
        assert not [p for p in oficiais if f"palacio.{e}" in p.read_text(encoding="utf-8")], e


# ---------------- pesquisa e avaliação ----------------

def test_pesquisa_ferramentas_basicas():
    x = [1.0, -1.0] * 50
    ic = P.media_ic(x)
    assert ic["ic"][0] < 0 < ic["ic"][1]
    assert P.media_ic_blocos(x)["bloco"] >= 2
    assert P.autocorrelacao(x) == pytest.approx(-1, abs=0.05)
    assert P.n_efetivo([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) < 10
    assert P.holm({"a": 0.01, "b": 0.04, "c": 0.5}) == {"a": 0.03, "b": 0.08, "c": 0.5}
    assert P.teste_permutacao_pareado([1, 2, 3], [1, 2, 3])["p"] == 1.0
    assert P.teste_permutacao_pareado([0.5] * 30, [0.0] * 30)["p"] < 0.01
    assert P.sensibilidade_custo([0.1, 0.2])[2]["expectativa_pct"] == pytest.approx(-0.15)
    assert P.impressao_preregistro({"a": 1}) == P.impressao_preregistro({"a": 1})


def test_preregistro_nao_mudou():
    sys.path.insert(0, str(ROOT / "research" / "fase24" / "mega_brain_24m"))
    from preregistro import CRITERIOS
    assert P.impressao_preregistro(CRITERIOS) == "b9e72087193f95c1ea50c56c9f358d8c8eaccbe3fac32d90fd46bf462f6e5972"
    assert P.impressao_preregistro(C.REGRA) == "d24efe73aca9f17a34935fdc34161bd0f4740b883c47b86cd314128674f9393e"


def test_avaliacao_precisao_brier_redundancia_e_veredito():
    p = AV.precisao([1, 1, -1, 0], [0.5, -0.2, -0.1, 0.3])
    assert p["casos"] == 3 and p["acerto"] == round(2 / 3, 4)
    b = AV.brier([0.9, 0.1], [1, 0])
    assert b["brier"] == 0.01 and b["habilidade"] > 0
    r = AV.redundancia({"a": [1, -1, 1, -1], "b": [1, -1, 1, -1], "c": [-1, 1, -1, 1]})
    assert r["a"]["b"] == 1.0 and r["a"]["c"] == -1.0
    assert AV.veredito("X", {"decisoes_identicas": True}, False, -2.0, 0).startswith("SEM CONTRIBUIÇÃO")
    assert AV.veredito("SENTINEL", None, True, None, None).startswith("JUSTIFICADO POR FUNÇÃO")
    assert "sem vantagem preditiva" in AV.veredito("X", None, False, -1.9, None, AV.margem_pp(5232, 4))
    reunioes = [{"at": "2026-12-16T01", "relatorios": [{"agent": "ORACLE", "status": "erro", "mode": "calculo"},
                                                        {"agent": "TREND", "status": "ok", "mode": "calculo",
                                                         "signal": "BUY", "objections": ["x"]}]}]
    d = AV.de_reunioes(reunioes)
    assert d["ORACLE"]["taxa_sucesso"] == 0.0 and d["TREND"]["com_objecao"] == 1 and d["MAGNUS"]["execucoes"] == 0


# ---------------- painel ----------------

def test_painel_marca_origem_e_nunca_inventa():
    from palacio.mega_brain import painel as PN
    agora = datetime(2026, 12, 17, 22, tzinfo=timezone.utc)
    snap = {"coletado_em": "2026-12-17T22:00:00Z",
            "agentes": {"TREND": {"ultima_atividade": "2026-12-17T21:59:00+00:00"}},
            "erros_desde_16_12": {"ORACLE": 32}, "conteineres": [{"nome": "api", "estado": "Up 3 days"}]}
    aval = {"TREND": {"veredito": "x"}, "ORACLE": {"veredito": "y"}, "MAGNUS": {"veredito": "z"}}
    p = PN.montar(snap, aval, {"ORACLE": {"tokens": 10, "custo_usd": 0.1}}, {}, agora)
    por = {a["agente"]: a for a in p["agentes"]}
    assert por["TREND"]["estado"]["valor"] == "funcionando"
    assert por["MAGNUS"]["estado"]["origem"] == "indisponivel"          # sem registro: não inventa estado
    assert por["MAGNUS"]["tokens"]["valor"] is None and por["MAGNUS"]["tokens"]["origem"] == "indisponivel"
    assert por["TREND"]["avaliacao"]["origem"] == "simulado"
    assert por["TREND"]["tokens"]["valor"] == 0 and por["TREND"]["tokens"]["origem"] == "real"
    assert p["mega_brain"]["origem"] == "indisponivel"
    h = PN.html(p)
    assert "SIMULADO" in h and "INDISPONIVEL" in h and "NÃO são operações reais" in h
    with pytest.raises(ValueError):
        PN.valor(1, "estimativa_otimista")


# ---------------- revisão de qualidade (Missão 6): concorrência, reinício, falhas fechadas ----------------

def test_oracle_duas_threads_mesmas_manchetes_uma_chamada():
    import threading
    rel = Relogio(DIA.replace(hour=10))
    a = analisador()
    o = OracleOtimizado(a, clock=rel)
    itens = [noticia("Bitcoin ETF inflows rise", agora=DIA.replace(hour=10)),
             noticia("Ethereum upgrade launches", agora=DIA.replace(hour=10))]
    ts = [threading.Thread(target=o.atualizar, args=(list(itens),)) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(a.chamadas) == 1 and o.metricas["chamadas"] == 1


def test_reinicio_nao_zera_o_gasto_do_dia():
    rel = Relogio(DIA.replace(hour=15))
    orc = OrcamentoDistribuido(100_000, clock=rel)
    orc.registrar(40_000)
    estado = orc.exportar()
    novo = OrcamentoDistribuido(100_000, clock=rel)          # "reinício": objeto novo
    assert novo.usados == 0
    novo.importar(estado)
    assert novo.usados == 40_000
    rel.avancar(horas=24)                                     # no dia seguinte o estado antigo é ignorado
    outro = OrcamentoDistribuido(100_000, clock=rel)
    outro.importar(estado)
    assert outro.usados == 0


def test_conselho_memoria_indisponivel_e_vigia_que_falha_nao_apoiam():
    closes = [100 + i * 0.3 for i in range(200)]
    ctx = _ctx(closes, [100.0] * 199 + [500.0])

    class MemoriaQuebrada:
        def erros_conhecidos(self, *a, **k):
            raise sqlite3.OperationalError("database is locked")

    ata = C.deliberar(ctx, MemoriaQuebrada(), pesadas=False)
    assert ata.conclusao == "ABSTER" and any("indisponível" in c for c in ata.contra)

    def vigia_quebrado(c):
        raise RuntimeError("falha")
    vigia_quebrado.__name__ = "sentinel"
    ata = C.deliberar(ctx, pesadas=False, vigias=(vigia_quebrado,))
    assert ata.conclusao == "ABSTER" and any("SENTINEL indisponível" in v for v in ata.vetos)
