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
CODIGO_VALIDADE_S = 600
CODIGO_TENTATIVAS = 5
COMANDOS = ("status", "carteira", "agentes", "lucro", "risco", "reunioes", "estrategias", "custos", "relatorio", "ajuda")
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
        self._put("alertas", [])
        self._put("erros_agentes", sorted(a["name"] for a in self.svc.office.snapshot() if a["status"] == "error"))
        camp = self._campeonato() or {}
        self._put("vereditos", {k: _base(v) for k, v in camp.get("vereditos", {}).items()})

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
        # 3) alertas da Central (risco, IA, fontes, VPS, backups, trabalhador): só quando aparecem e quando somem
        c = self._central()
        antes, agora_al = set(self._get("alertas", [])), set(c["alertas"])
        for a in sorted(agora_al - antes):
            n += self.enfileirar(f"alerta:{_h(a)}:{agora:%Y%m%d%H}", f"⚠️ Alerta: {a}")
        for a in sorted(antes - agora_al):
            n += self.enfileirar(f"resolvido:{_h(a)}:{agora:%Y%m%d%H}", f"✅ Resolvido: {a}")
        self._put("alertas", sorted(agora_al))
        # 4) falhas e recuperação dos agentes
        erros_antes = set(self._get("erros_agentes", []))
        snap = {a["name"]: a for a in self.svc.office.snapshot()}
        erros = {k for k, a in snap.items() if a["status"] == "error"}
        for k in sorted(erros - erros_antes):
            n += self.enfileirar(f"agente_erro:{k}:{agora:%Y%m%d%H}", f"⚠️ Agente {k} falhou: {(snap[k].get('unavailable_reason') or '')[:200]}")
        for k in sorted(erros_antes - erros):
            if snap.get(k, {}).get("status") in ("idle", "working"):
                n += self.enfileirar(f"agente_ok:{k}:{agora:%Y%m%d%H}", f"✅ Agente {k} recuperado: voltou a concluir as análises.")
        self._put("erros_agentes", sorted(erros))
        # 5) drawdown e parada da carteira
        w = self.svc.wallet()
        for limiar in (3, 5, 8):
            if (w["drawdown_pct"] or 0) >= limiar:
                n += self.enfileirar(f"drawdown:{limiar}:{agora:%Y%m%d}", f"📉 Drawdown da carteira simulada em {_pct(w['drawdown_pct'])} "
                                     f"(aviso de {limiar}%; limite oficial {self.svc.limits.max_drawdown_pct}%).")
        if w["halted"]:
            n += self.enfileirar(f"parada:{agora:%Y%m%d}", "⛔ Carteira simulada PARADA pelo motor de risco.")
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
            except Exception as exc:  # noqa: BLE001
                n += self.enfileirar(f"testnet_erro:{agora:%Y%m%d%H}", f"🔌 Binance Testnet indisponível: {type(exc).__name__}")
        # 7) consumo da IA: 50%, 80% e 100% do teto diário (uma vez por dia cada)
        g = self.svc.gateway
        teto, gasto = g.cost_ceiling or 0, float(g.usage(agora).get("cost_usd") or 0)
        for frac in (0.5, 0.8, 1.0):
            if teto and gasto >= frac * teto:
                n += self.enfileirar(f"ia:{agora:%Y%m%d}:{int(frac * 100)}", f"🤖 IA: US$ {_num(gasto, 4)} hoje = "
                                     f"{int(frac * 100)}% do teto diário (US$ {_num(teto)}). Acima do teto, nada é chamado.")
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
                falhas = 0
            except TelegramErro as exc:
                falhas += 1
                log.warning("telegram: %s; nova tentativa em %s s", exc, min(300, 5 * 2 ** falhas))
                time.sleep(min(300, 5 * 2 ** falhas))
            except Exception as exc:  # noqa: BLE001 — o serviço não cai por uma consulta ruim
                falhas += 1
                log.exception("telegram: erro inesperado (%s)", type(exc).__name__)
                time.sleep(min(300, 5 * 2 ** falhas))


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
