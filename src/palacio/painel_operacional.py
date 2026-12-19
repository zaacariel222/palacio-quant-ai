"""Ficha de cada funcionário do escritório 3D e painel de saúde operacional (Fase 06.3).

Regra: todo campo vem de um registro real (banco, arquivo de estado, monitor de fontes) e diz de onde veio em
`evidencia`. Sem registro, o campo é null com o motivo; nada é preenchido para enfeitar o painel.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from palacio.agents.registry import DEPARTMENTS

RESEARCH = Path(__file__).resolve().parents[2] / "config" / "agents" / "classificacao_pesquisa.json"


def _research() -> dict:
    try:
        return {a["agente"]: a for a in json.loads(RESEARCH.read_text("utf-8"))["agentes"]}
    except (OSError, ValueError, KeyError):
        return {}


def _age_seconds(iso: str | None, now: datetime) -> float | None:
    if not iso:
        return None
    try:
        return round((now - datetime.fromisoformat(iso)).total_seconds(), 1)
    except ValueError:
        return None


def _prediction_quality(store, agent: str) -> dict:
    rows = store.db.execute("SELECT COUNT(*), SUM(correct), AVG(return_pct) FROM predictions WHERE agent=? AND correct IS NOT NULL",
                            (agent,))
    pending = store.db.execute("SELECT COUNT(*) FROM predictions WHERE agent=? AND correct IS NULL", (agent,))
    n, hits, avg = rows[0] if rows else (0, None, None)
    n = n or 0
    return {"previsoes_avaliadas": n, "previsoes_pendentes": pending[0][0] if pending else 0,
            "taxa_de_acerto": (hits or 0) / n if n else None, "retorno_medio_pct_seguindo_sinal": avg,
            "observacao": "taxa de acerto não dá autoridade adicional; sem teste estatístico aqui" if n else
                          "nenhuma previsão com prazo vencido ainda",
            "evidencia": "tabela predictions (registrada antes do resultado, liquidada no vencimento)"}


ESTADO_DESCRICAO = {
    "idle": "execução concluída; aguarda o próximo ciclo", "working": "executando agora",
    "ready": "IA conectada; ainda sem execução desde a conexão", "waiting_event": "IA conectada; sem evento relevante no último ciclo, não foi chamada",
    "no_data": "sem dados para trabalhar", "error": "a última execução falhou", "disconnected": "IA desconectada",
}


def agent_card(svc, codename: str, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    state = next(s for s in svc.office.snapshot() if s["name"] == codename)
    config = svc.agents[codename]
    report = state.get("report") or {}
    meetings = svc.store.events("meeting", 30)
    history = [{"reuniao": m["id"], "em": m["at"], "ativo": m["symbol"], "decisao_final": m["decision"]["action"],
                "sinal_do_agente": r.get("signal"), "resumo": r.get("summary")}
               for m in meetings for r in m.get("reports", []) if r.get("agent") == codename][:10]
    sources = [s for s in svc.source_monitor.status() if s["agente"] == codename] if svc.source_monitor else []
    if codename in ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL", "SENTINEL"):
        sources.append({"fonte": "Binance (candles)", "url": svc.client.base_url, "estado": "ver /api/system/services"})
    if codename == "FLOW":
        sources.append({"fonte": "Binance (livro de ofertas)", "url": svc.client.base_url, "estado": "ver relatório"})
    research = _research().get(codename)
    last_cycle = svc.store.get("last_cycle")
    # Fase 15: "pronto" (IA conectada, sem execução ainda) e "aguardando evento" estão disponíveis: nada os impede
    # de trabalhar no próximo ciclo. O estado real segue em "estado"; nada aqui finge execução.
    available = (state["status"] in ("idle", "working", "ready", "waiting_event")
                 and not any(s.get("estado") == "indisponivel" for s in sources))
    return {
        "nome": codename, "numero": config.number, "departamento": DEPARTMENTS[config.department][1], "cargo": config.role,
        "atividade_atual": state["activity"], "estado": state["status"],
        "estado_descricao": ESTADO_DESCRICAO.get(state["status"], state["status"]),
        "ia": ({"conectada": state.get("ai_connected"), "modelo": state.get("model"),
                "motivo_desconexao": state.get("unavailable_reason") if not state.get("ai_connected") else None,
                "uso_hoje": state.get("ai_usage_today")} if state.get("uses_ai") else None),
        "ultima_execucao": {"em": state.get("last_run_at"), "duracao_ms": state.get("last_duration_ms"),
                            "modo": state.get("last_mode"), "analises_ok": state.get("analyses_total", 0),
                            "reunioes": state.get("meetings_total", 0)},
        "ultima_analise": {"resumo": state.get("last_analysis"), "em": state.get("last_analysis_at"),
                           "status": report.get("status"), "sinal": report.get("signal"),
                           "incertezas": report.get("uncertainties", []), "evidencias": report.get("evidence", [])},
        "dados_utilizados": sorted(config.tools),
        "fontes": sources,
        "historico_de_decisoes": history,
        "qualidade_das_previsoes": _prediction_quality(svc.store, codename),
        "contribuicao_experimental": ({"classificacao": research["classificacao"], "evidencia": research["evidencia"],
                                       "recomendacao": research["recomendacao"], "origem": research.get("origem")}
                                      if research else None),
        "memoria_autorizada": {"entradas": svc.store.recall(codename, 10),
                               "escopo": "somente a memória do próprio agente (tabela memory)"},
        "proxima_tarefa": {"descricao": f"analisar o próximo candle de {svc.interval} fechado em {', '.join(svc.symbols)}",
                           "ciclo_a_cada_s": svc.cycle_seconds, "ultimo_ciclo": last_cycle},
        "falhas": {"total": state.get("errors_total", 0), "ultima": state.get("last_error"), "em": state.get("last_error_at")},
        "disponivel": available,
        "ambiente": "simulacao",
        "evidencia": "estado: /api/office; análises: auditoria 'meeting'; fontes: tabela source_checks",
    }


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _memory_mb() -> float | None:
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return None


def _grupo(agents: list[dict], *estados: str) -> dict:
    nomes = [a["name"] for a in agents if a["status"] in estados]
    return {"n": len(nomes), "nomes": nomes}


def operational_health(svc, env=None, now: datetime | None = None) -> dict:
    env = os.environ if env is None else env
    now = now or datetime.now(timezone.utc)
    agents = svc.office.snapshot()
    research = _research()
    by_class: dict[str, list[str]] = {}
    for name, r in research.items():
        by_class.setdefault(r["classificacao"], []).append(name)
    sources = svc.source_monitor.status() if svc.source_monitor else []
    health = svc.health(verify=False)
    meeting = (svc.store.events("meeting", 1) or [None])[0]
    candles = {s: svc.store.get(f"last:{s}:{svc.interval}") for s in svc.symbols}
    research_dir = Path(env["PALACIO_PESQUISA_DIR"]) if env.get("PALACIO_PESQUISA_DIR") else None
    heartbeat = _read_json(research_dir / "heartbeat.json") if research_dir else None
    checkpoint = _read_json(research_dir / "checkpoint.json") if research_dir else None
    reports = _read_json(research_dir / "relatorios_prospectivos.json") if research_dir else None
    backups_dir = Path(env["PALACIO_BACKUP_DIR"]) if env.get("PALACIO_BACKUP_DIR") else None
    backups = sorted(backups_dir.glob("*.manifest.json")) if backups_dir and backups_dir.exists() else []
    last_backup = _read_json(backups[-1]) if backups else None
    db = svc.store.db
    db_file = None if db.postgres or db.url == ":memory:" else db.url
    usage = svc.gateway.usage()
    hb_at = (heartbeat.get("em") or heartbeat.get("at") or heartbeat.get("ts")) if heartbeat else None
    if isinstance(hb_at, (int, float)):  # trabalhador grava epoch em segundos ou ms
        hb_at = datetime.fromtimestamp(hb_at / (1000 if hb_at > 1e11 else 1), timezone.utc).isoformat()
    hb_age = _age_seconds(hb_at, now)
    return {
        "gerado_em": now.isoformat(timespec="seconds"), "ambiente": "simulacao", "dinheiro_real": False,
        "agentes": {
            # Fase 14.1: "funcionais" = execução concluída com sucesso no último ciclo ou executando agora.
            # Conectado sem execução, aguardando evento e indisponível são contados à parte (soma = 24).
            "funcionais": _grupo([a for a in agents if not a.get("desatualizado")], "idle", "working"),
            "desatualizados": _grupo([a for a in agents if a.get("desatualizado")], *{a["status"] for a in agents}),
            "execucao_concluida": _grupo(agents, "idle"),
            "executando": _grupo(agents, "working"),
            "aguardando_evento": _grupo(agents, "waiting_event"),
            "conectados_sem_execucao": _grupo(agents, "ready"),
            "ia_conectada": _grupo([a for a in agents if a.get("ai_connected")], *{a["status"] for a in agents}),
            "indisponiveis": {"n": sum(a["status"] in ("no_data", "error", "disconnected") for a in agents),
                              "nomes": [a["name"] for a in agents if a["status"] in ("no_data", "error", "disconnected")]},
            "conectados_a_fontes_externas": sorted({s["agente"] for s in sources if s["estado"] == "conectada"}),
            "em_pesquisa": sorted(by_class.get("inconclusivo", []) + by_class.get("necessita_reformulacao", [])),
            "redundantes": sorted(by_class.get("redundante", [])),
            "sem_implementacao_funcional_na_pesquisa": sorted(by_class.get("sem_implementacao_funcional", [])),
            "evidencia": "/api/office (estado) e config/agents/classificacao_pesquisa.json (Fase 06.2)",
        },
        "fontes": {"ativas": [s["fonte"] for s in sources if s["estado"] == "conectada"],
                   "indisponiveis": [s["fonte"] for s in sources if s["estado"] == "indisponivel"],
                   "nunca_consultadas": [s["fonte"] for s in sources if s["estado"] == "nunca_consultada"],
                   "detalhe": sources, "evidencia": "tabela source_checks"},
        "ultimo_candle_recebido": {"por_ativo": candles, "evidencia": "estado last:<ativo>:<intervalo> (open_time em ms)"},
        "ultima_reuniao": ({"id": meeting["id"], "em": meeting["at"], "ativo": meeting["symbol"],
                            "decisao": meeting["decision"]["action"], "idade_s": _age_seconds(meeting["at"], now)}
                           if meeting else None),
        "proxima_previsao": {
            "servico": {"ultimo_ciclo": health.get("last_cycle"), "ciclo_a_cada_s": svc.cycle_seconds},
            "pesquisa_prospectiva": ({"checkpoint": checkpoint, "relatorios": (reports or {}).get("horizontes")}
                                     if checkpoint else None),
            "evidencia": "PALACIO_PESQUISA_DIR/checkpoint.json e relatorios_prospectivos.json" if research_dir
                         else "PALACIO_PESQUISA_DIR não configurado: trabalhador de pesquisa não monitorado"},
        "disponibilidade": {"status": health["status"], "servicos": health["services"], "evidencia": "tabela services (sinais de vida)"},
        "memoria": {"processo_mb": _memory_mb(), "banco_bytes": os.path.getsize(db_file) if db_file and os.path.exists(str(db_file)) else None,
                    "evidencia": "/proc/self/status e tamanho do arquivo do banco (null quando não disponível)"},
        "processamento": {"fontes_latencia_mediana_ms": {s["fonte"]: s["latencia_mediana_ms"] for s in sources},
                          "erros_do_trabalhador": health.get("errors"), "python": sys.version.split()[0]},
        "custos": {"ia_hoje": usage, "fontes_de_dados_usd": 0.0,
                   "evidencia": "tabela ai_calls; todas as fontes de dados são públicas e gratuitas"},
        "backups": ({"ultimo": last_backup.get("nome"), "criado_em": last_backup.get("criado_em"),
                     "idade_h": round(_age_seconds(last_backup.get("criado_em"), now) / 3600, 1)
                     if _age_seconds(last_backup.get("criado_em"), now) is not None else None,
                     "sha256_pacote": last_backup.get("sha256_pacote"), "evidencia": str(backups[-1].name)}
                    if last_backup else {"ultimo": None, "evidencia": "PALACIO_BACKUP_DIR não configurado ou vazio"}),
        "falhas": {"servico": health.get("errors"), "fontes": [s for s in sources if s["estado"] in ("indisponivel", "instavel")],
                   # Fase 18: só falha ATIVA (estado atual de erro/desconexão). Falha já superada vai para o histórico,
                   # com a hora da falha e a da recuperação (antes, qualquer last_error virava alerta para sempre).
                   "agentes": [{"agente": a["name"], "erro": a["last_error"] or a.get("unavailable_reason"),
                                "em": a["last_error_at"], "estado": a["status"]}
                               for a in agents if a["status"] in ("error", "disconnected")],
                   "agentes_recuperados": [{"agente": a["name"], "erro": a["last_error"], "em": a["last_error_at"],
                                            "recuperado_em": a.get("last_analysis_at"), "estado": a["status"]}
                                           for a in agents if a["last_error"] and a["status"] not in ("error", "disconnected")]},
        "trabalhador_pesquisa": _worker_state(heartbeat, hb_age, _read_json(research_dir / "status.json") if research_dir else None),
        "parado_pelo_sistema": health.get("halted"),
    }


def _worker_state(heartbeat, hb_age, status) -> dict:
    """Fase 06.4: distingue processo iniciado de trabalhador pronto para analisar (status.json do próprio trabalhador)."""
    if not heartbeat:
        return {"estado": "desconhecido", "motivo": "sem heartbeat em PALACIO_PESQUISA_DIR"}
    out = {"heartbeat": heartbeat, "idade_s": hb_age}
    if hb_age is None or hb_age >= 3 * 3600:
        return {**out, "estado": "desconhecido" if hb_age is None else "parado"}
    if not status:
        return {**out, "estado": "ativo", "pronto_para_analisar": None, "motivo": "trabalhador sem status.json (versão anterior à 06.4)"}
    keys = ("pronto_para_analisar", "motivo_nao_pronto", "ultimo_ciclo_concluido", "proxima_execucao_utc", "erros",
            "idade_dos_dados_s", "duplicacoes", "previsoes", "ciclos_concluidos")
    return {**out, **{k: status.get(k) for k in keys},
            "estado": "pronto" if status.get("pronto_para_analisar") else "iniciado_sem_dados_prontos"}
