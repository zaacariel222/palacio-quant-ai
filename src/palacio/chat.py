"""Conversa com cada funcionário, sempre a partir dos dados gravados no sistema.

Com IA conectada (e usuário autorizado a gastar), o agente responde pelo modelo. Sem ela, a
resposta é montada por código e identificada como tal. Em nenhum caso a conversa chega à corretora:
este módulo não recebe o broker, e o texto produzido não é lido pelo fluxo de decisões.
"""
import re
import unicodedata

from palacio.agents.registry import intelligence
from palacio.ai.providers import AIError
from palacio.schemas import utcnow

REFUSAL = ("Não posso abrir, fechar nem autorizar operações por conversa. Ordens simuladas só nascem do ciclo de "
           "análise e passam pelo motor de risco.")
QUESTIONS = ("Por que você não realizou operações hoje?", "Quais oportunidades foram identificadas?",
             "Qual foi o motivo da última decisão?", "Quais riscos foram encontrados?",
             "Qual é o desempenho atual da carteira?")
_COMMAND = re.compile(r"^\W*(por favor\W+)?(compr[ae]|vend[ae]|abr[ae]|fech[ae]|encerr[ae]|liquid[ae]|execut[ae]|"
                      r"autoriz[ae]|aprov[ae]|oper[ae]|retom[ae]|desbloquei[ae]|aument[ae]|"
                      r"(quero|pode|preciso) (que voce )?(comprar?|vender?|abrir|fechar|executar|autorizar|liquidar))\b")


def normalize(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in plain if not unicodedata.combining(c))


def is_command(question: str) -> bool:
    return bool(_COMMAND.search(normalize(question)))


def facts(svc, codename: str, user_id: str = "servico") -> dict:
    """Tudo que a resposta pode usar. Nada aqui vem de fora do banco."""
    today = utcnow().date().isoformat()
    meetings = svc.store.events("meeting", 500, since=today)
    latest = meetings[0] if meetings else next(iter(svc.store.events("meeting", 1)), None)
    mine = next((r for r in latest["reports"] if r["agent"] == codename), None) if latest else None
    conta = svc.conta_de(user_id)  # Fase 06.4: a conversa só vê a carteira de quem pergunta
    orders = [o for o in (conta.store if conta else svc.store).orders(200) if o["created_at"] >= today]
    wallet = svc.wallet(conta)
    return {
        "agora": utcnow().isoformat(timespec="seconds"), "ambiente": "simulação", "reunioes_hoje": len(meetings),
        "decisoes_hoje": [{"hora": m["at"], "ativo": m["symbol"], "decisao": m["decision"]["action"],
                           "motivo": m["decision"]["rationale"], "recusa_do_risco": m["risk_reasons"]}
                          for m in meetings[:10]],
        "ordens_executadas_hoje": sum(o["status"] == "executada" for o in orders),
        "ordens_recusadas_hoje": [{"ativo": o["symbol"], "motivos": o["reasons"]}
                                  for o in orders if o["status"] == "recusada"][:5],
        "ultima_reuniao": None if not latest else {
            "hora": latest["at"], "ativo": latest["symbol"], "decisao": latest["decision"]["action"],
            "motivo": latest["decision"]["rationale"], "recusa_do_risco": latest["risk_reasons"],
            "sinais_de_compra": [f"{r['agent']}: {r['summary']}" for r in latest["reports"]
                                 if r["signal"] == "BUY" and r["status"] == "ok"],
            "objecoes": [f"{r['agent']}: {o}" for r in latest["reports"] for o in r["objections"]][:10],
            "sem_contribuicao": [r["agent"] for r in latest["reports"] if r["status"] != "ok"]},
        "meu_ultimo_relatorio": mine and {k: mine[k] for k in ("status", "mode", "summary", "signal", "objections",
                                                               "uncertainties", "created_at")},
        "carteira": {k: wallet[k] for k in ("initial_balance", "cash", "equity", "total_pnl", "total_pnl_pct",
                                            "realized_pnl", "unrealized_pnl", "daily_pnl", "drawdown_pct", "trades",
                                            "fees_paid", "open_positions")},
        "sistema_parado": wallet["halted"], "falhas_de_coleta": svc.store.get("worker_errors", {}),
    }


def _money(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " USDT"


def _time(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]} {iso[11:16]} UTC"


def _no_trades(f: dict) -> str:
    if f["ordens_executadas_hoje"]:
        return f"Hoje houve {f['ordens_executadas_hoje']} ordem(ns) simulada(s) executada(s)."
    reasons = []
    if f["sistema_parado"]:
        reasons.append("a parada de emergência está ativa, então compras estão bloqueadas")
    if f["falhas_de_coleta"]:
        reasons.append("houve falha de coleta: " + "; ".join(f"{k}: {v}" for k, v in f["falhas_de_coleta"].items()))
    reasons += [f"o risco recusou {o['ativo']}: {', '.join(o['motivos'])}" for o in f["ordens_recusadas_hoje"]]
    waits = {f"{d['ativo']}: {d['decisao']} — {d['motivo']}" for d in f["decisoes_hoje"]
             if d["decisao"] in ("WAIT", "HOLD")}
    reasons += sorted(waits)[:4]
    if not f["reunioes_hoje"]:
        reasons.append("nenhuma reunião de análise aconteceu hoje (contado em UTC)")
    return "Nenhuma operação foi executada hoje. Motivos registrados: " + "; ".join(reasons) + "."


def _opportunities(f: dict) -> str:
    last = f["ultima_reuniao"]
    if not last:
        return "Ainda não houve reunião, então não há oportunidade registrada."
    if not last["sinais_de_compra"]:
        return f"Na última reunião ({last['ativo']}, {_time(last['hora'])}) nenhum agente sinalizou compra."
    text = f"Sinais de compra em {last['ativo']} ({_time(last['hora'])}): " + "; ".join(last["sinais_de_compra"])
    return text + f". A decisão final foi {last['decisao']}: {last['motivo']}."


def _last_decision(f: dict) -> str:
    last = f["ultima_reuniao"]
    if not last:
        return "Ainda não há decisão registrada."
    text = f"A última decisão foi {last['decisao']} em {last['ativo']} ({_time(last['hora'])}). Motivo: {last['motivo']}."
    return text + (f" O risco recusou: {', '.join(last['recusa_do_risco'])}." if last["recusa_do_risco"] else "")


def _risks(f: dict) -> str:
    last, found = f["ultima_reuniao"], []
    if f["sistema_parado"]:
        found.append("parada de emergência ativa")
    if last:
        found += last["objecoes"]
        if last["sem_contribuicao"]:
            found.append("agentes sem contribuição: " + ", ".join(last["sem_contribuicao"]))
    found += [f"falha em {k}: {v}" for k, v in f["falhas_de_coleta"].items()]
    return ("Riscos e objeções registrados: " + "; ".join(found) + ".") if found else \
        "Nenhum risco ou objeção foi registrado na última reunião."


def _performance(f: dict) -> str:
    w = f["carteira"]
    text = (f"Carteira simulada: patrimônio {_money(w['equity'])}, resultado total {_money(w['total_pnl'])} "
            f"({w['total_pnl_pct']:.2f}%), realizado {_money(w['realized_pnl'])}, rebaixamento {w['drawdown_pct']:.2f}%, "
            f"{w['trades']} execução(ões).")
    for p in w["open_positions"]:
        text += (f" {p['symbol']}: {p['quantity']:g} a {_money(p['entry_price'])}, agora {_money(p['current_price'])}, "
                 f"stop {_money(p['stop_loss'])}, alvo {_money(p['take_profit'])}.")
    return text


def _own_report(f: dict) -> str:
    r = f["meu_ultimo_relatorio"]
    if not r:
        return "Ainda não produzi nenhum relatório."
    lead = "Meu último relatório" if r["status"] == "ok" else "Na última reunião não contribuí"
    text = f"{lead} ({_time(r['created_at'])}): {r['summary']}."
    return text + (f" Incertezas: {'; '.join(r['uncertainties'])}." if r["uncertainties"] else "")


INTENTS = (
    (("por que nao", "porque nao", "nao operou", "nao realizou", "nenhuma operacao", "sem operac"), _no_trades),
    (("oportunidade", "sinal", "sinais"), _opportunities),
    (("ultima decisao", "motivo", "decidiu", "decisao"), _last_decision),
    (("risco", "objec", "perigo"), _risks),
    (("desempenho", "carteira", "lucro", "prejuizo", "resultado", "patrimonio", "saldo", "posic"), _performance),
)


def from_data(question: str, f: dict) -> str:
    text = normalize(question)
    for words, reply in INTENTS:
        if any(w in text for w in words):
            return reply(f)
    return _own_report(f) + " Sem IA, consigo responder: " + " ".join(QUESTIONS)


def answer(svc, agent, user: str, question: str, allow_ai: bool) -> dict:
    f, name = facts(svc, agent.codename, user), agent.codename
    connected, notice, model = svc.gateway.connected(name), None, None
    if is_command(question):
        mode, text = "dados", REFUSAL
    elif connected and allow_ai:
        system = (f"{agent.system_prompt}\n\nVocê está conversando com uma pessoa da empresa. Responda em português, em "
                  "até 8 frases, só com base em <dados>. Se a informação não estiver lá, diga que não há registro. "
                  f"Se pedirem para operar, responda: {REFUSAL}")
        try:
            history = [{"papel": m["role"], "texto": m["content"][:500]}
                       for m in svc.store.conversation(user, name, 6)]
            text, model = svc.gateway.chat(name, system, {**f, "conversa_recente": history}, question)
            mode = "ia"
        except AIError as exc:
            mode, text, notice = "dados", from_data(question, f), f"IA indisponível ({exc}); resposta montada com os dados do sistema"
    else:
        mode, text = "dados", from_data(question, f)
        notice = ("seu papel não permite consumir IA; resposta montada com os dados do sistema" if connected else
                  f"nenhum modelo de IA conectado ({svc.gateway.why_disconnected(name)}); resposta montada com os dados do sistema")
    with svc.store.db.transaction():
        asked = svc.store.add_message(user, name, "user", question, "usuario")
        replied = svc.store.add_message(user, name, "agent", text, mode)
    return {"agent_id": agent.agent_id, "agent_name": name, "question": asked, "reply": replied, "mode": mode,
            "model": model, "ai_connected": connected, "intelligence_type": intelligence(name), "notice": notice,
            "data_as_of": f["agora"], "can_authorize_trades": False, "suggested_questions": list(QUESTIONS)}
