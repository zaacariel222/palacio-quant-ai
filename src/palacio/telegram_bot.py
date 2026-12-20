"""Fase 16: central de alertas do Palácio no Telegram (somente leitura, somente o proprietário).

- O token vem SÓ de PALACIO_TELEGRAM_TOKEN (gravado por infra/telegram_conectar.sh, sem eco). Nunca aparece em log,
  erro ou resposta: qualquer texto de erro passa por `_limpo`.
- Vínculo seguro: /start num chat PRIVADO gera um código de 6 dígitos (vale 10 min, 5 tentativas). O proprietário
  confirma esse código no painel, com 2FA (PUT /api/telegram/vinculo). Só então o chat passa a receber e consultar.
- Comandos só de consulta. Não existe comando de compra, venda, saque, alteração de risco ou autorização de gasto.
- Notificações com chave única (sem repetição), fila persistente no banco (sobrevive a falha e reinício), novas
  tentativas com espera crescente e no máximo 20 envios por hora. Nada usa serviço pago (API pública do Telegram).
- Mensagens em texto puro (sem parse_mode): texto de terceiros nunca vira formatação nem link ativo.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import secrets
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

log = logging.getLogger("palacio")

API = "https://api.telegram.org"
TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,64}$")
BRT = timezone(timedelta(hours=-3))
LIMITE_POR_HORA = 20
BATIMENTO = "/tmp/palacio-telegram-batimento"
CODIGO_VALIDADE_S = 600
CODIGO_TENTATIVAS = 5
COMANDOS = ("status", "carteira", "agentes", "lucro", "risco", "reunioes", "estrategias", "custos", "relatorio", "ajuda",
            "desempenho", "oportunidades", "decisoes", "memoria", "eficiencia", "roi", "diagnostico")
TABELA = ("CREATE TABLE IF NOT EXISTS telegram_saida(chave TEXT PRIMARY KEY, texto TEXT, criada_em TEXT, "
          "tentativas INTEGER, proxima_em TEXT, enviada_em TEXT, erro TEXT)")


class TelegramErro(RuntimeError):
    pass


def _limpo(texto: str, token: str) -> str:
    return texto.replace(token, "<token>") if token else texto


class Telegram:
    """Cliente mínimo da Bot API. `post` é injetável nos testes."""

    def __init__(self, token: str, post: Callable[[str, dict, float], dict] | None = None):
        if not TOKEN_RE.match(token or ""):
            raise TelegramErro("token do Telegram ausente ou em formato inválido")
        self._token, self._post = token, post or self._http

    def _http(self, url: str, payload: dict, timeout: float) -> dict:
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read(1_000_000))
        except urllib.error.HTTPError as exc:
            try:
                corpo = json.loads(exc.read(10_000))
            except ValueError:
                corpo = {}
            return {"ok": False, "error_code": exc.code, "description": corpo.get("description", f"HTTP {exc.code}"),
                    "parameters": corpo.get("parameters", {})}

    def call(self, metodo: str, payload: dict | None = None, timeout: float = 35.0) -> dict:
        try:
            r = self._post(f"{API}/bot{self._token}/{metodo}", payload or {}, timeout)
        except Exception as exc:  # noqa: BLE001 — rede: vira erro limpo, sem o token
            raise TelegramErro(_limpo(f"{type(exc).__name__}: {exc}", self._token)[:200]) from None
        if not r.get("ok"):
            espera = (r.get("parameters") or {}).get("retry_after")
            raise TelegramErro(_limpo(f"{r.get('error_code')}: {r.get('description')}"
                                      + (f" (aguardar {espera} s)" if espera else ""), self._token)[:200])
        return r.get("result")


def _num(v, casas=2) -> str:
    try:
        return f"{float(v):,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(v) -> str:
    return "—" if v is None else f"{_num(v)}%"


class Bot:
    def __init__(self, svc, tg: Telegram | None, env=None, clock: Callable[[], datetime] | None = None):
        self.svc, self.tg = svc, tg
        self.env = os.environ if env is None else env
        self.agora = clock or (lambda: datetime.now(timezone.utc))
        self.store = svc.store
        self.store.db.execute(TABELA)

    # ---------- estado persistente ----------
    def _get(self, k, d=None):
        return self.store.get(f"telegram:{k}", d)

    def _put(self, k, v):
        self.store.put(f"telegram:{k}", v)

    @property
    def chat(self) -> int | None:
        v = self._get("vinculo")
        return v["chat_id"] if v else None

    def situacao(self) -> dict:
        """Para o painel: nada de token nem do número completo do chat."""
        v, p = self._get("vinculo"), self._get("pendente")
        pend = self.store.db.execute("SELECT COUNT(*) FROM telegram_saida WHERE enviada_em IS NULL")[0][0]
        ult = self.store.db.execute("SELECT MAX(enviada_em) FROM telegram_saida")[0][0]
        falha = self.store.db.execute("SELECT erro FROM telegram_saida WHERE enviada_em IS NULL AND erro IS NOT NULL "
                                      "ORDER BY criada_em DESC LIMIT 1")
        vivo = self._get("batimento")
        return {"token_configurado": bool(self.env.get("PALACIO_TELEGRAM_TOKEN")),
                "servico_batimento": vivo, "vinculado": bool(v),
                "chat": ({"final": str(v["chat_id"])[-4:], "usuario": v.get("usuario"), "desde": v.get("em")} if v else None),
                "pendente": ({"usuario": p.get("usuario"), "nome": p.get("nome"), "expira_em": p.get("expira_em"),
                              "tentativas_restantes": CODIGO_TENTATIVAS - p.get("tentativas", 0)}
                             if p and not self._expirado(p) else None),
                "fila_pendente": pend, "ultimo_envio": ult, "ultima_falha": falha[0][0] if falha else None,
                "somente_leitura": True, "dinheiro_real": False}

    def _expirado(self, p) -> bool:
        return self.agora() >= datetime.fromisoformat(p["expira_em"])

    # ---------- vínculo ----------
    def iniciar(self, msg: dict) -> str:
        chat = msg["chat"]
        if chat.get("type") != "private":
            return "Use este bot apenas em conversa privada."
        if self.chat is not None:
            return ("Este chat já está vinculado. Use /ajuda." if chat["id"] == self.chat
                    else "Este bot é privado e já está vinculado a outra pessoa.")
        codigo = f"{secrets.randbelow(10**6):06d}"
        de = msg.get("from") or {}
        self._put("pendente", {"chat_id": chat["id"], "usuario": de.get("username"), "nome": de.get("first_name"),
                               "codigo_sha256": hashlib.sha256(codigo.encode()).hexdigest(), "tentativas": 0,
                               "expira_em": (self.agora() + timedelta(seconds=CODIGO_VALIDADE_S)).isoformat()})
        return (f"Código de vínculo: {codigo}\n\nDigite este código na Central do proprietário (Telegram), com 2FA, "
                "em até 10 minutos. Sem essa confirmação este chat não recebe nem consulta nada.")

    def vincular(self, codigo: str, user_id: str) -> dict:
        """Chamado pela API (proprietário com 2FA conferidos pelo servidor)."""
        p = self._get("pendente")
        if not p or self._expirado(p):
            raise ValueError("nenhum pedido de vínculo válido: envie /start ao bot e repita em até 10 minutos")
        if p.get("tentativas", 0) >= CODIGO_TENTATIVAS:
            self._put("pendente", None)
            raise ValueError("tentativas esgotadas: envie /start de novo")
        if not secrets.compare_digest(hashlib.sha256(codigo.strip().encode()).hexdigest(), p["codigo_sha256"]):
            p["tentativas"] = p.get("tentativas", 0) + 1
            self._put("pendente", p)
            raise ValueError(f"código incorreto ({CODIGO_TENTATIVAS - p['tentativas']} tentativa(s) restante(s))")
        self._put("vinculo", {"chat_id": p["chat_id"], "usuario": p.get("usuario"), "user_id": user_id,
                              "em": self.agora().isoformat()})
        self._put("pendente", None)
        self.store.log("telegram_vinculado", {"por": user_id, "usuario": p.get("usuario"), "chat_final": str(p["chat_id"])[-4:]})
        self._base_cursores()
        self.enfileirar("vinculo:" + self.agora().isoformat(), "✅ Vínculo confirmado pelo painel com 2FA. Você "
                        "receberá os alertas do Palácio aqui. Envie /ajuda para ver as consultas.")
        return self.situacao()

    def desvincular(self, user_id: str) -> dict:
        self._put("vinculo", None)
        self.store.db.execute("DELETE FROM telegram_saida WHERE enviada_em IS NULL")
        self.store.log("telegram_desvinculado", {"por": user_id})
        return self.situacao()

    # ---------- fila de saída ----------
    def enfileirar(self, chave: str, texto: str) -> bool:
        if self.chat is None:
            return False
        agora = self.agora().isoformat()
        existe = self.store.db.execute("SELECT 1 FROM telegram_saida WHERE chave=?", (chave,))
        if existe:
            return False                                 # sem repetição: a chave já foi enfileirada antes
        self.store.db.execute("INSERT INTO telegram_saida(chave, texto, criada_em, tentativas, proxima_em) VALUES (?,?,?,?,?)",
                              (chave, texto[:4000], agora, 0, agora))
        return True

    def enviar_fila(self) -> int:
        if self.chat is None or self.tg is None:
            return 0
        agora = self.agora()
        hora = (agora - timedelta(hours=1)).isoformat()
        enviadas_hora = self.store.db.execute("SELECT COUNT(*) FROM telegram_saida WHERE enviada_em>=?", (hora,))[0][0]
        vagas = max(0, LIMITE_POR_HORA - enviadas_hora)
        linhas = self.store.db.execute("SELECT chave, texto, tentativas FROM telegram_saida WHERE enviada_em IS NULL "
                                       "AND proxima_em<=? ORDER BY criada_em LIMIT ?", (agora.isoformat(), vagas))
        n = 0
        for chave, texto, tent in linhas:
            try:
                self.tg.call("sendMessage", {"chat_id": self.chat, "text": texto, "disable_web_page_preview": True})
            except TelegramErro as exc:
                espera = min(60, 2 ** min(int(tent or 0), 6))            # 1, 2, 4 … até 60 min
                self.store.db.execute("UPDATE telegram_saida SET tentativas=?, proxima_em=?, erro=? WHERE chave=?",
                                      ((tent or 0) + 1, (agora + timedelta(minutes=espera)).isoformat(), str(exc), chave))
                log.warning("telegram: envio falhou (%s); nova tentativa em %s min", exc, espera)
                break                                    # rede/limite: para a rodada, a fila fica guardada
            self.store.db.execute("UPDATE telegram_saida SET enviada_em=?, erro=NULL WHERE chave=?", (agora.isoformat(), chave))
            n += 1
        return n

    # ---------- comandos (somente leitura) ----------
    def responder(self, msg: dict) -> str | None:
        texto = (msg.get("text") or "").strip()
        if not texto.startswith("/"):
            return None if self.chat != msg["chat"]["id"] else self.ajuda()
        cmd = texto.split()[0][1:].split("@")[0].lower()
        if cmd == "start":
            return self.iniciar(msg)
        if self.chat is None or msg["chat"]["id"] != self.chat:
            return None                                  # chat não autorizado: nenhuma informação
        if cmd not in COMANDOS:
            return "Comando não disponível. Pelo Telegram só existem consultas.\n\n" + self.ajuda()
        try:
            return getattr(self, f"cmd_{cmd}")()
        except Exception as exc:  # noqa: BLE001
            log.warning("telegram: consulta /%s falhou: %s", cmd, exc)
            return f"Consulta /{cmd} indisponível agora ({type(exc).__name__}). Tente de novo em instantes."

    def ajuda(self) -> str:
        return ("PALÁCIO QUANT AI — consultas (somente leitura)\n"
                "/status — serviço, agentes, IA e Testnet\n/carteira — patrimônio e posições\n/agentes — estado dos 24 agentes\n"
                "/lucro — rentabilidade e custos\n/risco — limites, drawdown e paradas\n/reunioes — últimas decisões do MAGNUS\n"
                "/estrategias — candidatas e campeonato\n/custos — consumo da IA e tetos\n/relatorio — relatório executivo do dia\n"
                "/desempenho — resultado desde a ativação da IA\n/oportunidades — decisões rejeitadas e seu resultado\n"
                "/decisoes — WAIT, vetos e motivos\n/memoria — memórias registradas e consultadas\n"
                "/eficiencia — chamadas válidas, truncadas e custo por agente\n/roi — retorno incremental da IA\n"
                "/diagnostico — estado individual dos 24 agentes e alertas\n"
                "/ajuda — esta lista\n\nCompra, venda, saque, risco e gastos NÃO podem ser alterados pelo Telegram. "
                "Dinheiro real: desligado.")

    cmd_ajuda = ajuda

    def _central(self) -> dict:
        from palacio.central import central
        return central(self.svc, self.env, self.agora())

    def cmd_status(self) -> str:
        c = self._central()
        ag, ia = c["agentes"], c["ia"]
        cons = ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in ia["conselho"].items())
        tn = c["testnet"]
        return (f"Status — {self.agora().astimezone(BRT):%d/%m %H:%M} BRT\nServiço: {c['disponibilidade']['status']} · dinheiro real: desligado\n"
                f"Agentes: {ag['funcionais']['n']} concluídos · {ag.get('aguardando_evento', {}).get('n', 0)} aguardando evento · "
                f"{ag.get('conectados_sem_execucao', {}).get('n', 0)} sem execução · {ag['indisponiveis']['n']} indisponíveis\n"
                f"Conselho de IA: {cons}\nTestnet: {tn.get('situacao')} · conectadas {tn.get('conectadas', 0)} · "
                f"automáticas {tn.get('automatico', 0)} · paradas {tn.get('paradas', 0)}\n"
                f"Alertas ativos: {len(c['alertas'])}" + ("".join(f"\n• {a}" for a in c["alertas"][:6])))

    def cmd_carteira(self) -> str:
        w = self.svc.wallet()
        pos = "".join(f"\n• {p['symbol']}: {p['quantity']} @ {_num(p['entry_price'])} (aberto {_num(p['unrealized_pnl'])} USDT)"
                      for p in w["open_positions"]) or "\nSem posições abertas."
        out = (f"Carteira simulada (sistema)\nPatrimônio: {_num(w['equity'])} USDT · caixa {_num(w['cash'])}\n"
               f"Resultado total: {_num(w['total_pnl'])} USDT ({_pct(w['total_pnl_pct'])}) · hoje {_num(w['daily_pnl'])}\n"
               f"Drawdown: {_pct(w['drawdown_pct'])} · operações: {w['trades']}" + pos)
        v = self._get("vinculo") or {}
        t = getattr(self.svc, "testnet", None)
        if t is not None and t.disponivel and v.get("user_id"):
            try:
                conta = t.de(v["user_id"])
                if conta.conectada:
                    p = conta.carteira()
                    out += (f"\n\nTestnet (saldo virtual): caixa gerido {_num(p.cash)} USDT · posições "
                            f"{', '.join(f'{s} {q}' for s, q in p.positions.items()) or 'nenhuma'} · automática "
                            f"{'ligada' if conta.automatico else 'desligada'}{' · PARADA' if conta.parada else ''}")
            except Exception as exc:  # noqa: BLE001
                out += f"\n\nTestnet: indisponível ({type(exc).__name__})"
        return out

    def cmd_agentes(self) -> str:
        nomes = {"idle": "concluído", "working": "executando", "ready": "conectado, sem execução", "waiting_event": "aguardando evento",
                 "no_data": "sem dados", "error": "ERRO", "disconnected": "desconectado"}
        linhas = [f"• {a['name']}: {nomes.get(a['status'], a['status'])}"
                  + (f" — {a['unavailable_reason'][:80]}" if a.get("unavailable_reason") else "")
                  for a in self.svc.office.snapshot()]
        return "Agentes (estado real do backend)\n" + "\n".join(linhas)

    def cmd_lucro(self) -> str:
        r = self.svc.rentabilidade(None, self.agora())
        w = self.svc.wallet()
        return (f"Rentabilidade (simulação)\nPatrimônio: {_num(r.get('patrimonio'))} USDT (início {_num(r.get('inicial'))})\n"
                f"Acumulada: {_pct(r.get('acumulada_pct'))} · dia {_pct(r.get('dia_pct'))} · semana {_pct(r.get('semana_pct'))} · "
                f"mês {_pct(r.get('mes_pct'))}\nRealizado: {_num(w['realized_pnl'])} · aberto {_num(w['unrealized_pnl'])}\n"
                f"Custos: taxas {_num(w['fees_paid'])} · derrapagem {_num(w['slippage_paid'])} · IA US$ {_num(w['ai_cost_usd'], 4)}\n"
                "Resultado simulado; não é promessa de rentabilidade.")

    def cmd_risco(self) -> str:
        lim, w = self.svc.limits, self.svc.wallet()
        return (f"Risco (motor oficial, inalterado)\nDrawdown atual: {_pct(w['drawdown_pct'])} (máx. {lim.max_drawdown_pct}%)\n"
                f"Perda diária máx.: {lim.max_daily_loss_pct}% · por posição {lim.max_position_pct}% · exposição total "
                f"{lim.max_total_exposure_pct}%\nStop {lim.stop_loss_pct}% · alvo {lim.take_profit_pct}% · perdas seguidas máx. "
                f"{lim.max_consecutive_losses}\nCarteira parada: {'SIM' if w['halted'] else 'não'}")

    def cmd_reunioes(self) -> str:
        linhas = []
        for m in self.store.events("meeting", 6):
            quando = datetime.fromisoformat(m["at"]).astimezone(BRT)
            linhas.append(f"• {quando:%d/%m %H:%M} {m['symbol']}: {m['decision']['action']}"
                          + (f" ({m['tipo_wait']})" if m.get("tipo_wait") else "")
                          + (f" — {m['decision']['rationale'][:120]}" if m["decision"].get("rationale") else ""))
        return "Últimas reuniões (decisão do MAGNUS, sujeita ao motor de risco)\n" + ("\n".join(linhas) or "Nenhuma.")

    def cmd_estrategias(self) -> str:
        estado = self._campeonato()
        if not estado:
            return "Campeonato prospectivo: estado não disponível neste serviço."
        v = estado.get("vereditos", {})
        return (f"Campeonato prospectivo (dia {estado.get('dia')})\n" + "\n".join(f"• {k}: {s}" for k, s in list(v.items())[:12])
                + "\n\nNenhuma estratégia é promovida automaticamente.")

    def cmd_custos(self) -> str:
        g = self.svc.gateway
        hoje, mes = g.usage(self.agora()), g.month_report(self.agora())
        return (f"IA (Anthropic)\nHoje: US$ {_num(hoje.get('cost_usd'), 4)} de US$ {_num(g.cost_ceiling, 2)} · {hoje.get('calls', 0)} chamadas\n"
                f"Mês: US$ {_num(mes.get('custo_usd', mes.get('cost_usd')), 4)} de US$ {_num(g.monthly_ceiling, 2)}\n"
                f"Chamadas pagas autorizadas: {'sim' if g.budget().paid_calls_authorized else 'não'} (só pelo painel, com 2FA)")

    # ---------- Fases 18–19 (somente leitura) ----------
    def cmd_desempenho(self) -> str:
        from palacio.desempenho_ia import diagnostico_financeiro_texto
        return diagnostico_financeiro_texto(self.svc, self.env, self.agora())

    def cmd_oportunidades(self) -> str:
        from palacio.desempenho_ia import resumo_oportunidades
        r = resumo_oportunidades(self.svc)
        linhas = [f"Oportunidades (hipóteses pré-registradas): {r['registradas']} · pendentes {r['pendentes']}"]
        for h, d in r["por_horizonte"].items():
            linhas.append(f"• {h}: {d['avaliadas']} avaliadas ({d['pre_registradas_avaliadas']} pré-registradas, "
                          f"{d['retroativas_avaliadas']} retroativas) · média líquida {d['retorno_liquido_medio_pct']}% · {d['vereditos']}")
        linhas += [f"• {u['ativo']} {u['h']}h {u['direcao']} ({u['origem']}{', retroativa' if u['retroativo'] else ''}): "
                   f"{u['veredito'] or 'aguardando horizonte'}" + (f" {u['retorno_liquido_pct']}%" if u['avaliada'] else "")
                   for u in r["ultimas"][-6:]]
        return "\n".join(linhas + ["", r["limitacao"]])

    def cmd_decisoes(self) -> str:
        from palacio.desempenho_ia import auditoria_financeira
        f = auditoria_financeira(self.svc, now=self.agora())
        ops = "".join(f"\n• {_brt(o['em'])} {o['ativo']} {o['acao']} · risco {'aprovou' if o['aprovada_pelo_risco'] else 'vetou' if o['aprovada_pelo_risco'] is False else '—'}"
                      for o in f["oportunidades_identificadas_pelo_conselho"][-8:])
        return (f"Decisões desde a ativação da IA: {f['reunioes']} reuniões · {f['acoes']}\nWAIT por tipo: {f['wait_por_tipo']}\n"
                f"Motivos do conselho para WAIT: {f['motivos_wait_do_conselho']}\nRisco: {f['risco']}" + (ops or "\nNenhuma ordem proposta.")
                + self._noticias_txt())

    def _noticias_txt(self) -> str:
        from palacio.desempenho_ia import confiabilidade_fontes, impacto_noticias
        i = impacto_noticias(self.svc)
        f = confiabilidade_fontes(self.svc, self.agora())
        fontes = " · ".join(f"{x['fonte']} {x['pontuacao']:.0f}{' (degradada)' if x['degradada'] else ''}" for x in f)
        return (f"\n\nNotícias nas decisões: ORACLE (IA) em {i['reunioes_com_oracle_ia']} reunião(ões), citou manchete em "
                f"{i['oracle_citou_noticia_pct']}% · sinais {i['oracle_sinal']} · MAGNUS mencionou ORACLE/notícia em "
                f"{i['magnus_mencionou_oracle_ou_noticia_pct']}% · ORACLE direcional e MAGNUS seguiu: "
                f"{i['oracle_direcional_e_magnus_seguiu']}/{i['oracle_direcional']}\nConfiabilidade das fontes (0–100): {fontes}")

    def cmd_memoria(self) -> str:
        from palacio.desempenho_ia import diagnostico_agentes
        d = diagnostico_agentes(self.svc, self.agora())
        linhas = [f"• {a['agente']}: {a['memorias_registradas']} registradas · consulta {a['memorias_consultadas_por_chamada']} própria(s)"
                  f" + {a['memoria_coletiva_consultada']} coletiva(s)" for a in d]
        sem_uso = [a["agente"] for a in d if a["memorias_registradas"] and not a["memorias_consultadas_por_chamada"]]
        return ("Memória dos agentes\n" + "\n".join(linhas)
                + f"\n\nGravam sem consultar ({len(sem_uso)}): {', '.join(sem_uso)} — agentes de cálculo; a memória deles é trilha de auditoria."
                + self._memoria_quant_txt(d))

    def _memoria_quant_txt(self, d) -> str:
        from palacio.desempenho_ia import memoria_quantitativos
        q = memoria_quantitativos(self.svc, d)
        grupos: dict[str, list[str]] = {}
        for a in q:
            grupos.setdefault(a["beneficio"], []).append(a["agente"])
        return "\nMemória histórica para os 18 quantitativos (sem IA paga): " + " · ".join(
            f"{k}: {', '.join(v)}" for k, v in grupos.items())

    def cmd_eficiencia(self) -> str:
        from palacio.desempenho_ia import auditoria_ia
        r = auditoria_ia(self.svc, None, self.agora())
        linhas = [f"IA desde {_brt(r['desde'])}: {r['chamadas']} chamadas · {r['validas']} válidas · {r['truncadas_ou_invalidas']} "
                  f"truncadas/inválidas · US$ {_num(r['custo_usd'], 4)} (desperdício US$ {_num(r['custo_desperdicado_usd'], 4)})",
                  f"Tokens: entrada {r['tokens_entrada']} · saída {r['tokens_saida']} ({r['tokens_origem']})",
                  f"Custo por reunião com IA: US$ {r['custo_por_reuniao_com_ia_usd']} ({r['reunioes_com_ia']} reuniões)",
                  f"Média diária US$ {r['projecao']['media_diaria_observada_usd']} · mensal sem teto US$ {r['projecao']['projecao_mensal_sem_teto_usd']}"
                  f" · tetos US$ {r['projecao']['teto_diario_usd']}/dia e {r['projecao']['teto_mensal_usd']}/mês"]
        linhas += [f"• {k}: {v['validas']}/{v['chamadas']} válidas · US$ {_num(v['custo_usd'], 4)} · entrada {v['entrada_pct_dos_tokens']}% · "
                   f"{v['latencia_mediana_ms']} ms" for k, v in r["por_agente"].items()]
        if r["projecao"]["observacao"]:
            linhas.append(r["projecao"]["observacao"])
        from palacio.desempenho_ia import eficiencia_comparada
        e = eficiencia_comparada(self.svc, self.agora())
        linhas.append("Antes × depois das otimizações:")
        linhas += [f"• {p['periodo'][:40]}: conselho US$ {p['custo_conselho_por_reuniao_usd']}/reunião "
                   f"({p['reunioes_com_conselho']} reuniões) · válidas {p['taxa_validas_pct']}%" for p in e["periodos"]]
        cx = e["contexto_completo_x_compacto"]
        linhas.append(f"Cache: {e['cache']['reaproveitamentos']} reaproveitamento(s), US$ {_num(e['cache']['custo_evitado_usd'], 4)} "
                      f"evitados · contexto compacto: {cx['reducao_total_pct']}% menor que o completo")
        return "\n".join(linhas)

    def cmd_roi(self) -> str:
        from palacio.desempenho_ia import roi_ia
        r = roi_ia(self.svc, self.env, self.agora())
        cart = "\n".join(f"• {k}: {_num(v['patrimonio'])} ({v['resultado_pct']}%)" for k, v in r["carteiras"].items())
        inc = r.get("incremental") or {}
        return (f"Retorno da IA (custo total US$ {_num(r['custo_ia_total_usd'], 4)})\n{cart}\n"
                f"Incremental líquido (base {inc.get('capital_de_referencia', '—')}): {inc.get('incremental_liquido', '—')} · "
                f"por dólar de IA: {inc.get('resultado_por_dolar_de_ia', '—')}\n{r['conclusao']}\n"
                f"Limites mantidos: US$ {r['limites_mantidos']['diario_usd']}/dia e US$ {r['limites_mantidos']['mensal_usd']}/mês.\n{r['limitacao']}")

    def cmd_diagnostico(self) -> str:
        from palacio.desempenho_ia import diagnostico_agentes
        c = self._central()
        d = diagnostico_agentes(self.svc, self.agora())
        linhas = [f"Diagnóstico — {self.agora().astimezone(BRT):%d/%m %H:%M} BRT"]
        for a in d:
            ia = f" · IA {a['custo_ia']['chamadas']}x US$ {_num(a['custo_ia']['usd'], 4)}" if a["custo_ia"]["chamadas"] else ""
            linhas.append(f"• {a['agente']} ({a['estado']}): última válida {_brt(a['ultima_execucao_valida'])}"
                          f" · acerto {a['contribuicao']['taxa_de_acerto_pct']}%{ia}"
                          + (" · " + "; ".join(a["achados"])[:80] if a["achados"] else ""))
        ativos = c.get("alertas_detalhados", [])
        linhas.append(f"\nAlertas ATIVOS: {len(ativos)}" + "".join(f"\n⚠️ [{x['gravidade']}] {x['texto'][:150]}" for x in ativos))
        rec = c.get("falhas_recuperadas", [])
        if rec:
            linhas.append(f"Falhas históricas já recuperadas: {', '.join(sorted({r['agente'] for r in rec}))}")
        return "\n".join(linhas)

    def cmd_relatorio(self, dia: date | None = None) -> str:
        from palacio.relatorio_diario import relatorio
        return relatorio(self.svc, dia, self.env, self.agora())["texto"][:3900]

    # ---------- notificações ----------
    def _campeonato(self) -> dict | None:
        d = self.env.get("PALACIO_ESTRATEGIAS_DIR")
        if not d:
            return None
        try:
            return json.loads((Path(d) / "campeonato" / "estado.json").read_text("utf-8"))
        except (OSError, ValueError):
            return None

    def _base_cursores(self) -> None:
        """No vínculo: começa do estado atual (não despeja o histórico antigo no chat)."""
        db = self.store.db
        self._put("cursor_fill", db.execute("SELECT COALESCE(MAX(id),0) FROM fills")[0][0])
        self._put("cursor_reuniao", db.execute("SELECT COALESCE(MAX(id),0) FROM audit WHERE event='meeting'")[0][0])
        self._put("alertas", None)
        self._put("resumo_vinculo_feito", False)
        self._put("alertas_ativos", {})        # no vínculo: as falhas ATIVAS vão num resumo só; histórico não é enviado
        camp = self._campeonato() or {}
        self._put("vereditos", {k: _base(v) for k, v in camp.get("vereditos", {}).items()})

    def _alertas(self, c: dict, agora: datetime) -> int:
        n = 0
        ativos = {a["chave"]: a for a in c.get("alertas_detalhados", [])}
        antes = self._get("alertas_ativos")
        if antes is None:
            # Migração (Fase 16 → 18): a lista antiga guardava textos. O que foi avisado e já não está ativo recebe
            # um aviso único de que era histórico/resolvido; o que segue ativo não é repetido.
            velhos = self._get("alertas") or []
            # compara pela origem ("agente X", "fonte Y"), não pelo texto inteiro: o texto novo tem mais detalhes
            origens_ativas = {_origem_txt(a["texto"]) for a in ativos.values()}
            resolvidos = [t for t in velhos if _origem_txt(t) not in origens_ativas]
            if resolvidos:
                n += self.enfileirar(f"migracao18:{agora:%Y%m%d}", "✅ Correção dos alertas recebidos no vínculo: "
                                     f"{len(resolvidos)} eram falhas HISTÓRICAS, já recuperadas antes do envio:\n"
                                     + "\n".join(f"• {t[:150]}" for t in resolvidos[:12])
                                     + "\nOs alertas agora mostram início (BRT), ciclo, gravidade e estado atual.")
            origens_velhas = {_origem_txt(t) for t in velhos}
            antes = {k: {**a, "avisado_em": agora.isoformat()} for k, a in ativos.items()
                     if _origem_txt(a["texto"]) in origens_velhas}
            self._put("alertas", None)
        novos = [a for k, a in ativos.items() if k not in antes]
        if novos and not antes and not self._get("resumo_vinculo_feito"):
            self._put("resumo_vinculo_feito", True)
            n += self.enfileirar(f"resumo_vinculo:{agora:%Y%m%d%H%M}", "📋 Falhas ATIVAS neste momento:\n"
                                 + "\n".join(self._linha_alerta(a) for a in novos))
        else:
            for a in novos:
                n += self.enfileirar(f"alerta:{a['chave']}:{a.get('desde') or agora.isoformat()}",
                                     f"⚠️ [{a['gravidade'].upper()}] Falha ativa — {a['origem']}\n{self._linha_alerta(a)}")
        recup = {r["agente"]: r for r in c.get("falhas_recuperadas", [])}
        for k, a in antes.items():
            if k in ativos:
                continue
            r = recup.get(k.split(":", 1)[1]) if k.startswith("agente:") else None
            fim = (f"; última análise válida {_brt(r['recuperado_em'])}" if r and r.get("recuperado_em") else "")
            n += self.enfileirar(f"recuperado:{k}:{a.get('desde') or a.get('avisado_em')}",
                                 f"✅ Recuperado — {a['origem']}\nFalha iniciada {_brt(a.get('desde'))}"
                                 f"{' (ciclo ' + _brt(a['ciclo']) + ')' if a.get('ciclo') else ''} resolvida{fim}. "
                                 f"Estado atual: normal (verificado {agora.astimezone(BRT):%d/%m %H:%M} BRT).")
        self._put("alertas_ativos", {k: {**a, "avisado_em": (antes.get(k) or {}).get("avisado_em", agora.isoformat())}
                                     for k, a in ativos.items()})
        return n

    @staticmethod
    def _linha_alerta(a: dict) -> str:
        inicio = _brt(a.get("desde")) if a.get("desde") else (a.get("desde_texto") or "sem registro")
        return (f"{a['texto'][:300]}\nGravidade: {a['gravidade']} · início: {inicio}"
                + (f" · ciclo {_brt(a['ciclo'])}" if a.get("ciclo") else "")
                + (f" · estado atual: {a['estado']}" if a.get("estado") else " · estado atual: ativo"))

    def verificar(self) -> int:
        """Uma rodada: gera as notificações novas (cada uma com chave única). Devolve quantas entraram na fila."""
        if self.chat is None:
            return 0
        n, agora, db = 0, self.agora(), self.store.db
        # 1) operações simuladas (compra/venda) com resultado por operação
        cur = self._get("cursor_fill", 0)
        for fid, sym, side, qty, price, fee, pnl, origem in db.execute(
                "SELECT id, symbol, side, quantity, price, fee, realized_pnl, origin FROM fills WHERE id>? ORDER BY id LIMIT 50", (cur,)):
            res = "" if side == "BUY" or pnl is None else f"\nResultado da operação: {_num(pnl)} USDT"
            n += self.enfileirar(f"fill:{fid}", f"{'🟢 Compra' if side == 'BUY' else '🔴 Venda'} simulada · {sym}\n"
                                 f"{qty} @ {_num(price)} · taxa {_num(fee, 4)} · origem {origem}{res}")
            cur = fid
        self._put("cursor_fill", cur)
        # 2) decisões relevantes do MAGNUS (não-WAIT) e falha técnica da reunião
        cur = self._get("cursor_reuniao", 0)
        for rid, payload in db.execute("SELECT id, payload FROM audit WHERE event='meeting' AND id>? ORDER BY id LIMIT 20", (cur,)):
            m = payload if isinstance(payload, dict) else json.loads(payload)
            acao = m["decision"]["action"]
            if acao != "WAIT":
                n += self.enfileirar(f"reuniao:{m['id']}", f"🏛 MAGNUS decidiu {acao} em {m['symbol']}\n{m['decision'].get('rationale', '')[:500]}")
            elif m.get("tipo_wait") == "falha_tecnica":
                n += self.enfileirar(f"reuniao_falha:{m['at'][:13]}", f"⚠️ Reunião de {m['symbol']} terminou em falha técnica "
                                     f"(WAIT por segurança): {m['decision'].get('rationale', '')[:300]}")
            cur = rid
        self._put("cursor_reuniao", cur)
        # 3) Fase 18: alertas ATIVOS da Central (agentes, fontes, IA, VPS, backups, trabalhador) com gravidade, início
        #    em Brasília e ciclo. Um alerta é enviado quando abre e uma vez quando se recupera; enquanto continua
        #    ativo, não se repete (chave = origem + início).
        n += self._alertas(self._central(), agora)
        # 5) drawdown e parada da carteira
        w = self.svc.wallet()
        for limiar in (3, 5, 8):
            if (w["drawdown_pct"] or 0) >= limiar:
                n += self.enfileirar(f"drawdown:{limiar}:{agora:%Y%m%d}", f"📉 Drawdown da carteira simulada em {_pct(w['drawdown_pct'])} "
                                     f"(aviso de {limiar}%; limite oficial {self.svc.limits.max_drawdown_pct}%).")
        if w["halted"]:
            n += self.enfileirar(f"parada:{agora:%Y%m%d}", "⛔ Carteira simulada PARADA pelo motor de risco.")
        vigia = self.svc.store.services().get("vigia")
        if vigia and vigia["status"] == "error":
            n += self.enfileirar(f"vigia:{vigia['at'][:13]}", f"🆘 {vigia['detail']}")
        # 6) Testnet: conta parada ou desconectada
        v = self._get("vinculo") or {}
        t = getattr(self.svc, "testnet", None)
        if t is not None and t.disponivel and v.get("user_id"):
            try:
                conta = t.de(v["user_id"])
                estado = "parada" if conta.parada else "conectada" if conta.conectada else "desconectada"
                if estado != self._get("testnet_estado", estado):
                    n += self.enfileirar(f"testnet:{estado}:{agora:%Y%m%d%H%M}", f"🔌 Binance Testnet: conta {estado}"
                                         + (f" — {conta.store.get('halt_motivo', '')}" if estado == "parada" else ""))
                self._put("testnet_estado", estado)
                for simbolo, motivo in (conta.store.get("protecao_falhando") or {}).items():
                    n += self.enfileirar(f"protecao:{simbolo}:{motivo[:60]}:{agora:%Y%m%d%H}",
                                         f"🛑 Testnet, proteção de {simbolo} falhando: {motivo}")
            except Exception as exc:  # noqa: BLE001
                n += self.enfileirar(f"testnet_erro:{agora:%Y%m%d%H}", f"🔌 Binance Testnet indisponível: {type(exc).__name__}")
        # 7) consumo da IA: 50%, 80% e 100% do teto diário (uma vez por dia cada)
        g = self.svc.gateway
        teto, gasto = g.cost_ceiling or 0, float(g.usage(agora).get("cost_usd") or 0)
        for frac in (0.5, 0.8, 1.0):
            if teto and gasto >= frac * teto:
                # Fase 18: o marco (50/80/100%) só dispara o aviso; o texto mostra o consumo efetivo.
                n += self.enfileirar(f"ia:{agora:%Y%m%d}:{int(frac * 100)}", f"🤖 IA: US$ {_num(gasto, 4)} hoje = "
                                     f"{_num(100 * gasto / teto)}% do teto diário de US$ {_num(teto)} (marco de "
                                     f"{int(frac * 100)}% atingido às {agora.astimezone(BRT):%H:%M} BRT). Acima do teto, nada é chamado.")
        # 8) novas estratégias candidatas (mudança real de veredito no campeonato, não o contador de dias)
        camp = self._campeonato() or {}
        antes_v = self._get("vereditos", {})
        atuais = {k: _base(s) for k, s in camp.get("vereditos", {}).items()}
        for k, s in atuais.items():
            if k in antes_v and s != antes_v[k]:
                n += self.enfileirar(f"veredito:{k}:{s}", f"🧪 Campeonato: {k} → {camp['vereditos'][k]} (sem promoção automática).")
        self._put("vereditos", atuais)
        # 9) relatório executivo diário às 21h BRT (00:00 UTC), uma vez por dia
        brt = agora.astimezone(BRT)
        if brt.hour >= 21:
            n += self.enfileirar(f"relatorio:{brt.date()}", self.cmd_relatorio(brt.date()))
            try:
                n += self.enfileirar(f"diagnostico_financeiro:{brt.date()}", self.cmd_desempenho())
            except Exception as exc:  # noqa: BLE001 — o relatório principal já foi
                log.warning("telegram: diagnóstico financeiro indisponível: %s", exc)
        return n

    # ---------- laço do serviço ----------
    def ciclo(self, timeout: int = 25) -> None:
        offset = self._get("offset", 0)
        updates = self.tg.call("getUpdates", {"offset": offset, "timeout": timeout, "allowed_updates": ["message"]},
                               timeout=timeout + 10) or []
        for u in updates:
            self._put("offset", u["update_id"] + 1)       # confirma ANTES de responder: nunca processa duas vezes
            msg = u.get("message")
            if not msg or "chat" not in msg:
                continue
            resposta = self.responder(msg)
            if resposta:
                try:
                    self.tg.call("sendMessage", {"chat_id": msg["chat"]["id"], "text": resposta[:4000],
                                                 "disable_web_page_preview": True})
                except TelegramErro as exc:
                    log.warning("telegram: resposta não enviada: %s", exc)

    def rodar(self) -> None:
        proxima = 0.0
        falhas = 0
        while True:
            try:
                self.ciclo()
                if time.monotonic() >= proxima:
                    self.verificar()
                    proxima = time.monotonic() + 60
                self.enviar_fila()
                self._put("batimento", self.agora().isoformat())
                try:   # Fase 18: batimento local para o healthcheck do contêiner (a imagem testa a porta 8000)
                    Path(BATIMENTO).write_text(self.agora().isoformat())
                except OSError:
                    pass
                falhas = 0
            except TelegramErro as exc:
                falhas += 1
                log.warning("telegram: %s; nova tentativa em %s s", exc, min(300, 5 * 2 ** falhas))
                time.sleep(min(300, 5 * 2 ** falhas))
            except Exception as exc:  # noqa: BLE001 — o serviço não cai por uma consulta ruim
                falhas += 1
                log.exception("telegram: erro inesperado (%s)", type(exc).__name__)
                time.sleep(min(300, 5 * 2 ** falhas))


def _origem_txt(texto: str) -> str:
    """'agente MAGNUS: falha …' → 'agente MAGNUS'; 'fonte CoinDesk RSS: …' → 'fonte CoinDesk RSS'."""
    return texto.split(":", 1)[0].strip()


def _brt(iso: str | None) -> str:
    if not iso:
        return "sem registro"
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(BRT).strftime("%d/%m %H:%M BRT")
    except ValueError:
        return str(iso)


def _h(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def _base(veredito: str) -> str:
    return re.sub(r"\s*\(.*?\)", "", veredito or "").strip()


def main(verificar_so: bool = False) -> int:
    from palacio.service import Service
    token = os.environ.get("PALACIO_TELEGRAM_TOKEN", "")
    try:
        tg = Telegram(token)
    except TelegramErro as exc:
        print(json.dumps({"ok": False, "motivo": str(exc)}, ensure_ascii=False))
        if not verificar_so:
            time.sleep(600)          # sem token: não entra em reinício rápido em laço
        return 1
    if verificar_so:
        try:
            eu = tg.call("getMe", timeout=15)
        except TelegramErro as exc:
            print(json.dumps({"ok": False, "motivo": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True, "bot": "@" + str(eu.get("username")), "nome": eu.get("first_name"),
                          "proximo_passo": "envie /start ao bot e confirme o código na Central, com 2FA"}, ensure_ascii=False))
        return 0
    svc = Service()
    Bot(svc, tg).rodar()
    return 0
