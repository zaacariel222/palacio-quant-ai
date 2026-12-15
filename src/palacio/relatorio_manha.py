"""Fase 17: relatório da manhã (07:00 BRT), gerado na VPS por cron, SEM depender de sessão aberta.

Somente leitura: lê banco, carteira, Testnet, laboratório e saúde da VPS e grava JSON + Markdown em
PALACIO_RELATORIOS_DIR (volume persistente). Nada é estimado: campo sem dado fica "sem dado".
Uso: python -m palacio relatorio-manha [--horas 24]
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

BRT = timezone(timedelta(hours=-3))
CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def pasta(env=None) -> Path:
    env = os.environ if env is None else env
    return Path(env.get("PALACIO_RELATORIOS_DIR", "/app/data/relatorios_manha"))


def gerar(svc, env=None, now: datetime | None = None, horas: int = 24) -> dict:
    from palacio.central import central
    env = os.environ if env is None else env
    now = now or datetime.now(timezone.utc)
    desde = (now - timedelta(hours=horas)).isoformat()
    c = central(svc, env, now)
    db = svc.store.db

    # 1) agentes: estado real + execução/consumo no período
    chamadas = {}
    for ag, n, ok, fmt, falha, tok, custo, lat in db.execute(
            "SELECT agent, COUNT(*), SUM(CASE WHEN status='ok' THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN status='formato_invalido' THEN 1 ELSE 0 END), SUM(CASE WHEN status='falha' THEN 1 ELSE 0 END), "
            "COALESCE(SUM(tokens),0), COALESCE(SUM(cost_usd),0), AVG(latency_ms) FROM ai_calls WHERE at>=? GROUP BY agent", (desde,)):
        chamadas[ag] = {"chamadas": n, "validas": ok or 0, "formato_invalido": fmt or 0, "falhas": falha or 0,
                        "tokens": int(tok or 0), "custo_usd": round(float(custo or 0), 6),
                        "latencia_media_ms": None if lat is None else round(float(lat))}
    reunioes = [m for m in svc.store.events("meeting", 500) if m["at"] >= desde]
    contrib: dict[str, dict] = {}
    for m in reunioes:
        for r in m.get("reports", []):
            d = contrib.setdefault(r["agent"], {"relatorios": 0, "ok": 0, "sinal_diferente_de_zero": 0})
            d["relatorios"] += 1
            d["ok"] += r.get("status") == "ok"
            d["sinal_diferente_de_zero"] += bool(r.get("signal"))
    memorias = dict(db.execute("SELECT agent, COUNT(*) FROM memory GROUP BY agent"))
    agentes = []
    for a in svc.office.snapshot():
        agentes.append({"nome": a["name"], "estado": a["status"], "ultima_execucao": a.get("last_run_at"),
                        "ultima_analise_ok": a.get("last_analysis_at"), "duracao_ms": a.get("last_duration_ms"),
                        "falhas_total": a.get("errors_total", 0), "ultima_falha": a.get("last_error"),
                        "motivo_indisponivel": a.get("unavailable_reason"), "memorias": int(memorias.get(a["name"], 0)),
                        "ia": chamadas.get(a["name"]), "no_periodo": contrib.get(a["name"])})

    # 2–3) reuniões e decisões do MAGNUS
    por_tipo: dict[str, int] = {}
    for m in reunioes:
        k = m["decision"]["action"] if m["decision"]["action"] != "WAIT" else f"WAIT ({m.get('tipo_wait') or 'sem tipo'})"
        por_tipo[k] = por_tipo.get(k, 0) + 1
    decisoes = [{"em": m["at"], "ativo": m["symbol"], "acao": m["decision"]["action"], "tipo": m.get("tipo_wait"),
                 "justificativa": (m["decision"].get("rationale") or "")[:400]}
                for m in reunioes if m["decision"]["action"] != "WAIT" or m.get("tipo_wait") == "falha_tecnica"][:20]

    # 4) Testnet: ordens espontâneas (origem conselho/proteção), separadas dos testes técnicos
    testnet = {"situacao": c["testnet"].get("situacao")}
    t = getattr(svc, "testnet", None)
    if t is not None and t.disponivel:
        espont, tecnicas, rejeitadas = [], 0, []
        for conta in t.todas():
            for o in conta.ordens(500):
                if (o.get("criada_em") or "") < desde:
                    continue
                if o.get("origem") == "teste_controlado":
                    tecnicas += 1
                else:
                    espont.append({k: o.get(k) for k in ("criada_em", "origem", "symbol", "side", "quantity", "status", "motivo")})
            for d in conta.store.events("testnet_decisao", 500):
                if d.get("at", "") >= desde and d.get("resultado") in ("recusada", "ignorada") and d.get("origem") != "teste_controlado":
                    rejeitadas.append({k: d.get(k) for k in ("at", "acao", "symbol", "resultado", "motivos")})
        testnet |= {"ordens_espontaneas": espont, "ordens_tecnicas": tecnicas, "decisoes_recusadas_ou_ignoradas": rejeitadas[:30],
                    "contas_conectadas": c["testnet"].get("conectadas"), "automaticas": c["testnet"].get("automatico"),
                    "paradas": c["testnet"].get("paradas")}

    # 5–6) resultado líquido e comparação (arquivo de comparação das carteiras, gravado pela rotina diária)
    comparacao = None
    est = env.get("PALACIO_ESTRATEGIAS_DIR")
    if est:
        arqs = sorted((Path(est) / "comparacao").glob("*.json"))
        if arqs:
            try:
                comparacao = {"arquivo": arqs[-1].name, "ranking": json.loads(arqs[-1].read_text("utf-8")).get("ranking")}
            except (OSError, ValueError):
                comparacao = None

    # 8) falhas no período
    falhas = {"ciclos_com_erro": len([e for e in svc.store.events("cycle_error", 200) if e.get("at", "9") >= desde]),
              "agentes_com_erro": [a["nome"] for a in agentes if a["estado"] == "error"],
              "ia_respostas_invalidas": sum(v["formato_invalido"] for v in chamadas.values()),
              "ia_falhas": sum(v["falhas"] for v in chamadas.values()), "alertas_ativos": c["alertas"]}

    # 11) pendências do proprietário (derivadas do estado, não inventadas)
    pend = []
    if not env.get("PALACIO_TELEGRAM_TOKEN"):
        pend.append("Cadastrar o token do Telegram: bash /opt/palacio-quant-ai/infra/telegram_conectar.sh")
    elif not svc.store.get("telegram:vinculo"):
        pend.append("Enviar /start ao bot e confirmar o código na Central (Telegram) com 2FA")
    if c["testnet"].get("automatico"):
        pend.append("Confirmar se a execução automática da Testnet deve continuar ligada (está ligada)")
    if not svc.gateway.budget().paid_calls_authorized:
        pend.append("Chamadas pagas da IA não autorizadas (painel, 2FA)")

    # 12) próximas melhorias (a partir das evidências do período)
    prox = []
    if falhas["ia_respostas_invalidas"]:
        prox.append(f"{falhas['ia_respostas_invalidas']} resposta(s) inválida(s) da IA no período: revisar formato/teto de saída")
    sem_uso = [a["nome"] for a in agentes if a["no_periodo"] and not a["no_periodo"]["sinal_diferente_de_zero"]]
    if sem_uso:
        prox.append("Agentes sem sinal diferente de zero no período (contribuição a medir): " + ", ".join(sem_uso[:10]))
    if not reunioes:
        prox.append("Nenhuma reunião no período: verificar o trabalhador")

    ia = {"hoje": svc.gateway.usage(now), "mes": svc.gateway.month_report(now),
          "teto_diario_usd": svc.gateway.cost_ceiling, "teto_mensal_usd": svc.gateway.monthly_ceiling,
          "por_agente_no_periodo": chamadas}
    out = {"gerado_em": now.isoformat(timespec="seconds"), "periodo_horas": horas, "dinheiro_real": False,
           "agentes": agentes, "reunioes": {"total": len(reunioes), "por_resultado": por_tipo}, "decisoes_magnus": decisoes,
           "testnet": testnet, "resultado_simulado": c["resultado_liquido"], "comparacao": comparacao, "ia": ia,
           "falhas": falhas, "laboratorio": c["laboratorio"], "vps": c["vps"], "backups": c["backups"],
           "trabalhador_pesquisa": c["trabalhador_pesquisa"], "pendencias_do_proprietario": pend, "proximas_melhorias": prox}
    out["texto"] = texto(out)
    return out


def _n(v, casas=2):
    try:
        return f"{float(v):,.{casas}f}"
    except (TypeError, ValueError):
        return "sem dado"


def texto(r: dict) -> str:
    quando = datetime.fromisoformat(r["gerado_em"]).astimezone(BRT)
    L = [f"# Relatório da manhã — {quando:%d/%m/%Y %H:%M} BRT", "",
         f"Período: últimas {r['periodo_horas']} h · dinheiro real: desligado", "", "## 1. Agentes", "",
         "| Agente | Estado | Última execução | IA chamadas/válidas | Custo US$ | Latência ms | Memórias |", "|---|---|---|---|---|---|---|"]
    for a in r["agentes"]:
        ia = a["ia"] or {}
        L.append(f"| {a['nome']} | {a['estado']} | {(a['ultima_execucao'] or 'nenhuma')[:16]} | "
                 f"{ia.get('chamadas', 0)}/{ia.get('validas', 0)} | {_n(ia.get('custo_usd', 0), 4)} | {ia.get('latencia_media_ms') or '—'} | {a['memorias']} |")
    L += ["", f"## 2. Reuniões: {r['reunioes']['total']}", "", *(f"- {k}: {v}" for k, v in r["reunioes"]["por_resultado"].items()),
          "", "## 3. Decisões do MAGNUS (não-WAIT e falhas técnicas)", ""]
    L += [f"- {d['em'][:16]} {d['ativo']} {d['acao']}{' (' + d['tipo'] + ')' if d['tipo'] else ''}: {d['justificativa'][:200]}"
          for d in r["decisoes_magnus"]] or ["- nenhuma"]
    t = r["testnet"]
    L += ["", "## 4. Testnet", "", f"- situação: {t.get('situacao')} · automáticas: {t.get('automaticas')} · paradas: {t.get('paradas')}",
          f"- ordens espontâneas: {len(t.get('ordens_espontaneas') or [])} · ordens técnicas: {t.get('ordens_tecnicas', 0)}",
          f"- decisões recusadas/ignoradas: {len(t.get('decisoes_recusadas_ou_ignoradas') or [])}"]
    rs = r["resultado_simulado"]
    L += ["", "## 5. Resultado simulado", "", f"- patrimônio {_n(rs.get('patrimonio'))} · acumulada {_n(rs.get('acumulada_pct'))}% · "
          f"dia {_n(rs.get('dia_pct'))}% · taxas {_n(rs.get('taxas_pagas'))} · IA US$ {_n(rs.get('custo_ia_usd'), 4)}", "",
          "## 6. Comparação", ""]
    if r["comparacao"] and r["comparacao"].get("ranking"):
        L += [f"- {x.get('carteira')}: {_n(x.get('patrimonio'))} ({_n(x.get('resultado_liquido_pct'), 4)}%)" for x in r["comparacao"]["ranking"][:12]]
    else:
        L.append("- sem arquivo de comparação")
    ia = r["ia"]
    L += ["", "## 7. Anthropic", "", f"- hoje US$ {_n(ia['hoje'].get('cost_usd'), 4)} de {_n(ia['teto_diario_usd'])} · "
          f"mês US$ {_n(ia['mes'].get('custo_usd'), 4)} de {_n(ia['teto_mensal_usd'])}"]
    L += [f"- {k}: {v['chamadas']} chamadas, {v['validas']} válidas, {v['tokens']} tokens, US$ {_n(v['custo_usd'], 4)}"
          for k, v in ia["por_agente_no_periodo"].items()]
    f = r["falhas"]
    L += ["", "## 8. Falhas", "", f"- ciclos com erro: {f['ciclos_com_erro']} · agentes em erro: {', '.join(f['agentes_com_erro']) or 'nenhum'}",
          f"- IA: {f['ia_respostas_invalidas']} inválidas, {f['ia_falhas']} falhas", *(f"- alerta: {a}" for a in f["alertas_ativos"]),
          "", "## 9. Laboratório", "", f"- {json.dumps(r['laboratorio'], ensure_ascii=False, default=str)[:600]}",
          "", "## 10. VPS", "", f"- {json.dumps(r['vps'], ensure_ascii=False, default=str)[:600]}",
          "", "## 11. Pendências do proprietário", "", *(f"- {p}" for p in r["pendencias_do_proprietario"] or ["nenhuma"]),
          "", "## 12. Próximas melhorias", "", *(f"- {p}" for p in r["proximas_melhorias"] or ["nenhuma identificada"])]
    return "\n".join(L)


def salvar(r: dict, env=None) -> Path:
    d = pasta(env)
    d.mkdir(parents=True, exist_ok=True)
    dia = datetime.fromisoformat(r["gerado_em"]).astimezone(BRT).date().isoformat()
    (d / f"{dia}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), "utf-8")
    (d / f"{dia}.md").write_text(r["texto"], "utf-8")
    return d / f"{dia}.md"


def main(horas: int = 24) -> int:
    from palacio.service import Service
    svc = Service()
    r = gerar(svc, horas=horas)
    arquivo = salvar(r)
    enviado = False
    try:   # Fase 18: o relatório das 07h também vai ao Telegram vinculado (fila persistente; o serviço entrega)
        from palacio.telegram_bot import Bot
        b = Bot(svc, None)
        dia = datetime.fromisoformat(r["gerado_em"]).astimezone(BRT).date()
        enviado = b.enfileirar(f"manha:{dia}", r["texto"][:3900])
    except Exception:  # noqa: BLE001
        enviado = False
    print(json.dumps({"ok": True, "arquivo": str(arquivo), "reunioes": r["reunioes"]["total"],
                      "telegram_enfileirado": enviado}, ensure_ascii=False))
    return 0
