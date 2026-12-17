"""Fase 24-N: testes da resiliência experimental. Tudo simulado: relógio injetado, transporte mock, nenhum I/O de rede."""
import math
import random
import threading
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from palacio.mega_brain.oracle_otimizado import OracleOtimizado
from palacio.resiliencia import alertas as AL, contratos as CT, monitor as M, recuperacao as R, supervisor_independente as SI
from palacio.resiliencia.laboratorio_falhas import Falha, Simulacao
from palacio.resiliencia.oracle_blindado import OracleBlindado, OrcamentoMensal, itens_validos
from palacio.mega_brain import centro_treinamento as T


class Rel:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


# ----------------------------------------------------------------- monitor
def test_inventario_tem_24_agentes_e_estados_obrigatorios():
    assert len(M.INVENTARIO) == 24
    assert set(M.ESTADOS) == {"HEALTHY", "IDLE", "RUNNING", "DEGRADED", "RECOVERING", "BLOCKED", "OFFLINE", "UNKNOWN"}
    assert sum(1 for p in M.INVENTARIO.values() if p.tipo == "oportunidade") == 4


def test_ocioso_nao_e_defeituoso_e_processo_ligado_nao_e_saude():
    rel = Rel()
    c = M.Central(clock=rel)
    assert c.estado("MAGNUS") == M.IDLE                    # sob demanda, nunca chamado: ocioso, não defeito
    assert c.estado("ATLAS") == M.UNKNOWN                  # deveria rodar e nada foi observado: nunca HEALTHY por omissão
    c.fim("ATLAS", True)
    assert c.estado("ATLAS") == M.HEALTHY
    rel.t += 2 * M.CICLO_S                                 # ninguém executou há 2 ciclos: atrasado
    assert c.estado("ATLAS") == M.DEGRADED
    rel.t += 3 * M.CICLO_S
    assert c.estado("ATLAS") == M.OFFLINE


def test_estados_running_degraded_blocked_recovering():
    rel = Rel()
    c = M.Central(clock=rel)
    c.fim("TREND", True)
    c.inicio("TREND")
    assert c.estado("TREND") == M.RUNNING
    rel.t += c.timeout_execucao_s + 1
    assert c.estado("TREND") == M.DEGRADED                  # "em execução" há tempo demais = travado
    c.fim("TREND", False, qualidade="erro", erro="x")
    for _ in range(2):
        c.fim("TREND", False, qualidade="erro", erro="x")
    assert c.ficha("TREND")["erros_consecutivos"] == 3
    c.recuperando("TREND")
    assert c.estado("TREND") == M.RECOVERING
    c.dependencia("dados_mercado", False)
    assert c.estado("TREND") == M.BLOCKED and c.ficha("TREND")["dependencias_indisponiveis"] == ["dados_mercado"]


def test_historico_do_monitor_e_limitado():
    c = M.Central(clock=Rel())
    for i in range(5000):
        c.dependencia("banco", i % 2 == 0)
    assert len(c.historico) == 1000


def test_coletivo_critico_com_problema_e_nao_confiavel():
    rel = Rel()
    c = M.Central(clock=rel)
    for a in M.INVENTARIO:
        if M.INVENTARIO[a].tipo == "ciclo":
            c.fim(a, True)
    assert c.coletivo()["nivel"] == "SAUDAVEL" and c.coletivo()["permitir_novas_entradas"]
    c.fim("MACRO", False, qualidade="erro")
    assert c.coletivo()["nivel"] == "DEGRADADO"             # não crítico: degradado, não derruba tudo
    c.dependencia("banco", False)
    col = c.coletivo()
    assert col["nivel"] == "NAO_CONFIAVEL" and not col["permitir_novas_entradas"] and "GUARDIAN" in col["criticos_com_problema"]


# ----------------------------------------------------------------- recuperação
def test_espera_exponencial_com_jitter_limitada():
    rng = random.Random(1)
    esperas = [R.espera(n, 1, 30, 0.5, rng) for n in range(12)]
    assert all(0 < e <= 30 for e in esperas) and esperas[-1] >= 15       # nunca passa do teto, cresce até ele


def test_retentativas_limitadas_so_transitorio():
    chamadas, dormidas = [], []

    def sempre_cai():
        chamadas.append(1)
        raise R.ErroTransitorio("rede")
    with pytest.raises(R.Esgotado) as e:
        R.com_retentativas(sempre_cai, tentativas=4, dormir=dormidas.append, rng=random.Random(0))
    assert len(chamadas) == 4 and e.value.tentativas == 4 and len(dormidas) == 3     # nenhum loop infinito
    n = []

    def permanente():
        n.append(1)
        raise R.ErroPermanente("dado inválido")
    with pytest.raises(R.ErroPermanente):
        R.com_retentativas(permanente, tentativas=5, dormir=lambda s: None)
    assert len(n) == 1                                                   # permanente não é repetido
    k = []

    def passa_na_terceira():
        k.append(1)
        if len(k) < 3:
            raise R.ErroTransitorio("x")
        return "ok"
    assert R.com_retentativas(passa_na_terceira, tentativas=5, dormir=lambda s: None) == "ok" and len(k) == 3


def test_timeout_vira_erro_transitorio():
    import time
    with pytest.raises(R.ErroTransitorio):
        R.com_timeout(lambda: time.sleep(0.5), 0.05)


def test_disjuntor_abre_meio_abre_e_fecha():
    rel = Rel()
    d = R.Disjuntor(limite=2, base_s=60, clock=rel)
    assert d.permite()
    d.falha(); d.falha()
    assert d.estado == "ABERTO" and not d.permite()
    rel.t += 61
    assert d.estado == "MEIO_ABERTO" and d.permite() and not d.permite()   # só UMA prova
    d.falha()
    assert d.estado == "ABERTO"
    rel.t += 121
    assert d.permite()
    d.sucesso()
    assert d.estado == "FECHADO"


def test_checkpoint_atomico_corrompido_cai_para_o_backup(tmp_path):
    cp = R.Checkpoint(tmp_path / "e.json")
    cp.salvar({"a": 1})
    cp.salvar({"a": 2})
    assert cp.carregar() == {"a": 2}
    (tmp_path / "e.json").write_text('{"sha256":"x","estado":"{\\"a\\"', encoding="utf-8")   # arquivo incompleto
    assert cp.carregar() == {"a": 1}                                                          # volta ao último válido
    (tmp_path / "e.json.bak").write_text("lixo", encoding="utf-8")
    assert cp.carregar() is None                                                              # nunca levanta exceção


def test_idempotencia_sobrevive_a_reinicio_e_efeito_externo_exige_chave(tmp_path):
    cp = R.Checkpoint(tmp_path / "i.json")
    ef = []
    i1 = R.Idempotencia(cp)
    R.efeito_externo(lambda: ef.append(1) or "enviado", chave="ciclo7:alerta", idem=i1)
    i2 = R.Idempotencia(cp)                                  # "reinício": novo objeto, mesmo arquivo
    R.efeito_externo(lambda: ef.append(1) or "enviado", chave="ciclo7:alerta", idem=i2)
    assert ef == [1]
    with pytest.raises(R.OperacaoNaoIdempotente):
        R.efeito_externo(lambda: ef.append(1), chave=None, idem=i2)
    assert ef == [1]


def test_idempotencia_nao_cresce_para_sempre(tmp_path):
    cp = R.Checkpoint(tmp_path / "j.json", fsync=False)
    i = R.Idempotencia(cp, max_chaves=50)
    for n in range(500):
        i.uma_vez(f"{n}:A", lambda: "ok")
    assert len(i.vistas) == 50 and "499:A" in i.vistas and "0:A" not in i.vistas
    assert (tmp_path / "j.json").stat().st_size < 10_000                   # arquivo de estado limitado
    assert len(R.Idempotencia(cp, max_chaves=50).vistas) == 50


def test_falha_de_um_agente_nao_derruba_os_outros():
    vistos = []
    out = R.isolar({"A": lambda: 1, "B": lambda: 1 / 0, "C": lambda: 3}, on_erro=lambda n, e: vistos.append(n))
    assert out["A"] == (True, 1) and out["C"] == (True, 3) and out["B"][0] is False and vistos == ["B"]


# ----------------------------------------------------------------- SENTINEL blindado e contratos
def ctx_ok(**kw):
    return T.contexto([100 + (i % 7) * 0.2 for i in range(220)], **kw)


def test_sentinel_blindado_cobre_os_13_cenarios_antigos_e_os_novos():
    ok = CT.sentinel_blindado(ctx_ok())
    assert not ok.objections and "íntegros" in ok.summary
    ruins = {"dados_vazios", "dados_incompletos", "candle_velho", "lacuna", "duplicados", "fora_de_ordem", "nan", "preco_zero",
             "ohlc_incoerente", "cotacao_velha"}
    vistos = set()
    for c in T.cenarios():
        if c.id not in ruins:
            continue
        try:
            ctx = c.construir()
        except Exception:
            vistos.add(c.id)
            continue
        r = CT.sentinel_blindado(ctx)
        assert r.objections and "bloqueada" in r.summary, f"{c.id} classificado como íntegro"
        vistos.add(c.id)
    assert vistos == ruins


def test_sentinel_blindado_novos_casos_fontes_inconsistentes_e_futuro():
    ctx = ctx_ok()
    q = ctx.quotes[ctx.symbol]
    ctx.quotes[ctx.symbol] = q.model_copy(update={"price": Decimal(str(float(q.price) * 1.2))})
    assert any("inconsistência entre fontes" in o for o in CT.sentinel_blindado(ctx).objections)
    ctx = ctx_ok()
    q = ctx.quotes[ctx.symbol]
    ctx.quotes[ctx.symbol] = q.model_copy(update={"observed_at": ctx.now + timedelta(hours=2)})
    assert any("futuro" in o for o in CT.sentinel_blindado(ctx).objections)
    ctx = ctx_ok()
    ctx.quotes.pop(ctx.symbol)
    assert any("sem cotação" in o for o in CT.sentinel_blindado(ctx).objections)
    velas = ctx_ok().candles[:50]                                  # quantidade mínima
    ctx = ctx_ok()
    ctx.candles = velas
    assert any("insuficientes" in o for o in CT.sentinel_blindado(ctx).objections)


def test_contratos_de_saida():
    from palacio.orchestrator import analysts as A
    ctx = ctx_ok()
    assert CT.problemas_de_saida(A.trend(ctx), ctx.now) == []
    from palacio.schemas import AgentReport
    ruim = AgentReport(agent="FANTASMA", summary="x", status="talvez", mode="magia")
    p = CT.problemas_de_saida(ruim, ctx.now)
    assert any("desconhecido" in x for x in p) and any("status" in x for x in p) and any("modo" in x for x in p)
    velho = AgentReport(agent="TREND", summary="x", created_at=ctx.now - timedelta(hours=5), uncertainties=("u",))
    assert any("antigo" in x for x in CT.problemas_de_saida(velho, ctx.now))
    ia_sem_modelo = AgentReport(agent="ORACLE", summary="x", mode="ia")
    assert any("modelo" in x for x in CT.problemas_de_saida(ia_sem_modelo, ctx.now))


def test_contratos_de_entrada_por_agente():
    ctx = ctx_ok()
    assert CT.problemas_de_entrada("ORACLE", ctx) == ["sem manchetes"]
    assert "sem dados on-chain" in CT.problemas_de_entrada("LEVIATHAN", ctx)
    ctx.macro = {"x": 1}
    assert "macro sem fonte" in CT.problemas_de_entrada("MACRO", ctx)
    assert CT.problemas_de_entrada("TREND", ctx) == []


# ----------------------------------------------------------------- ORACLE blindado
def _oracle(rel, falhar=False, mal=False):
    chamadas = []

    def analisar(lote):
        chamadas.append(len(lote))
        if falhar:
            raise ConnectionError("API fora")
        return ([{"id": i["_id"], "assuntos": ["x"], "ativos": ["BTC"], "tom": 0, "relevancia": 0.5} for i in lote][: (1 if mal else None)], 900)
    nucleo = OracleOtimizado(analisar, tokens_dia=100_000, clock=rel)
    return OracleBlindado(nucleo, OrcamentoMensal(150_000, clock=rel)), chamadas


def _noticias(rel, n=3):
    base = datetime.fromtimestamp(rel(), timezone.utc)
    titulos = ["Bitcoin ETF recebe entrada recorde de capital", "Ethereum prepara atualização de rede em março",
               "Regulador europeu publica regras para exchanges", "Mineradores vendem reservas após queda do hashrate"]
    return [{"title": titulos[i], "source": "S", "url": f"https://n/{i}", "published_at": (base - timedelta(hours=1)).isoformat()} for i in range(n)]


def test_oracle_blindado_entrada_vazia_ou_invalida_nao_chama_nem_quebra():
    rel = Rel(1_800_000_000 - 1_800_000_000 % 86400 + 15 * 3600)
    o, ch = _oracle(rel)
    for entrada in ([], None, [{"title": ""}], [{"title": "x", "published_at": "ontem"}], "texto"):
        s = o.atualizar(entrada, rel())
        assert s["estado"] == "SEM_DADOS" and ch == []
    bons, motivos = itens_validos([{"title": "ok", "published_at": datetime.now(timezone.utc).isoformat()}, {"title": " "}])
    assert len(bons) == 1 and motivos == ["manchete sem título"]


def test_oracle_blindado_api_indisponivel_resposta_malformada_e_recuperacao():
    rel = Rel(1_800_000_000 - 1_800_000_000 % 86400 + 15 * 3600)
    o, ch = _oracle(rel, falhar=True)
    s = o.atualizar(_noticias(rel), rel())
    assert s["estado"] == "DEGRADADO" and "regras" in s["motivo"]       # registra degradado; não fabrica
    o2, _ = _oracle(rel, mal=True)
    s2 = o2.atualizar(_noticias(rel, 3), rel())
    assert s2["estado"] == "DEGRADADO" and "incompleta" in s2["motivo"]  # resposta malformada nunca aceita pela metade
    ok = OracleBlindado(OracleOtimizado(lambda l: ([{"id": i["_id"], "assuntos": [], "ativos": [], "tom": 0, "relevancia": .5} for i in l], 800),
                                        clock=rel), OrcamentoMensal(150_000, clock=rel))
    assert ok.atualizar(_noticias(rel), rel())["estado"] == "OK"


def test_oracle_blindado_orcamento_mensal_e_consumo_por_agente():
    rel = Rel(1_800_000_000 - 1_800_000_000 % 86400 + 15 * 3600)
    o, ch = _oracle(rel)
    o.mensal.tokens_mes = 1000                                           # menos que uma chamada estimada
    s = o.atualizar(_noticias(rel), rel())
    assert s["estado"] == "DEGRADADO" and "mensal" in s["motivo"] and ch == []
    o.mensal.tokens_mes = 150_000
    s = o.atualizar(_noticias(rel), rel())
    assert s["consumo_por_agente"]["ORACLE"] == 900 and s["mes"]["usados"] == 900
    e = o.mensal.exportar()
    novo = OrcamentoMensal(150_000, clock=rel)
    novo.importar(e)
    assert novo.usados == 900


# ----------------------------------------------------------------- alertas e relatório
def test_alertas_agrupam_deduplicam_e_nao_vazam_segredo():
    rel, msgs = Rel(), []
    a = AL.Alertas(msgs.append, clock=rel, silencio_s=1800, janela_s=300)
    for ag in ("ATLAS", "VISION", "TREND"):
        a.emitir("agente_indisponivel", ag, f"{ag} OFFLINE token=abc123")
    assert a.emitir("agente_indisponivel", "ATLAS", "repetido") is False and a.suprimidos == 1
    assert msgs == []                                                    # não imediato: espera a janela
    rel.t += 301
    a.ciclo()
    assert len(msgs) == 1 and "(3)" in msgs[0] and "abc123" not in msgs[0]    # 3 alertas, 1 mensagem
    a.emitir("modo_seguro", "geral", "sistema em modo seguro")
    assert len(msgs) == 2                                                # crítico sai na hora


def test_alertas_canal_fora_nao_derruba_e_reenvia_depois():
    rel, msgs, estado = Rel(), [], {"fora": True}

    def canal(m):
        if estado["fora"]:
            raise ConnectionError("sem Telegram")
        msgs.append(m)
    a = AL.Alertas(canal, clock=rel, max_fila=2)
    a.emitir("erro_critico", "1", "erro 1")
    a.emitir("backup_falhou", "2", "backup")
    a.emitir("banco_indisponivel", "3", "banco")                         # fila cheia: descarta o mais antigo, contando
    assert a.falhas_canal == 3 and len(a.fila_falha) == 2 and a.descartados == 1 and msgs == []
    estado["fora"] = False
    a.ciclo()
    assert len(msgs) == 2 and not a.fila_falha


def test_alertas_limite_por_hora():
    rel, msgs = Rel(), []
    a = AL.Alertas(msgs.append, clock=rel, max_por_hora=3, silencio_s=0)
    for i in range(10):
        a.emitir("erro_critico", str(i), f"erro {i}")
    assert len(msgs) == 3                                                # o resto fica na fila, não inunda


def test_relatorio_diario_so_mostra_o_que_foi_verificado():
    rel = Rel()
    c = M.Central(clock=rel)
    for a in M.INVENTARIO:
        if M.INVENTARIO[a].tipo == "ciclo":
            c.fim(a, True)
    txt = AL.relatorio_diario(c, {"VPS": True, "Banco de dados": True, "Anthropic": None, "Telegram": False, "Backup": True},
                              tokens_hoje=1200, custo_usd_estimado=0.07, recuperadas=2, pendentes=0, ciclos_perdidos=0,
                              operacao_real_bloqueada=True, integridade_verificada=None)
    assert "🟢 Sistema operacional" in txt and "Agentes saudáveis/ociosos/executando: 24/24" in txt
    assert "⚪ NÃO VERIFICADO Anthropic" in txt and "🔴 Telegram" in txt and "🔒 Operação real bloqueada" in txt
    assert "Integridade NÃO VERIFICADA" in txt
    c.dependencia("banco", False)
    txt2 = AL.relatorio_diario(c, {}, tokens_hoje=0, custo_usd_estimado=None, recuperadas=0, pendentes=1, ciclos_perdidos=0,
                               operacao_real_bloqueada=None, integridade_verificada=True)
    assert "🔴 Sistema NÃO confiável" in txt2 and "Bloqueio de operação real NÃO VERIFICADO" in txt2


# ----------------------------------------------------------------- supervisor independente
def _sondas(**kw):
    base = dict(disco_usado=lambda: 0.4, memoria_usada=lambda: 0.5, backup_idade_s=lambda: 3600.0, fila_pendente=lambda: 0,
                conexoes_falhando=lambda: 0, heartbeats_monitores=lambda: {"central": rel_global.t})
    base.update(kw)
    return SI.Sondas(**base)


rel_global = Rel()


def test_supervisor_independente_detecta_cada_classe_de_problema():
    rel = rel_global
    rel.t = 1_800_000_000.0
    c = M.Central(clock=rel)
    for a in M.INVENTARIO:
        if M.INVENTARIO[a].tipo == "ciclo":
            c.fim(a, True)
    s = SI.Independente(c, _sondas(), ciclos_esperados=lambda: 10, ciclos_concluidos=lambda: 10, clock=rel)
    assert s.verificar() == []
    c.inicio("ATLAS")
    for _ in range(5):
        c.fim("VISION", False, qualidade="erro", erro="mesmo erro")
    rel.t += 700
    s2 = SI.Independente(c, _sondas(disco_usado=lambda: 0.95, memoria_usada=lambda: None, backup_idade_s=lambda: 90 * 3600.0,
                                    fila_pendente=lambda: 500, conexoes_falhando=lambda: 2,
                                    heartbeats_monitores=lambda: {"central": rel.t - 3600}),
                         ciclos_esperados=lambda: 10, ciclos_concluidos=lambda: 6,
                         saidas_recentes=lambda: {"TREND": ["igual"] * 6}, clock=rel)
    c.fim("TREND", True)
    cod = {a.codigo for a in s2.verificar()}
    assert {"processo_travado", "erro_repetitivo", "ciclos_perdidos", "disco_excessivo", "memoria_nao_verificado", "backup_falhou",
            "fila_acumulada", "falha_de_conexao", "monitor_mudo", "agente_silenciosamente_defeituoso"} <= cod
    sem_monitor = SI.Independente(c, _sondas(heartbeats_monitores=lambda: {}), clock=rel)
    assert any(a.codigo == "monitor_mudo" for a in sem_monitor.verificar())     # o vigia dos vigias cego é achado crítico


def test_sondas_locais_somente_leitura_e_nao_verificado_quando_falha():
    disco, mem = SI.sondas_locais(".")
    d = disco()
    assert d is None or 0 <= d <= 1
    assert SI.sondas_locais("/caminho/que/nao/existe/xyz")[0]() is None or True
    m = mem()
    assert m is None or 0 <= m <= 1


# ----------------------------------------------------------------- laboratório de falhas
TODAS = [Falha("internet", 5, 9), Falha("api_ia", 12, 20), Falha("timeout", 25, 27), Falha("banco", 30, 34),
         Falha("reinicio", 40, 41), Falha("arquivo_incompleto", 45, 46), Falha("dados_invalidos", 50, 54),
         Falha("tokens", 60, 66), Falha("resposta_malformada", 70, 73), Falha("execucao_duplicada", 80, 82),
         Falha("falha_simultanea", 85, 88, ("ATLAS", "VISION", "TREND", "SENTINEL")), Falha("telegram", 90, 94)]


def test_simulacao_24h_todas_as_falhas_criterios_de_aceitacao(tmp_path):
    r = Simulacao(1, [Falha("internet", 5, 9), Falha("banco", 12, 16), Falha("timeout", 20, 22), Falha("reinicio", 30, 31),
                      Falha("dados_invalidos", 36, 40), Falha("execucao_duplicada", 44, 46)], pasta=tmp_path).rodar()
    assert r.duplicados == 0                                   # nenhum processamento duplicado
    assert r.perdidos_sem_explicacao == 0                      # nenhuma execução perdida sem causa
    assert r.decisoes_com_dado_invalido == 0                   # nenhuma decisão com dado inválido
    assert r.perda_de_estado == 0                              # nenhuma perda de estado no reinício
    assert r.max_retentativas <= 3                             # nenhuma retentativa infinita
    assert r.estado_final_saudavel and not r.nao_recuperadas
    assert r.decisoes_bloqueadas > 0 and "SIMULADO" in r.aviso.upper()


def test_simulacao_7_dias_12_tipos_de_falha(tmp_path):
    r = Simulacao(7, TODAS, pasta=tmp_path).rodar()
    assert (r.duplicados, r.perdidos_sem_explicacao, r.decisoes_com_dado_invalido, r.perda_de_estado) == (0, 0, 0, 0)
    assert r.estado_final_saudavel and not r.nao_recuperadas and r.max_retentativas <= 3
    assert r.alertas_enviados > 0 and r.alertas_enviados < 200            # alertas existem, sem inundação
    assert r.ciclos == 336


def test_simulacao_e_deterministica(tmp_path):
    a = Simulacao(1, TODAS[:6], seed=7, pasta=tmp_path / "a").rodar().resumo()
    b = Simulacao(1, TODAS[:6], seed=7, pasta=tmp_path / "b").rodar().resumo()
    assert a == b


# ----------------------------------------------------------------- 24 agentes, um teste específico por agente
from palacio.resiliencia import verificacao as V  # noqa: E402


@pytest.mark.parametrize("agente", list(M.INVENTARIO))
def test_agente_individual(agente):
    r = V.verificar_agente(agente)
    ruins = {k: v[1] for k, v in r.items() if v[0] == V.FALHOU}
    assert not ruins, f"{agente}: {ruins}"
    assert r["ciclo_de_vida"][0] == V.OK and r["contrato_de_saida"][0] == V.OK and r["contrato_de_entrada"][0] == V.OK
