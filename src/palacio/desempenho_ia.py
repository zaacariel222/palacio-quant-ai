"""Fases 18–19: diagnóstico dos 24 agentes, auditoria das chamadas pagas, desempenho financeiro, oportunidades
perdidas e retorno do investimento em IA. Tudo somente leitura sobre dados reais (banco, carteira, Testnet e arquivos
de comparação); a única escrita é a tabela `oportunidades` (hipóteses pré-registradas e sua avaliação).

Regras:
- Nada é estimado sem dizer como: tokens de entrada/saída das chamadas antigas são DERIVADOS do custo e da tabela de
  preços (2 equações, 2 incógnitas; ±2 tokens porque o custo é gravado com 6 casas), marcados "derivado_do_custo".
- Oportunidade perdida: hipótese registrada com dados do momento da reunião (preço = fechamento do último candle já
  fechado); avaliada só depois do horizonte, com o candle que fecha no horizonte. Registro feito depois do horizonte
  é marcado "retroativo" e separado nas contas.
- Período curto não tem significância estatística: todo resumo diz quantas amostras tem.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

ATIVACAO_IA = "2026-12-15T06:00:00+00:00"     # primeira reunião com respostas válidas da IA (8/8 ok)
CUSTO_IDA_E_VOLTA_PCT = 0.30                   # taxas + derrapagem usadas pelo próprio conselho nas justificativas
HORIZONTES_H = (4, 24)
H_MS = 3_600_000
TABELA_OPORTUNIDADES = (
    "CREATE TABLE IF NOT EXISTS oportunidades(id {ID}, meeting_id TEXT, symbol TEXT, horizonte_h INTEGER, "
    "origem TEXT, direcao TEXT, hipotese TEXT, votos TEXT, entrada_ms BIGINT, preco_entrada DOUBLE PRECISION, "
    "custo_pct DOUBLE PRECISION, registrado_em TEXT, retroativo INTEGER, avaliado_em TEXT, "
    "preco_saida DOUBLE PRECISION, retorno_bruto_pct DOUBLE PRECISION, retorno_liquido_pct DOUBLE PRECISION, "
    "veredito TEXT, UNIQUE(meeting_id, horizonte_h))",
)


def _agora(now):
    return now or datetime.now(timezone.utc)


def _iso(v) -> datetime | None:
    if not v:
        return None
    dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)   # ai_calls grava sem fuso (é UTC)


def _reunioes(svc, desde: str, limite: int = 2000) -> list[dict]:
    inicio = _iso(desde)
    return sorted((m for m in svc.store.events("meeting", limite) if _iso(m["at"]) >= inicio), key=lambda m: m["at"])


# ---------------------------------------------------------------- chamadas pagas
def _entrada_saida(model: str, tokens: int, custo: float, precos: dict) -> tuple[int, int] | None:
    p = precos.get(model)
    if not p or not tokens:
        return None
    pin, pout = p[0] / 1e6, p[1] / 1e6
    if pout == pin:
        return None
    saida = round((custo - pin * tokens) / (pout - pin))
    saida = max(0, min(int(tokens), saida))
    return int(tokens) - saida, saida


def auditoria_ia(svc, desde: str | None = None, now: datetime | None = None) -> dict:
    """Todas as chamadas pagas desde `desde` (padrão: a primeira chamada registrada)."""
    now = _agora(now)
    db, g = svc.store.db, svc.gateway
    linhas = db.execute("SELECT id, at, agent, model, tokens, cost_usd, latency_ms, status FROM ai_calls "
                        + ("WHERE at>=? " if desde else "") + "ORDER BY at", (desde,) if desde else ())
    try:
        det = {r[0]: r[1:] for r in db.execute("SELECT call_id, in_tokens, out_tokens, stop_reason, estruturada FROM ai_calls_detalhe")}
    except Exception:  # noqa: BLE001 — tabela ainda não criada (nenhuma chamada após a Fase 18)
        det = {}
    por_agente: dict[str, dict] = {}
    tot = {"chamadas": 0, "validas": 0, "truncadas_ou_invalidas": 0, "falhas_sem_cobranca": 0, "custo_usd": 0.0,
           "custo_desperdicado_usd": 0.0, "tokens_entrada": 0, "tokens_saida": 0, "reservadas": 0}
    origem_tokens = {"medido": 0, "derivado_do_custo": 0}
    for cid, at, agente, modelo, tokens, custo, lat, status in linhas:
        custo = float(custo or 0)
        a = por_agente.setdefault(agente, {"chamadas": 0, "validas": 0, "invalidas": 0, "falhas": 0, "custo_usd": 0.0,
                                           "desperdicado_usd": 0.0, "tokens_entrada": 0, "tokens_saida": 0,
                                           "latencias_ms": [], "modelo": modelo})
        a["chamadas"] += 1
        tot["chamadas"] += 1
        if status == "reservada":
            tot["reservadas"] += 1
            continue
        if cid in det and det[cid][0] is not None:
            ent, sai = int(det[cid][0]), int(det[cid][1])
            origem_tokens["medido"] += 1
        else:
            par = _entrada_saida(modelo, int(tokens or 0), custo, g.prices)
            ent, sai = par if par else (int(tokens or 0), 0)
            origem_tokens["derivado_do_custo"] += 1
        a["tokens_entrada"] += ent
        a["tokens_saida"] += sai
        tot["tokens_entrada"] += ent
        tot["tokens_saida"] += sai
        a["custo_usd"] += custo
        tot["custo_usd"] += custo
        if status == "ok":
            a["validas"] += 1
            tot["validas"] += 1
            if lat:
                a["latencias_ms"].append(int(lat))
        elif status == "formato_invalido":
            a["invalidas"] += 1
            a["desperdicado_usd"] += custo
            tot["truncadas_ou_invalidas"] += 1
            tot["custo_desperdicado_usd"] += custo
        else:
            a["falhas"] += 1
            tot["falhas_sem_cobranca" if custo == 0 else "custo_desperdicado_usd"] += 1 if custo == 0 else custo
    for a in por_agente.values():
        lat = sorted(a.pop("latencias_ms"))
        a["latencia_mediana_ms"] = lat[len(lat) // 2] if lat else None
        a["custo_usd"], a["desperdicado_usd"] = round(a["custo_usd"], 6), round(a["desperdicado_usd"], 6)
        a["custo_por_chamada_valida_usd"] = round(a["custo_usd"] / a["validas"], 6) if a["validas"] else None
        a["entrada_pct_dos_tokens"] = (round(100 * a["tokens_entrada"] / (a["tokens_entrada"] + a["tokens_saida"]), 1)
                                       if a["tokens_entrada"] + a["tokens_saida"] else None)
    # custo por reunião com IA: reuniões cujo evento chamou a IA (tipo_wait != sem_evento) desde a mesma data
    reunioes = [m for m in _reunioes(svc, desde or "1970-01-01T00:00:00+00:00")
                if m.get("tipo_wait") != "sem_evento" and m.get("source") != "sombra"]
    com_ia = [m for m in reunioes if any(r.get("mode") == "ia" for r in m.get("reports", []))]
    tot = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in tot.items()}
    dias = max(1e-9, (now - (_iso(linhas[0][1]) if linhas else now)).total_seconds() / 86400)
    gasto_dia = tot["custo_usd"] / dias if linhas else 0.0
    return {
        "desde": desde or (linhas[0][1] if linhas else None), "ate": now.isoformat(timespec="seconds"), **tot,
        "tokens_origem": origem_tokens,
        "custo_por_reuniao_com_ia_usd": round(tot["custo_usd"] / len(com_ia), 6) if com_ia else None,
        "reunioes_com_ia": len(com_ia),
        "projecao": {
            "media_diaria_observada_usd": round(gasto_dia, 4),
            "projecao_mensal_sem_teto_usd": round(gasto_dia * 30, 2),
            "teto_diario_usd": g.cost_ceiling, "teto_mensal_usd": g.monthly_ceiling,
            "gasto_diario_efetivo_usd": round(min(gasto_dia, g.cost_ceiling or gasto_dia), 4),
            "observacao": ("com o ritmo observado (limitado pelo teto diário), o teto mensal acaba em "
                           f"{round(g.monthly_ceiling / min(gasto_dia, g.cost_ceiling or gasto_dia), 1)} dia(s); depois "
                           "disso a IA fica desligada até o mês seguinte (nenhum teto é aumentado automaticamente)")
                          if gasto_dia and g.monthly_ceiling else None,
            "amostra_dias": round(dias, 2)},
        "por_agente": por_agente,
    }


# ---------------------------------------------------------------- eficiência antes × depois (Fase 19)
# Marcos das otimizações (horário em que entraram no ar na VPS).
OTIMIZACOES = (
    ("antes", "1970-01-01T00:00:00+00:00"),
    ("fase18_formato_estruturado_e_contexto_compacto", "2026-12-15T12:45:30+00:00"),
    ("fase19_memoria_por_cenario_deduplicacao_e_cache", "2026-12-15T13:20:00+00:00"),
)


def eficiencia_comparada(svc, now: datetime | None = None) -> dict:
    """Custo por reunião e tokens de entrada por chamada válida em cada período; economia do cache e do contexto
    compacto; taxa de respostas válidas (qualidade) no mesmo período. Nada é extrapolado: período sem reunião fica None."""
    now = _agora(now)
    db = svc.store.db
    periodos = []
    marcos = [*OTIMIZACOES, ("fim", "9999")]
    for (nome, ini), (_, fim) in zip(marcos, marcos[1:]):
        calls = db.execute("SELECT id, agent, model, tokens, cost_usd, status FROM ai_calls WHERE at>=? AND at<?", (ini, fim))
        reun = [m for m in _reunioes(svc, ini) if (m.get("at") or "") < fim and m.get("source") != "sombra"
                and any(r.get("mode") == "ia" and r.get("status") == "ok" for r in m.get("reports", []))]
        validas = [c for c in calls if c[5] == "ok"]
        custo = sum(float(c[4] or 0) for c in calls)
        ent: dict[str, list[int]] = {}
        for _, ag, modelo, tok, cst, st in validas:
            par = _entrada_saida(modelo, int(tok or 0), float(cst or 0), svc.gateway.prices)
            if par:
                ent.setdefault(ag, []).append(par[0])
        acoes: dict[str, int] = {}
        for m in reun:
            a = str((m.get("decision") or {}).get("action"))
            acoes[a] = acoes.get(a, 0) + 1
        conselho = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
        com_conselho = [m for m in reun if any(r.get("agent") == "MAGNUS" and r.get("mode") == "ia" and r.get("status") == "ok"
                                               for r in m.get("reports", []))]
        custo_conselho = sum(float(c[4] or 0) for c in calls if c[1] in conselho)
        periodos.append({"periodo": nome, "desde": ini, "chamadas": len(calls), "validas": len(validas),
                         # comparável entre períodos: só os 4 conselheiros, dividido pelas reuniões em que o conselho votou
                         "reunioes_com_conselho": len(com_conselho),
                         "custo_conselho_por_reuniao_usd": round(custo_conselho / len(com_conselho), 6) if com_conselho else None,
                         "taxa_validas_pct": round(100 * len(validas) / len(calls), 1) if calls else None,
                         "custo_usd": round(custo, 6), "reunioes_com_ia": len(reun),
                         "custo_por_reuniao_usd": round(custo / len(reun), 6) if reun else None,
                         "entrada_media_por_chamada_valida": {a: round(sum(v) / len(v)) for a, v in sorted(ent.items())},
                         "decisoes": acoes})
    try:
        usos = db.execute("SELECT agent, COUNT(*), COALESCE(SUM(custo_evitado_usd),0) FROM ai_cache_usos GROUP BY agent")
    except Exception:  # noqa: BLE001 — tabela nasce no primeiro uso
        usos = []
    try:
        ctx = db.execute("SELECT c.agent, COUNT(*), SUM(d.ctx_chars_completo), SUM(d.ctx_chars_compacto) "
                         "FROM ai_calls_detalhe d JOIN ai_calls c ON c.id=d.call_id "
                         "WHERE d.ctx_chars_completo IS NOT NULL GROUP BY c.agent")
    except Exception:  # noqa: BLE001
        ctx = []
    contexto = {a: {"chamadas": n, "caracteres_completo": int(c or 0), "caracteres_compacto": int(k or 0),
                    "reducao_pct": round(100 * (1 - (k or 0) / c), 1) if c else None} for a, n, c, k in ctx}
    tc, tk = sum(v["caracteres_completo"] for v in contexto.values()), sum(v["caracteres_compacto"] for v in contexto.values())
    return {
        "gerado_em": now.isoformat(timespec="seconds"), "periodos": periodos,
        "cache": {"reaproveitamentos": sum(int(n) for _, n, _ in usos),
                  "custo_evitado_usd": round(sum(float(v) for _, _, v in usos), 6),
                  "por_agente": {a: {"usos": int(n), "custo_evitado_usd": round(float(v), 6)} for a, n, v in usos},
                  "regra": "só resposta válida; mesma chave = mesmos dados enviados (idade das notícias e memória própria "
                           "fora da chave); validade 6 h; nunca em conversa; decisão segue para o motor de risco"},
        "contexto_completo_x_compacto": {"por_agente": contexto,
                                         "reducao_total_pct": round(100 * (1 - tk / tc), 1) if tc else None,
                                         "medida": "caracteres do texto enviado (o custo por token acompanha o tamanho); "
                                                   "nenhuma chamada extra foi feita para medir"},
        "protecoes": "nada de risco é removido: só listas vazias de objeções/incertezas/evidências e textos repetidos; "
                     "tetos de US$ 0,50/dia e US$ 5/mês inalterados",
        "limitacao": "períodos curtos e com mercados diferentes; custo por reunião depende de quantas horas tiveram evento",
    }


# ---------------------------------------------------------------- fontes de notícias (Fase 19)
CLASSE_PONTOS = {"oficial": 20, "oficial (corretora)": 18, "imprensa especializada": 12,
                 "imprensa especializada (linha editorial pró-Bitcoin)": 8}


def confiabilidade_fontes(svc, now: datetime | None = None, reunioes: int = 24) -> list[dict]:
    """Pontuação 0–100 por fonte de notícia: disponibilidade (35, taxa de sucesso em 24 h), atualidade (25, idade da
    manchete mais nova vista nas reuniões; fonte oficial publica pouco e não perde ponto por isso), corroboração
    (20, parte das manchetes confirmada por outra fonte independente; oficial não precisa) e classe (20)."""
    from palacio.data.intelligence import CONFIABILIDADE, NEWS_FEEDS
    status = {s["fonte"]: s for s in (svc.source_monitor.status() if getattr(svc, "source_monitor", None) else [])}
    recentes = [m for m in _reunioes(svc, (_agora(now) - timedelta(hours=24)).isoformat())
                if isinstance(m.get("noticias_contexto"), dict)][-reunioes:]
    saida = []
    for nome, _ in NEWS_FEEDS:
        st = next((v for k, v in status.items() if k.split(" ")[0] == nome.split(" ")[0]), None)
        classe = CONFIABILIDADE.get(nome, "não classificada")
        oficial = classe.startswith("oficial")
        taxa = st.get("taxa_de_sucesso_24h") if st else None
        vistos = [m["noticias_contexto"].get("por_fonte", {}).get(nome) for m in recentes]
        vistos = [v for v in vistos if v]
        itens = sum(v.get("itens", 0) for v in vistos)
        corr = sum(v.get("corroboradas", 0) for v in vistos)
        idades = [v["mais_nova_min"] for v in vistos if v.get("mais_nova_min") is not None]
        nova = min(idades) if idades else None
        disp = 35 * (taxa or 0)
        atual = 25.0 if oficial and (taxa or 0) > 0 else (25 if nova is not None and nova <= 360 else
                                                          12.5 if nova is not None and nova <= 1440 else 0)
        cor = 20.0 if oficial else (20 * corr / itens if itens else 0)
        pts = round(disp + atual + cor + CLASSE_PONTOS.get(classe, 5), 1)
        saida.append({"fonte": nome, "classe": classe, "pontuacao": pts,
                      "componentes": {"disponibilidade": round(disp, 1), "atualidade": round(atual, 1),
                                      "corroboracao": round(cor, 1), "classe": CLASSE_PONTOS.get(classe, 5)},
                      "estado": st.get("estado") if st else "nunca_consultada",
                      "taxa_de_sucesso_24h": taxa, "manchete_mais_nova_min": nova,
                      "manchetes_vistas": itens, "corroboradas": corr,
                      "degradada": bool(st and st.get("estado") in ("indisponivel", "instavel")),
                      "reunioes_com_registro": len(recentes)})
    return sorted(saida, key=lambda x: -x["pontuacao"])


_PALAVRAS_NOTICIA = ("notícia", "noticia", "manchete", "news", "anúncio", "anuncio", "sec", "fed", "cftc", "binance")


def _cita(texto: str, titulos: list[str], extras=_PALAVRAS_NOTICIA) -> bool:
    import re
    t = (texto or "").lower()
    palavras = set(re.findall(r"[a-zà-ú0-9]{5,}", t))
    if any(re.search(rf"\b{re.escape(e)}\b", t) for e in extras):
        return True
    return any(len(palavras & set(re.findall(r"[a-z0-9]{5,}", ti.lower()))) >= 2 for ti in titulos)


def impacto_noticias(svc, desde: str = ATIVACAO_IA) -> dict:
    """Quanto as notícias pesaram no ORACLE e no MAGNUS: em quantas reuniões o ORACLE citou manchetes, que sinal deu,
    e se o MAGNUS mencionou o ORACLE/notícias na decisão. Medida textual simples e declarada (não é causalidade)."""
    linhas, n_noticias = [], []
    for m in _reunioes(svc, desde):
        if m.get("source") == "sombra":
            continue
        rep = {r.get("agent"): r for r in m.get("reports", [])}
        o, g = rep.get("ORACLE") or {}, rep.get("MAGNUS") or {}
        if o.get("status") != "ok" or o.get("mode") != "ia":
            continue
        ctx = m.get("noticias_contexto") or {}
        titulos = ctx.get("titulos") or []
        if ctx:
            n_noticias.append(ctx.get("n", 0))
        dec = m.get("decision") or {}
        linhas.append({"em": m.get("at"), "ativo": m.get("symbol"), "noticias": ctx.get("n"),
                       "oficiais": ctx.get("oficiais"), "oracle_sinal": o.get("signal"),
                       "oracle_citou_noticia": _cita(o.get("summary", ""), titulos),
                       "magnus_avaliou": g.get("status") == "ok",
                       "magnus_mencionou_oracle_ou_noticia": g.get("status") == "ok" and (
                           "oracle" in f"{g.get('summary', '')} {dec.get('rationale', '')}".lower()
                           or _cita(f"{g.get('summary', '')} {dec.get('rationale', '')}", titulos)),
                       "decisao": dec.get("action")})
    n = len(linhas)
    pct = (lambda k: round(100 * sum(1 for x in linhas if x[k]) / n, 1) if n else None)
    dirc = [x for x in linhas if x["oracle_sinal"] in ("BUY", "SELL", "CLOSE")]
    return {"reunioes_com_oracle_ia": n, "noticias_media_por_reuniao": (round(sum(n_noticias) / len(n_noticias), 1)
                                                                       if n_noticias else None),
            "oracle_citou_noticia_pct": pct("oracle_citou_noticia"),
            "oracle_sinal": {s: sum(1 for x in linhas if x["oracle_sinal"] == s) for s in
                             sorted({x["oracle_sinal"] for x in linhas}, key=str)},
            "magnus_mencionou_oracle_ou_noticia_pct": pct("magnus_mencionou_oracle_ou_noticia"),
            "oracle_direcional_e_magnus_seguiu": sum(1 for x in dirc if x["decisao"] == x["oracle_sinal"]),
            "oracle_direcional": len(dirc), "ultimas": linhas[-6:],
            "limitacao": "citação medida por palavras em comum com as manchetes; contexto de notícias por reunião só "
                         "existe a partir da Fase 19"}


# ---------------------------------------------------------------- memória dos 18 quantitativos (investigação)
PROTECAO = ("GUARDIAN", "SHIELD", "CAPITAL", "SENTINEL", "EXECUTOR", "AUDITOR")


def memoria_quantitativos(svc, diag: list[dict] | None = None) -> list[dict]:
    """Quem ganharia com memória histórica, sem IA paga. Regra declarada: agente de proteção não usa memória para mudar
    comportamento (as proteções são determinísticas); agente que só repete WAIT/texto não ganha nada com memória
    enquanto a lógica dele não mudar; agente que emite direção ganha calibragem com o próprio histórico de acertos
    (tabela predictions, cálculo local); medidores de mercado ganham base histórica local (percentil do próprio
    indicador), também sem custo."""
    from palacio.agents.registry import AI_AGENTS
    diag = diag if diag is not None else diagnostico_agentes(svc)
    out = []
    for a in diag:
        nome = a["agente"]
        if nome in AI_AGENTS:
            continue
        sinais = a["contribuicao"]["sinais"]
        direcional = any(k in ("BUY", "SELL", "CLOSE") for k in sinais)
        repetitivo = any(x.startswith("repete o mesmo texto") for x in a["achados"])
        if nome in PROTECAO:
            v, como = "não", "proteção determinística: memória não deve alterar regra de risco (só trilha de auditoria)"
        elif direcional:
            v, como = ("sim", "calibrar o sinal com a própria taxa de acerto por regime (predictions; cálculo local). "
                              "Hoje o conselho já recebe esse histórico em acertos_e_erros/situacoes_semelhantes")
        elif repetitivo:
            v, como = "baixo", "saída quase constante: memória não muda nada enquanto a regra do agente não mudar"
        else:
            v, como = "possível", "base histórica local do próprio indicador (ex.: percentil de 30 dias), sem IA paga"
        out.append({"agente": nome, "beneficio": v, "como": como, "sinais": sinais,
                    "previsoes_avaliadas": a["contribuicao"].get("previsoes_avaliadas"),
                    "ja_chega_ao_conselho": nome == "TREND"})
    return out


# ---------------------------------------------------------------- 24 agentes
def diagnostico_agentes(svc, now: datetime | None = None, amostra: int = 24) -> list[dict]:
    from palacio.data.fontes import CATALOG
    from palacio.orchestrator.pipeline import HIERARCHY
    from palacio.store import SHARED_MEMORY
    now = _agora(now)
    db = svc.store.db
    snap = svc.office.snapshot()
    fontes: dict[str, list[str]] = {}
    for nome, agente, _url, _o in CATALOG:
        fontes.setdefault(agente, []).append(nome)
    memorias = dict(db.execute("SELECT agent, COUNT(*) FROM memory GROUP BY agent"))
    reunioes = [m for m in svc.store.events("meeting", 300) if m.get("source") != "sombra"]
    custo = {a: (n, float(c or 0)) for a, n, c in db.execute(
        "SELECT agent, COUNT(*), SUM(cost_usd) FROM ai_calls WHERE status<>'reservada' GROUP BY agent")}
    acertos = {}
    try:
        for ag, n, ok in db.execute("SELECT agent, COUNT(*), SUM(CASE WHEN correct=1 THEN 1 ELSE 0 END) FROM predictions "
                                    "WHERE correct IS NOT NULL GROUP BY agent"):
            acertos[ag] = (int(n), int(ok or 0))
    except Exception:  # noqa: BLE001
        pass
    ia_cfg = {}
    for a in ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"):
        try:
            ia_cfg[a] = svc.gateway.agent_config(a).memory_entries
        except Exception:  # noqa: BLE001
            ia_cfg[a] = None
    out = []
    for a in snap:
        nome = a["name"]
        rel = [r for m in reunioes for r in m.get("reports", []) if r.get("agent") == nome][:amostra]
        resumos = [r.get("summary", "") for r in rel if r.get("status") == "ok"]
        sinais = [r.get("signal") for r in rel if r.get("status") == "ok"]
        contrib = [m.get("dossie", {}).get("contribuicoes", {}).get(nome) for m in reunioes[:amostra]]
        contrib = [c for c in contrib if c]
        alinhado = [c.get("alinhado_com_decisao") for c in contrib if c.get("alinhado_com_decisao") is not None]
        usado_por = sorted(k for k, v in HIERARCHY.items() if nome in v)
        repetitivo = len(resumos) >= 6 and len(set(resumos)) <= max(1, len(resumos) // 6)
        n_mem = int(memorias.get(nome, 0))
        consulta = ia_cfg.get(nome)
        achados = []
        if repetitivo:
            achados.append(f"repete o mesmo texto: {len(set(resumos))} resumo(s) distinto(s) em {len(resumos)} execuções")
        if n_mem and not consulta:
            achados.append("grava memória, mas não a consulta (agente de cálculo; a memória serve de trilha de auditoria)")
        if sinais and all(s == "WAIT" for s in sinais) and nome not in ("EXECUTOR", "AUDITOR"):
            achados.append(f"sinal sempre WAIT nas últimas {len(sinais)} execuções válidas (contribuição direcional nula)")
        n_ac, ok_ac = acertos.get(nome, (0, 0))
        out.append({
            "agente": nome, "funcao": a.get("role"), "departamento": a.get("department_name"), "estado": a["status"],
            "ultima_execucao_valida": a.get("last_analysis_at"), "ultima_atividade": a.get("last_activity_at"),
            "informacao_processada": (a.get("last_analysis") or "")[:240],
            "fontes": fontes.get(nome) or (["candles da Binance (data-api.binance.vision)"] if nome not in usado_por and
                                           nome not in HIERARCHY else []),
            "consome_relatorios_de": list(HIERARCHY.get(nome, ())),
            "alimenta": usado_por,
            "memorias_registradas": n_mem,
            "memorias_consultadas_por_chamada": consulta if consulta is not None else 0,
            "memoria_coletiva_consultada": 3 if nome in HIERARCHY else 0,
            "contribuicao": {"execucoes_validas": len(resumos), "sinais": {s: sinais.count(s) for s in set(sinais)},
                             "alinhado_com_decisao": f"{sum(bool(x) for x in alinhado)}/{len(alinhado)}" if alinhado else None,
                             "previsoes_avaliadas": n_ac, "previsoes_corretas": ok_ac,
                             "taxa_de_acerto_pct": round(100 * ok_ac / n_ac, 1) if n_ac else None},
            "falhas": {"total": a.get("errors_total", 0), "ultima": a.get("last_error"), "em": a.get("last_error_at"),
                       "recuperado": bool(a.get("last_error")) and a["status"] not in ("error", "disconnected")},
            "custo_ia": {"chamadas": custo.get(nome, (0, 0))[0], "usd": round(custo.get(nome, (0, 0.0))[1], 6)},
            "modo": a.get("last_mode"), "usa_ia": a.get("uses_ai"),
            "achados": achados,
        })
    return out


# ---------------------------------------------------------------- financeiro
def auditoria_financeira(svc, desde: str = ATIVACAO_IA, now: datetime | None = None) -> dict:
    now = _agora(now)
    reunioes = [m for m in _reunioes(svc, desde) if m.get("source") != "sombra"]
    acoes, waits, risco = {}, {}, {"aprovadas": 0, "vetadas": 0, "sem_ordem": 0}
    motivos_wait: dict[str, int] = {}
    oportunidades_id = []
    for m in reunioes:
        a = m["decision"]["action"]
        acoes[a] = acoes.get(a, 0) + 1
        if a == "WAIT":
            t = m.get("tipo_wait") or "sem tipo"
            waits[t] = waits.get(t, 0) + 1
            if t == "decisao_do_conselho":
                chave = _motivo_curto(m["decision"].get("rationale", ""))
                motivos_wait[chave] = motivos_wait.get(chave, 0) + 1
        else:
            oportunidades_id.append({"em": m["at"], "ativo": m["symbol"], "acao": a,
                                     "aprovada_pelo_risco": m.get("risk_approved"), "motivos_risco": m.get("risk_reasons"),
                                     "executada": bool(m.get("fill"))})
        if m.get("risk_approved") is True:
            risco["aprovadas"] += 1
        elif m.get("risk_approved") is False:
            risco["vetadas"] += 1
        else:
            risco["sem_ordem"] += 1
    db = svc.store.db
    fills = db.execute("SELECT symbol, side, quantity, price, fee, slippage, realized_pnl, origin, created_at FROM fills "
                       "WHERE created_at>=? ORDER BY id", (desde.replace("+00:00", ""),))
    sim = {"operacoes": len(fills), "realizado_usdt": 0.0, "taxas_usdt": 0.0, "derrapagem_usdt": 0.0, "por_origem": {}}
    for sym, side, q, p, fee, slip, pnl, origem, at in fills:
        sim["realizado_usdt"] += float(pnl or 0)
        sim["taxas_usdt"] += float(fee or 0)
        sim["derrapagem_usdt"] += float(slip or 0)
        sim["por_origem"][origem] = sim["por_origem"].get(origem, 0) + 1
    w = svc.wallet()
    testnet = {"situacao": "indisponível"}
    t = getattr(svc, "testnet", None)
    if t is not None and t.disponivel:
        tecnicas, conselho, rejeitadas = [], [], []
        for conta in t.todas():
            for o in conta.ordens(500):
                if (o.get("criada_em") or "") < desde:
                    continue
                (tecnicas if o.get("origem") == "teste_controlado" else conselho).append(
                    {k: o.get(k) for k in ("criada_em", "origem", "symbol", "side", "status", "quantity")})
            for d in conta.store.events("testnet_decisao", 500):
                if d.get("at", "") >= desde and d.get("resultado") in ("recusada", "ignorada"):
                    rejeitadas.append({k: d.get(k) for k in ("at", "origem", "acao", "symbol", "resultado", "motivos")})
        testnet = {"ordens_tecnicas_de_validacao": len(tecnicas), "ordens_espontaneas_do_conselho": len(conselho),
                   "espontaneas": conselho[:20], "decisoes_recusadas_ou_ignoradas": len(rejeitadas),
                   "recusadas_detalhe": rejeitadas[:10]}
    custo_ia = sum(float(c or 0) for c, in db.execute("SELECT cost_usd FROM ai_calls WHERE at>=? AND status<>'reservada'",
                                                      (desde.replace("+00:00", ""),)))
    aberto = float(w.get("unrealized_pnl") or 0)
    return {
        "desde": desde, "ate": now.isoformat(timespec="seconds"), "reunioes": len(reunioes), "acoes": acoes,
        "wait_por_tipo": waits, "motivos_wait_do_conselho": dict(sorted(motivos_wait.items(), key=lambda x: -x[1])[:8]),
        "oportunidades_identificadas_pelo_conselho": oportunidades_id, "risco": risco,
        "simulacao": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in sim.items()},
        "testnet": testnet, "resultado_aberto_usdt": round(aberto, 6), "custo_ia_usd": round(custo_ia, 6),
        "resultado_liquido_consolidado": round(sim["realizado_usdt"] + aberto - custo_ia, 6),
        "nota": ("realizado já desconta taxas e derrapagem (simulador); custo da IA em US$ tratado como USDT 1:1; "
                 "resultado da Testnet é saldo virtual e não entra no consolidado"),
    }


def _motivo_curto(r: str) -> str:
    r = r.lower()
    for chave, rotulo in (("custo", "sem vantagem sobre os custos"), ("conflit", "sinais conflitantes"),
                          ("contrast", "sinais conflitantes"), ("não significativo", "evidência estatística fraca"),
                          ("sem casos históricos", "sem histórico comparável"), ("erro", "agentes em erro")):
        if chave in r:
            return rotulo
    return "outro"


# ---------------------------------------------------------------- oportunidades perdidas
def _preco_fechado(db, symbol: str, interval: str, ate_ms: int) -> tuple[int, float] | None:
    """Fechamento do último candle FECHADO até `ate_ms` (abertura + 1 h <= ate_ms). Nada depois disso é lido."""
    r = db.execute("SELECT open_time, close FROM candles WHERE symbol=? AND interval=? AND open_time+?<=? "
                   "ORDER BY open_time DESC LIMIT 1", (symbol, interval, H_MS, ate_ms))
    return (int(r[0][0]) + H_MS, float(r[0][1])) if r else None


def _direcao(m: dict) -> tuple[str | None, dict]:
    """Direção da hipótese: maioria dos sinais direcionais válidos. Fase 19 (dados de 15/12): só o TREND emitia sinal
    direcional, então exigir 3 votos nunca registraria nada; com 1 ou 2 votos a hipótese é marcada "minoritaria"."""
    votos = {"BUY": [], "SELL": []}
    for r in m.get("reports", []):
        if r.get("status") == "ok" and r.get("signal") in ("BUY", "SELL", "CLOSE"):
            votos["SELL" if r["signal"] == "CLOSE" else r["signal"]].append(r.get("agent"))
    b, v = len(votos["BUY"]), len(votos["SELL"])
    info = {"BUY": votos["BUY"], "SELL": votos["SELL"], "minoritaria": max(b, v) < 3}
    if b > v:
        return "BUY", info
    if v > b:
        return "SELL", info
    return None, info


def registrar_oportunidades(svc, now: datetime | None = None, desde: str = ATIVACAO_IA) -> int:
    """Pré-registra a hipótese de cada reunião em que nada foi executado mas havia direção: WAIT do conselho com
    maioria direcional dos agentes, ou ordem vetada pelo risco. Usa só o que existia no instante da reunião."""
    now = _agora(now)
    db = svc.store.db
    db.migrate(TABELA_OPORTUNIDADES)
    n = 0
    for m in _reunioes(svc, desde):
        if m.get("source") == "sombra" or m.get("fill"):
            continue
        acao = m["decision"]["action"]
        if acao in ("BUY", "SELL") and m.get("risk_approved") is False:
            direcao, origem, votos = acao, "veto_do_risco", _direcao(m)[1]
        elif acao == "WAIT" and m.get("tipo_wait") not in ("falha_tecnica",):
            direcao, votos = _direcao(m)
            origem = "wait_do_conselho" if m.get("tipo_wait") == "decisao_do_conselho" else f"wait_{m.get('tipo_wait')}"
        else:
            continue
        if not direcao:
            continue
        t_ms = int(_iso(m["at"]).timestamp() * 1000)
        p = _preco_fechado(db, m["symbol"], m.get("interval", "1h"), t_ms)
        if not p:
            continue
        for h in HORIZONTES_H:
            retro = now.timestamp() * 1000 >= p[0] + h * H_MS
            hip = (f"{'comprar' if direcao == 'BUY' else 'ficar fora / vender'} {m['symbol']} a {p[1]} "
                   f"(fechamento até {datetime.fromtimestamp(p[0] / 1000, timezone.utc):%d/%m %H:%M} UTC); "
                   f"horizonte {h} h; custo ida e volta {CUSTO_IDA_E_VOLTA_PCT}%")
            try:
                db.execute("INSERT INTO oportunidades(meeting_id, symbol, horizonte_h, origem, direcao, hipotese, votos, "
                           "entrada_ms, preco_entrada, custo_pct, registrado_em, retroativo) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (m["id"], m["symbol"], h, origem, direcao, hip, json.dumps(votos), p[0], p[1],
                            CUSTO_IDA_E_VOLTA_PCT, now.isoformat(), int(retro)))
                n += 1
            except Exception:  # noqa: BLE001 — UNIQUE(meeting_id, horizonte): já registrada
                pass
    return n


def avaliar_oportunidades(svc, now: datetime | None = None) -> int:
    now = _agora(now)
    db = svc.store.db
    db.migrate(TABELA_OPORTUNIDADES)
    agora_ms = int(now.timestamp() * 1000)
    n = 0
    for oid, sym, h, direcao, ent_ms, preco in db.execute(
            "SELECT id, symbol, horizonte_h, direcao, entrada_ms, preco_entrada FROM oportunidades WHERE avaliado_em IS NULL"):
        alvo = int(ent_ms) + int(h) * H_MS
        if agora_ms < alvo:
            continue
        r = db.execute("SELECT close FROM candles WHERE symbol=? AND interval='1h' AND open_time=?", (sym, alvo - H_MS))
        if not r:
            continue
        saida = float(r[0][0])
        bruto = (saida / float(preco) - 1) * 100
        if direcao == "BUY":
            liquido = bruto - CUSTO_IDA_E_VOLTA_PCT
            veredito = "oportunidade perdida" if liquido > 0 else "aguardar evitou prejuízo"
        else:
            liquido = -bruto - CUSTO_IDA_E_VOLTA_PCT     # quanto valeria ter ficado fora/vendido, já com custo
            veredito = "queda confirmada: ficar fora acertou" if bruto < 0 else "queda não confirmada"
        db.execute("UPDATE oportunidades SET avaliado_em=?, preco_saida=?, retorno_bruto_pct=?, retorno_liquido_pct=?, "
                   "veredito=? WHERE id=?", (now.isoformat(), saida, round(bruto, 4), round(liquido, 4), veredito, oid))
        n += 1
    return n


def resumo_oportunidades(svc) -> dict:
    db = svc.store.db
    db.migrate(TABELA_OPORTUNIDADES)
    linhas = db.execute("SELECT symbol, horizonte_h, origem, direcao, retroativo, avaliado_em, retorno_liquido_pct, veredito, "
                        "hipotese FROM oportunidades ORDER BY entrada_ms")
    out = {"registradas": len(linhas), "pendentes": sum(1 for x in linhas if not x[5]), "por_horizonte": {}}
    for h in HORIZONTES_H:
        av = [x for x in linhas if x[1] == h and x[5]]
        pre = [x for x in av if not x[4]]
        vered: dict[str, int] = {}
        for x in av:
            vered[x[7]] = vered.get(x[7], 0) + 1
        out["por_horizonte"][f"{h}h"] = {
            "avaliadas": len(av), "pre_registradas_avaliadas": len(pre), "retroativas_avaliadas": len(av) - len(pre),
            "vereditos": vered,
            "retorno_liquido_medio_pct": round(sum(x[6] for x in av) / len(av), 4) if av else None,
            "retorno_liquido_medio_pre_registradas_pct": round(sum(x[6] for x in pre) / len(pre), 4) if pre else None}
    out["ultimas"] = [{"ativo": x[0], "h": x[1], "origem": x[2], "direcao": x[3], "retroativo": bool(x[4]),
                       "avaliada": bool(x[5]), "retorno_liquido_pct": x[6], "veredito": x[7]} for x in linhas[-10:]]
    out["limitacao"] = ("amostra pequena e dependente (horas consecutivas do mesmo ativo); sem significância estatística "
                        "antes de dezenas de hipóteses pré-registradas e avaliadas")
    return out


# ---------------------------------------------------------------- retorno do investimento em IA
def roi_ia(svc, env=None, now: datetime | None = None) -> dict:
    env = os.environ if env is None else env
    now = _agora(now)
    est = env.get("PALACIO_ESTRATEGIAS_DIR")
    ranking, arq = None, None
    if est:
        arqs = sorted((Path(est) / "comparacao").glob("*.json"))
        if arqs:
            arq = arqs[-1].name
            try:
                ranking = {r["carteira"]: r for r in json.loads(arqs[-1].read_text("utf-8")).get("ranking", [])}
            except (OSError, ValueError):
                ranking = None
    custo = sum(float(c or 0) for c, in svc.store.db.execute("SELECT cost_usd FROM ai_calls WHERE status<>'reservada'"))
    w = svc.wallet()
    inicial = float(svc.store.get("initial_cash", "0") or 0)
    com_ia = float(w["equity"])
    out = {"gerado_em": now.isoformat(timespec="seconds"), "arquivo_comparacao": arq,
           "custo_ia_total_usd": round(custo, 6),
           "limites_mantidos": {"diario_usd": svc.gateway.cost_ceiling, "mensal_usd": svc.gateway.monthly_ceiling},
           "carteiras": {}}
    base = 10000.0
    out["carteiras"]["conselho_com_ia"] = {"patrimonio": com_ia, "inicial": inicial or None,
                                           "resultado_pct": round((com_ia / inicial - 1) * 100, 4) if inicial else None,
                                           "fonte": "carteira oficial (ao vivo)"}
    for nome, rotulo in (("regras_sem_ia", "conselho_sem_ia"), ("sma_10_30", "estrategia_sma_10_30"),
                         ("sma_20_50", "estrategia_sma_20_50"), ("comprar_e_manter_100", "comprar_e_manter"),
                         ("caixa", "caixa")):
        r = (ranking or {}).get(nome)
        if r:
            out["carteiras"][rotulo] = {"patrimonio": r["patrimonio"], "resultado_pct": r["resultado_liquido_pct"],
                                        "fonte": f"comparacao/{arq} (sombra, capital {base:.0f})"}
    sem = (ranking or {}).get("regras_sem_ia")
    if sem and inicial:
        # mesma base: resultado em % de cada carteira aplicado ao capital de referência
        ganho_ia = (com_ia / inicial - 1) * base
        ganho_sem = (float(sem["patrimonio"]) / base - 1) * base
        incremental = ganho_ia - ganho_sem - custo
        out["incremental"] = {"capital_de_referencia": base, "resultado_com_ia": round(ganho_ia, 4),
                              "resultado_sem_ia": round(ganho_sem, 4), "custo_ia": round(custo, 6),
                              "incremental_liquido": round(incremental, 4),
                              "resultado_por_dolar_de_ia": round(incremental / custo, 4) if custo else None}
    out["conclusao"] = ("sem operações do conselho no período: a IA ainda não gerou resultado; o incremental é o custo "
                        "com sinal negativo. Ampliar o orçamento só se justificaria com incremental positivo e "
                        "significativo em amostra longa (não é o caso).") if not out.get("incremental") or \
        out["incremental"]["incremental_liquido"] <= 0 else \
        "incremental positivo, mas a amostra ainda é curta para concluir vantagem; os limites atuais continuam."
    out["limitacao"] = ("períodos de início diferentes entre carteiras; capitais normalizados; menos de 30 dias não "
                        "tem valor estatístico")
    return out


def diagnostico_financeiro_texto(svc, env=None, now: datetime | None = None) -> str:
    f = auditoria_financeira(svc, now=now)
    ia = auditoria_ia(svc, ATIVACAO_IA, now)
    op = resumo_oportunidades(svc)
    roi = roi_ia(svc, env, now)
    inc = roi.get("incremental") or {}
    linhas = [
        "📊 Diagnóstico financeiro (dados reais, desde a ativação da IA às 03:00 BRT de 15/12)",
        f"Reuniões: {f['reunioes']} · ações: {f['acoes']} · WAIT por tipo: {f['wait_por_tipo']}",
        f"Risco: {f['risco']['aprovadas']} aprovada(s), {f['risco']['vetadas']} vetada(s)",
        f"Simulação: {f['simulacao']['operacoes']} operação(ões) · realizado {f['simulacao']['realizado_usdt']:.4f} · "
        f"aberto {f['resultado_aberto_usdt']:.4f} · taxas {f['simulacao']['taxas_usdt']:.4f}",
        f"Testnet: {f['testnet'].get('ordens_espontaneas_do_conselho', 0)} ordem(ns) do conselho · "
        f"{f['testnet'].get('ordens_tecnicas_de_validacao', 0)} técnica(s) de validação (fora do resultado)",
        f"IA: US$ {ia['custo_usd']:.4f} em {ia['chamadas']} chamadas ({ia['validas']} válidas, "
        f"{ia['truncadas_ou_invalidas']} inválidas, US$ {ia['custo_desperdicado_usd']:.4f} desperdiçados)",
        f"Resultado líquido consolidado: {f['resultado_liquido_consolidado']:.4f} (negativo = custo da IA sem operações)",
        f"ROI da IA: incremental {inc.get('incremental_liquido', '—')} · por dólar {inc.get('resultado_por_dolar_de_ia', '—')}",
        f"Oportunidades: {op['registradas']} hipótese(s), {op['pendentes']} pendente(s); "
        + "; ".join(f"{h}: {d['avaliadas']} avaliadas, média {d['retorno_liquido_medio_pct']}%" for h, d in op["por_horizonte"].items()),
        "Limitação: menos de 1 dia de amostra; nenhum número aqui tem significância estatística.",
    ]
    return "\n".join(linhas)


def main(acao: str = "oportunidades") -> int:
    from palacio.service import Service
    svc = Service()
    r = registrar_oportunidades(svc)
    a = avaliar_oportunidades(svc)
    print(json.dumps({"ok": True, "registradas": r, "avaliadas": a}, ensure_ascii=False))
    return 0
