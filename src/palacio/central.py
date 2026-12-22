"""Fase 12: Central do Proprietário — tudo lido do próprio servidor, sem valor fictício.

Cada bloco diz de onde veio ("evidencia"). Quando a fonte não existe neste ambiente, o bloco diz isso
em vez de inventar um número.
"""
from __future__ import annotations

import json
import re
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from palacio.incidentes import resumo_incidentes
from palacio.vigia_trabalhador import caminho_incidentes


def _vps() -> dict:
    out: dict = {"evidencia": "/proc/loadavg, /proc/meminfo (do host, vistos pelo contêiner) e espaço do volume de dados"}
    try:
        out["carga_1_5_15"] = [float(x) for x in Path("/proc/loadavg").read_text().split()[:3]]
        out["nucleos"] = os.cpu_count()
    except OSError:
        out["carga_1_5_15"] = None
    try:
        info = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines() if l.split()}
        total, livre = info["MemTotal"], info.get("MemAvailable", info.get("MemFree", 0))
        out["memoria"] = {"total_mb": total // 1024, "disponivel_mb": livre // 1024,
                          "uso_pct": round((1 - livre / total) * 100, 1)}
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        out["memoria"] = None
    try:
        d = shutil.disk_usage(os.environ.get("PALACIO_DATA", "/"))
        out["disco"] = {"total_gb": round(d.total / 2**30, 1), "livre_gb": round(d.free / 2**30, 1),
                        "uso_pct": round(d.used / d.total * 100, 1)}
    except OSError:
        out["disco"] = None
    return out


def _laboratorio(pasta: Path | None) -> dict:
    if not pasta or not (pasta / "laboratorio.db").exists():
        return {"situacao": "não montado neste serviço", "evidencia": "PALACIO_LABORATORIO_DIR"}
    con = sqlite3.connect(f"file:{pasta / 'laboratorio.db'}?mode=ro", uri=True)
    try:
        estados = dict(con.execute("SELECT estado, COUNT(*) FROM experimentos GROUP BY 1").fetchall())
        lotes, ultimo = con.execute("SELECT COUNT(*), MAX(gravado) FROM lotes").fetchone()
    finally:
        con.close()
    rel = sorted((pasta / "relatorios").glob("*.json")) if (pasta / "relatorios").exists() else []
    vereditos = None
    if rel:
        try:
            dados = json.loads(rel[-1].read_text("utf-8"))
            vereditos = dados.get("vereditos") or dados.get("veredito")
        except (OSError, ValueError):
            pass
    return {"experimentos": estados, "lotes": lotes, "simulacoes_aprox": lotes * 250, "ultimo_lote": ultimo,
            "ultimo_relatorio": rel[-1].name if rel else None, "vereditos": vereditos,
            "evidencia": "laboratorio.db (somente leitura) e relatorios/*.json"}


def _ranking(pasta: Path | None) -> dict:
    arqs = sorted((pasta / "comparacao").glob("*.json")) if pasta and (pasta / "comparacao").exists() else []
    if not arqs:
        return {"situacao": "sem ranking gravado ainda", "evidencia": "PALACIO_ESTRATEGIAS_DIR/comparacao/*.json"}
    dados = json.loads(arqs[-1].read_text("utf-8"))
    return {**dados, "evidencia": f"comparacao/{arqs[-1].name}"}


def _testnet(svc) -> dict:
    t = getattr(svc, "testnet", None)
    if t is None:
        return {"situacao": "desativada neste servidor", "dinheiro_real": False}
    if not t.disponivel:
        return {"situacao": "cofre indisponível (sem chave mestra)", "dinheiro_real": False}
    contas = t.todas()
    return {"situacao": "ativa", "dinheiro_real": False, "saque": "bloqueado", "contas": len(contas),
            "conectadas": sum(c.conectada for c in contas), "automatico": sum(c.automatico for c in contas),
            "paradas": sum(c.parada for c in contas),
            "evidencia": "arquivos de conta em contas/testnet (identificadores não expostos)"}


# Datas pré-registradas (docs/finalizacao/PACOTE_IMPLANTACAO.md). É um calendário: o servidor não lê o estado das
# sombras, que rodam fora deste serviço, e a tela precisa dizer isso.
EXPERIMENTOS = (("Teste oficial", "2026-12-16", "2027-01-15"), ("Sombra do núcleo", "2026-12-18", "2027-01-17"),
                ("Sombra V3", "2027-01-04", "2027-07-03"), ("Sombra B (observação)", "2027-01-11", "2027-03-12"))


def _calendario(now: datetime) -> list[dict]:
    hoje = now.date().isoformat()
    return [{"nome": n, "inicio": i, "fim_minimo": f,
             "fase": "não começou" if hoje < i else "no prazo previsto" if hoje < f else "prazo mínimo cumprido"}
            for n, i, f in EXPERIMENTOS]


def _agentes_um_a_um(svc) -> list[dict]:
    return [{"nome": a["name"], "estado": a["status"], "desatualizado": bool(a.get("desatualizado")),
             "ultima_execucao": a.get("last_run_at"), "falhas": a.get("errors_total", 0),
             "ultima_falha": a.get("last_error_at")} for a in svc.office.snapshot()]


def _protecoes(svc) -> dict:
    """Só contagens e ativos; nenhum identificador de conta."""
    out = {"sistema_parado": bool(svc.store.get("halt", False)), "liquidando": bool(svc.store.get("liquidate", False)),
           "trabalhador_ativo": svc.worker_alive(), "testnet": None}
    t = getattr(svc, "testnet", None)
    if t is not None and t.disponivel:
        contas = t.todas()
        out["testnet"] = {"contas_paradas": sum(c.parada for c in contas),
                          "protecao_falhando": sorted({s for c in contas for s in (c.store.get("protecao_falhando") or {})}),
                          "ordens_a_conciliar": sum(len(c.a_conciliar()) for c in contas)}
    return out


def _recuperacao(env, automatica: bool) -> dict:
    try:
        dados = resumo_incidentes(caminho_incidentes(env))
    except Exception as erro:  # um registro ilegível não derruba a Central
        return {"situacao": f"indisponível: {type(erro).__name__}"}
    return {"automatica": automatica, **(dados or {"itens": [], "pendentes": 0,
                                                    "situacao": "nenhum registro neste servidor"})}


def central(svc, env=None, now: datetime | None = None) -> dict:
    from palacio import aprendizado
    from palacio.painel_operacional import operational_health
    env = os.environ if env is None else env
    now = now or datetime.now(timezone.utc)
    op = operational_health(svc, env, now)
    g = svc.gateway
    reunioes = svc.store.events("meeting", 10)
    fills = [dict(zip(("symbol", "side", "quantity", "price", "fee", "realized_pnl", "origin", "created_at"), r))
             for r in svc.store.db.execute("SELECT symbol, side, quantity, price, fee, realized_pnl, origin, created_at "
                                           "FROM fills ORDER BY id DESC LIMIT 10")]
    resultado = svc.rentabilidade(None, now)
    lab = Path(env["PALACIO_LABORATORIO_DIR"]) if env.get("PALACIO_LABORATORIO_DIR") else None
    est = Path(env["PALACIO_ESTRATEGIAS_DIR"]) if env.get("PALACIO_ESTRATEGIAS_DIR") else None
    monitor = None
    if env.get("PALACIO_MONITOR_DIR"):
        try:
            monitor = json.loads((Path(env["PALACIO_MONITOR_DIR"]) / "estado.json").read_text("utf-8"))
        except (OSError, ValueError):
            monitor = None
    detalhados = alertas_estruturados(op, g.alerts(now), monitor)
    try:  # Fase 24: Central de Rentabilidade (um defeito aqui não derruba a Central)
        from palacio.prospectivo import prospectivo as _prospectivo
        prospectivo = _prospectivo(svc, now)
    except Exception as erro:
        prospectivo = {"situacao": f"indisponível: {type(erro).__name__}"}
    alertas = [a["texto"] for a in detalhados]
    return {
        "gerado_em": now.isoformat(timespec="seconds"), "dinheiro_real": False,
        "agentes_um_a_um": _agentes_um_a_um(svc), "protecoes": _protecoes(svc), "experimentos": _calendario(now),
        "recuperacao": _recuperacao(env, bool(svc.store.get("autorrecuperacao_ativa", False))),
        # o batimento externo roda fora deste processo; o servidor não tem como saber se alguém está olhando
        "monitoramento_externo": {"situacao": "não verificado por este servidor"},
        "agentes": {**op["agentes"], "aprendizado": aprendizado.desempenho_por_agente(svc.store, int(now.timestamp() * 1000))},
        "vps": _vps(),
        "disponibilidade": op["disponibilidade"], "trabalhador_pesquisa": op["trabalhador_pesquisa"],
        "testnet": _testnet(svc),
        "ia": {"hoje": g.usage(now), "mes": g.month_report(now), "teto_diario_efetivo_usd": g.cost_ceiling,
               "teto_mensal_efetivo_usd": g.monthly_ceiling,
               "conselho": {a: g.connected(a) for a in ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")}},
        "laboratorio": _laboratorio(lab),
        "ranking_carteiras": _ranking(est),
        "ultimas_operacoes": fills,
        "ultimas_decisoes": [{"id": m["id"], "em": m["at"], "ativo": m["symbol"], "acao": m["decision"]["action"],
                              "tipo_wait": m.get("tipo_wait"), "motivo": m["decision"]["rationale"][:200]}
                             for m in reunioes],
        "resultado_liquido": {k: resultado.get(k) for k in ("patrimonio", "inicial", "acumulada_pct", "dia_pct",
                                                             "taxas_pagas", "derrapagem_paga", "custo_ia_usd")}
                             | {"evidencia": "carteira oficial do sistema (simulação)"},
        "backups": ({**monitor["backups"], "verificado_em": monitor["em"],
                     "evidencia": "infra/alertas.sh (root, a cada 5 min) → /var/lib/palacio-monitor/estado.json"}
                    if monitor else op["backups"]),
        "monitor": {"em": monitor["em"], "problemas": monitor["problemas"]} if monitor else
                   {"situacao": "estado do monitor não montado neste serviço"},
        "fontes": op["fontes"], "alertas": list(dict.fromkeys(alertas)),
        "alertas_detalhados": detalhados,
        "falhas_recuperadas": op["falhas"]["agentes_recuperados"],
        "prospectivo": prospectivo,
    }


CONSELHO_ALTA = ("MAGNUS", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "EXECUTOR", "GUARDIAN", "SHIELD", "CAPITAL")


def alertas_estruturados(op: dict, ia_alertas: list[str], monitor: dict | None) -> list[dict]:
    """Fase 18: cada alerta tem chave estável (para não repetir), gravidade, início (UTC) e ciclo. Só falhas ATIVAS:
    o que já se recuperou fica em falhas_recuperadas, nunca aqui."""
    out: list[dict] = []
    for p in (monitor or {}).get("problemas", []):
        out.append({"chave": "monitor:" + _hash(p), "gravidade": "alta", "origem": "monitor da VPS", "texto": p,
                    "desde": (monitor or {}).get("em"), "ciclo": None})
    for t in ia_alertas:
        # chave sem os números: o mesmo aviso (teto diário, mensal ou de um agente) não se repete a cada centavo
        out.append({"chave": "ia:" + _hash(re.sub(r"[\d.,]+", "#", t)), "gravidade": "media", "origem": "IA", "texto": t,
                    "desde": None, "ciclo": None})
    for a in op["falhas"]["agentes"]:
        em = a.get("em")
        out.append({"chave": f"agente:{a['agente']}", "gravidade": "alta" if a["agente"] in CONSELHO_ALTA else "media",
                    "origem": f"agente {a['agente']}", "estado": a.get("estado"),
                    "texto": f"agente {a['agente']}: {a['erro']}", "desde": em,
                    "ciclo": (em[:13] + ":00Z") if em else None})
    conectadas = {}
    for f in op["fontes"]["detalhe"]:
        if f["estado"] == "conectada":
            conectadas.setdefault(f["agente"], []).append(f["fonte"])
    for f in op["falhas"]["fontes"]:
        alternativas = [x for x in conectadas.get(f["agente"], []) if x != f["fonte"]]
        out.append({"chave": f"fonte:{f['fonte']}", "gravidade": "baixa" if alternativas else "media",
                    "origem": f"fonte de {f['agente']}", "texto": f"fonte {f['fonte']}: {f['estado']}"
                    + (f" ({f.get('ultimo_erro')})" if f.get("ultimo_erro") else "")
                    + (f"; {f['agente']} segue com {len(alternativas)} outra(s) fonte(s)" if alternativas else ""),
                    # Fase 18: a última falha não é o início. Sem sucesso nas 24 h, o início fica fora da janela medida.
                    "desde": None,
                    "desde_texto": ("sem nenhum sucesso nas últimas 24 h" if not f.get("ultimo_sucesso")
                                    else f"falhando desde o último sucesso em {f['ultimo_sucesso']}"), "ciclo": None})
    if op["disponibilidade"]["status"] != "ok":
        out.append({"chave": "servico", "gravidade": "alta", "origem": "serviço",
                    "texto": f"serviço: {op['disponibilidade']['status']}", "desde": None, "ciclo": None})
    ultima = op.get("ultima_reuniao")
    if ultima and (ultima.get("idade_s") or 0) > 2 * 3600:
        out.append({"chave": "reuniao_atrasada", "gravidade": "alta", "origem": "trabalhador", "desde": ultima.get("em"),
                    "texto": f"última reunião há {ultima['idade_s'] // 3600} h: trabalhador pode estar parado", "ciclo": None})
    return out


def _hash(t: str) -> str:
    import hashlib
    return hashlib.sha256(t.encode()).hexdigest()[:12]


CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def ai_assistente(svc, reunioes: int = 200) -> dict:
    """Fase 12.1: passo a passo da ativação, qualidade das respostas e contribuição de cada conselheiro.

    Qualidade = respostas válidas ÷ chamadas (formato inválido, recusa e falha contam contra).
    Contribuição = nas reuniões em que o agente respondeu: quantas vezes o sinal dele coincidiu com a decisão
    final, quantas objeções levantou e quantas vezes a decisão foi vetada pelo motor de risco. Só descreve;
    nada muda pesos ou limites.
    """
    g = svc.gateway
    mes = g.month_report()
    contrib = {a: {"reunioes": 0, "respondeu": 0, "alinhado_com_decisao": 0, "objecoes": 0} for a in CONSELHO}
    for m in svc.store.events("meeting", reunioes):
        acao = m["decision"]["action"]
        for r in m["reports"]:
            if r["agent"] in contrib:
                c = contrib[r["agent"]]
                c["reunioes"] += 1
                if r.get("status") == "ok":
                    c["respondeu"] += 1
                    c["alinhado_com_decisao"] += int(r.get("signal") == acao)
                    c["objecoes"] += len(r.get("objections") or [])
    qualidade = {}
    for a in CONSELHO:
        x = mes["por_agente"].get(a)
        qualidade[a] = ({"chamadas": x["chamadas"], "validas": x["ok"], "taxa_valida": round(x["ok"] / x["chamadas"], 4),
                         "formato_invalido": x["formato_invalido"], "falhas": x["falhas"]}
                        if x else {"chamadas": 0, "situacao": "sem chamadas ainda"})
    chave = g.providers["claude"].configured
    b = g.budget()
    passos = [
        {"passo": 1, "descricao": "ANTHROPIC_API_KEY no .env do servidor", "ok": chave},
        {"passo": 2, "descricao": "verificar conexão (gratuito, POST /api/ai/verificar)",
         "ok": bool((svc.store.events("ai_verificacao", 1) or [{}])[0].get("ok"))},
        {"passo": 3, "descricao": "teto diário do servidor PALACIO_AI_MAX_DAILY_USD (teto duro do código: 0,50)", "ok": g.max_daily_usd > 0,
         "valor": g.max_daily_usd},
        {"passo": 4, "descricao": "teto mensal do servidor PALACIO_AI_MAX_MONTHLY_USD (teto duro do código: 5)",
         "ok": bool(g.max_monthly_usd), "valor": g.max_monthly_usd},
        {"passo": 5, "descricao": "orçamento do painel (diário e mensal)", "ok": b.daily_cost_usd > 0 and b.monthly_cost_usd > 0,
         "valor": {"diario": b.daily_cost_usd, "mensal": b.monthly_cost_usd}},
        {"passo": 6, "descricao": "autorização das chamadas pagas pelo proprietário (2FA)", "ok": b.paid_calls_authorized},
    ]
    return {"assistente": {"passos": passos, "pronto": all(p["ok"] for p in passos),
                           "efetivo": {"diario_usd": g.cost_ceiling, "mensal_usd": g.monthly_ceiling}},
            "qualidade": qualidade, "contribuicao": contrib}
