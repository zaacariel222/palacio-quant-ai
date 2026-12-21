"""Execução por conta na Binance Spot TESTNET (Fase 10). Somente capital de teste; dinheiro real bloqueado.

Cada conta tem:
  - arquivo SQLite próprio (`<contas>/testnet/<sha256(user_id)[:32]>.db`), credencial cifrada com dado associado à conta;
  - carteira GERIDA pelo Palácio: um capital de teste alocado (ex.: 1000 USDT) dentro do saldo da Testnet. Posições,
    caixa, perda diária e drawdown são medidos sobre ela; o resto do saldo de teste não é tocado;
  - motor de risco próprio com os limites oficiais ou limites individuais IGUAIS OU MAIS RESTRITOS (nunca mais frouxos);
  - trava contra duplicidade: newClientOrderId determinístico por (conta, decisão) + registro "enviando" gravado ANTES do
    envio; resultado incerto (rede, 5xx) é consultado na corretora e, até resolver, a conta não envia nada novo;
  - reconciliação local × corretora; divergência para a conta;
  - parada de emergência por conta (cancela ordens abertas; com liquidação, vende as posições geridas).
A decisão vem do conselho (mesma reunião para todos); o motor de risco de cada conta decide de novo.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from dataclasses import asdict
from datetime import datetime, timedelta
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from typing import Callable, Mapping

from pydantic import Field

from palacio.contas import chave
from palacio.exchange.cofre import Cofre, CofreIndisponivel, mascarar
from palacio.exchange.testnet import TESTNET_URL, TestnetClient, TestnetError, http
from palacio.risk.engine import Portfolio, RiskEngine
from palacio.risk.limits import RiskLimits
from palacio.schemas import Action, Decision, Evidence, Frozen, Kind, Quote, utcnow
from palacio.simulation.broker import _load_portfolio
from palacio.store import Store

_ULTIMO_INSTANTE: list = [None]
_TRAVA_INSTANTE = threading.Lock()


def _desempate(db) -> str:
    """D-9 (reforço na consulta): critério de desempate para `ORDER BY criada_em DESC`, além do instante único por processo. Vários
    processos no mesmo banco ainda poderiam empatar; a ordem física de inserção resolve (rowid no SQLite, ctid no PostgreSQL)."""
    return "ctid" if getattr(db, "postgres", False) else "rowid"


def _instante_unico() -> str:
    """D-9: criada_em estritamente crescente neste processo. Relógios de baixa resolução devolviam o mesmo instante para duas
    ordens seguidas e `ORDER BY criada_em DESC` ficava sem desempate (ordem indefinida). Não repete nem mascara: ordena."""
    with _TRAVA_INSTANTE:
        agora = utcnow()
        ultimo = _ULTIMO_INSTANTE[0]
        # só desempata quando o relógio não avançou (ou voltou poucos µs); um salto grande (relógio congelado/alterado) não vaza para o futuro
        if ultimo is not None and agora <= ultimo and (ultimo - agora) < timedelta(seconds=1):
            agora = ultimo + timedelta(microseconds=1)
        _ULTIMO_INSTANTE[0] = agora
        return agora.isoformat()

log = logging.getLogger(__name__)
ZERO = Decimal(0)
from palacio import custos  # noqa: E402
# Fase 24-J: a projeção do risco usa taxa + deslizamento, como a corretora simulada (antes só a taxa).
TAXA_PCT = custos.TAXA_PCT + custos.DERRAPAGEM_PCT
PREFIXO = "pq"                      # identifica as ordens do Palácio na corretora
FINAIS = {"FILLED", "CANCELED", "REJECTED", "EXPIRED", "EXPIRED_IN_MATCH"}
PENDENTES = ("enviando", "incerta", "aberta")
SEM_CONCLUIR = ("liberada", "rejeitada", "cancelada", "expirada", "parcial")  # encerrada sem vender tudo
SAIDAS_DE_PROTECAO = ("stop_loss", "take_profit", "liquidacao")
REPETIR_APOS_S = 60  # passado o recvWindow, a tentativa anterior não pode mais executar
REPETIR_MAX_S = 120  # teto curto: é o tempo que uma posição pode ficar sem proteção
SEM_COTACAO = "sem cotação na Testnet: stop-loss e alvo não estão sendo avaliados"
DESCONHECIDA = "ordem com resultado desconhecido: nada é reenviado até conciliar"
SEM_RESULTADO = "ordem enviada há mais de 5 min sem resultado; confira na corretora"
ESCALADA_MIN = (120, 30, 5)  # minutos sem resultado em que o aviso é renovado
SEM_DONO = "há na corretora uma ordem antiga do Palácio sem dono conhecido: conferir e conciliar"
SEM_HISTORICO = "não deu para conferir na corretora o histórico deste ativo"
INCONSISTENTE = "a posição não é explicada pelas execuções registradas: conciliar antes de vender"
ORIGENS_TESTE = {"teste_controlado"}
RECUPERACAO = "backup restaurado: sem autorização de negociar até conferir e concluir a recuperação"
MARCADOR = "RESTAURADO"  # arquivo na pasta das contas, fora dos bancos, escrito por quem restaura
ENTREGUE = ("posição entregue ao operador sem reenviar: o sistema não a vende mais; confira e trate na corretora")

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS tn_ordens(client_id TEXT PRIMARY KEY, decision_id TEXT, dedupe TEXT, origem TEXT, "
    "symbol TEXT, side TEXT, quantity TEXT, status TEXT, exchange_status TEXT, order_id BIGINT, executed_qty TEXT, "
    "quote_qty TEXT, motivo TEXT, criada_em TEXT, atualizada_em TEXT, aplicada BIGINT DEFAULT 0)",
    # o número do negócio na Binance é único por ATIVO, não no total
    "CREATE TABLE IF NOT EXISTS tn_execucoes(trade_id BIGINT, client_id TEXT, symbol TEXT, side TEXT, "
    "price TEXT, qty TEXT, quote_qty TEXT, commission TEXT, commission_asset TEXT, at TEXT, "
    "PRIMARY KEY(symbol, trade_id, client_id))",
)

# Campo -> sentido do "mais restritivo". "max": valor menor ou igual ao oficial; "min": maior ou igual.
SENTIDO = {"max_position_pct": "max", "max_total_exposure_pct": "max", "max_open_positions": "max",
           "max_daily_loss_pct": "max", "max_drawdown_pct": "max", "max_consecutive_losses": "max",
           "max_volatility_pct": "max", "max_price_deviation_pct": "max", "stop_loss_pct": "max",
           "cooldown_minutes": "min", "min_seconds_between_buys": "min"}


class LimitesConta(Frozen):
    """Limites individuais. Tudo opcional: o que faltar vale o oficial."""
    capital_usdt: Decimal | None = Field(default=None, gt=0, le=100_000)
    max_ordem_usdt: Decimal | None = Field(default=None, gt=0, le=100_000)
    allowed_symbols: frozenset[str] | None = None
    max_position_pct: Decimal | None = Field(default=None, gt=0)
    max_total_exposure_pct: Decimal | None = Field(default=None, gt=0)
    max_open_positions: int | None = Field(default=None, gt=0)
    max_daily_loss_pct: Decimal | None = Field(default=None, gt=0)
    max_drawdown_pct: Decimal | None = Field(default=None, gt=0)
    max_consecutive_losses: int | None = Field(default=None, gt=0)
    max_volatility_pct: Decimal | None = Field(default=None, gt=0)
    max_price_deviation_pct: Decimal | None = Field(default=None, ge=0)
    stop_loss_pct: Decimal | None = Field(default=None, gt=0)
    cooldown_minutes: int | None = Field(default=None, ge=0)
    min_seconds_between_buys: int | None = Field(default=None, ge=0)


PADRAO = {"capital_usdt": Decimal("1000"), "max_ordem_usdt": Decimal("100")}


def mais_frouxos(oficiais: RiskLimits, novos: LimitesConta) -> list[str]:
    """Campos que afrouxariam o limite oficial (proibido)."""
    erros = []
    for campo, sentido in SENTIDO.items():
        valor = getattr(novos, campo)
        if valor is None:
            continue
        oficial = getattr(oficiais, campo)
        if (sentido == "max" and valor > oficial) or (sentido == "min" and valor < oficial):
            erros.append(f"{campo}: {valor} é menos restritivo que o oficial ({oficial})")
    if novos.allowed_symbols is not None and not (novos.allowed_symbols and novos.allowed_symbols <= oficiais.allowed_symbols):
        erros.append("allowed_symbols: só ativos da lista oficial " + ", ".join(sorted(oficiais.allowed_symbols)))
    return erros


def efetivos(oficiais: RiskLimits, individuais: LimitesConta) -> RiskLimits:
    campos = {k: v for k, v in individuais.model_dump().items()
              if v is not None and k in RiskLimits.model_fields}
    return oficiais.model_copy(update=campos)


def client_id(conta: str, dedupe: str) -> str:
    """Determinístico: a mesma decisão na mesma conta sempre gera o mesmo id (Binance aceita até 36 caracteres).
    Leva a marca da conta: com a mesma chave em duas contas, uma não pode adotar a ordem da outra."""
    return f"{PREFIXO}{_marca(conta)}-{hashlib.sha256(f'{conta}|{dedupe}'.encode()).hexdigest()[:27]}"


def _marca(conta: str) -> str:
    return hashlib.sha256(conta.encode()).hexdigest()[:6]


def _id_antigo(conta: str, dedupe: str) -> str:
    """Formato anterior, sem marca: ainda vale para reconhecer decisão já enviada."""
    return PREFIXO + hashlib.sha256(f"{conta}|{dedupe}".encode()).hexdigest()[:32]


def _texto(d: Decimal) -> str:
    return format(d.normalize(), "f") if d else "0"


def _passo(qty: Decimal, step: Decimal) -> Decimal:
    return (qty / step).to_integral_value(rounding=ROUND_DOWN) * step if step > 0 else qty


class ContaTestnet:
    # Liberar reenvio e manter sob venda uma posição incerta podem vender duas vezes: desligado. Só os testes que
    # reproduzem o comportamento anterior ligam isto; não há variável de ambiente, rota nem comando para ligar.
    liberacao_manual = False

    def __init__(self, path: Path, conta: str, oficiais: RiskLimits, cofre: Cofre | None,
                 transport, clock=None, parada_global: Callable[[], bool] = lambda: False):
        self.parada_global = parada_global  # parada do SISTEMA: vale para todo chamador, não só o trabalhador
        self.conta, self.oficiais, self.cofre, self._transport = conta, oficiais, cofre, transport
        self.store = Store(path)
        self._marcador = Path(path).parent / MARCADOR
        self.store.db.migrate(SCHEMA)
        self._migrar_execucoes()
        self.lock = threading.RLock()
        self._clock = clock
        self._regras: dict[str, dict] = {}

    def _migrar_execucoes(self) -> None:
        """Bancos anteriores tinham o número do negócio como chave única: dois ativos podiam colidir."""
        with self.store.db.transaction():
            chave = [r[1] for r in self.store.db.execute("PRAGMA table_info(tn_execucoes)") if r[5]]
            if sorted(chave) != ["client_id", "symbol", "trade_id"]:
                self.store.db.execute("ALTER TABLE tn_execucoes RENAME TO tn_execucoes_antiga")
                self.store.db.execute(SCHEMA[1])
                self.store.db.execute("INSERT INTO tn_execucoes SELECT * FROM tn_execucoes_antiga")
                self.store.db.execute("DROP TABLE tn_execucoes_antiga")
            self.store.db.execute("CREATE INDEX IF NOT EXISTS tn_execucoes_ordem ON tn_execucoes(client_id)")

    # ---- estado ----
    @property
    def conectada(self) -> bool:
        return bool(self.store.get("credencial"))

    @property
    def parada(self) -> bool:
        return bool(self.store.get("halt", False))

    @property
    def automatico(self) -> bool:
        return bool(self.store.get("automatico", False))

    def individuais(self) -> LimitesConta:
        return LimitesConta.model_validate(self.store.get("limites", {}))

    def limites(self) -> RiskLimits:
        return efetivos(self.oficiais, self.individuais())

    def capital(self) -> Decimal:
        return self.individuais().capital_usdt or PADRAO["capital_usdt"]

    def max_ordem(self) -> Decimal:
        return self.individuais().max_ordem_usdt or PADRAO["max_ordem_usdt"]

    def carteira(self) -> Portfolio:
        saved = self.store.get("carteira")
        if saved is None:
            c = self.capital()
            return Portfolio(cash=c, peak_equity=c, day_start_equity=c)
        return _load_portfolio(saved)

    def _salvar(self, p: Portfolio) -> None:
        self.store.put("carteira", asdict(p))

    def registrar(self, evento: str, dados: dict) -> None:
        """Histórico encadeado (trilha de auditoria da própria conta)."""
        self.store.log(evento, {"at": utcnow().isoformat(), **dados})

    @property
    def em_recuperacao(self) -> str | None:
        """Marca da restauração ainda não concluída por uma pessoa, ou None."""
        try:
            marca = self._marcador.read_text("utf-8").strip() or "restaurado"
        except FileNotFoundError:
            return None
        return None if self.store.get("recuperado") == marca else marca

    def parar(self, motivo: str, por: str = "sistema") -> None:
        with self.store.db.transaction():
            self.store.put("halt", True)
            self.store.put("halt_motivo", motivo)
            self.store.put("parada_seq", self.store.get("parada_seq", 0) + 1)
            self.registrar("testnet_parada", {"motivo": motivo, "por": por})

    # ---- cliente ----
    def _ativos(self) -> list[str]:
        return sorted(self.limites().allowed_symbols | set(self.carteira().positions))

    def cliente(self) -> TestnetClient:
        if self.cofre is None:
            raise CofreIndisponivel("cofre indisponível")
        blob = self.store.get("credencial")
        if not blob:
            raise TestnetError(401, None, "conta não conectada à Testnet")
        cred = self.cofre.decifrar(self.conta, blob)
        kw = {"clock": self._clock} if self._clock else {}
        return TestnetClient(cred["api_key"], cred["api_secret"], transport=self._transport, **kw)

    def regras(self, symbol: str, cliente: TestnetClient | None = None) -> dict:
        if symbol not in self._regras:
            cached = self.store.get(f"regras:{symbol}")
            self._regras[symbol] = cached or (cliente or self.cliente()).regras(symbol)
            self.store.put(f"regras:{symbol}", self._regras[symbol])
        return self._regras[symbol]

    # ---- conexão ----
    def conectar(self, api_key: str, api_secret: str, por: str) -> dict:
        if self.cofre is None:
            raise CofreIndisponivel("cofre indisponível")
        api_key, api_secret = api_key.strip(), api_secret.strip()
        if not (16 <= len(api_key) <= 128 and 16 <= len(api_secret) <= 128) or not (api_key + api_secret).isalnum():
            raise ValueError("formato de chave inválido (use a chave HMAC gerada em testnet.binance.vision)")
        kw = {"clock": self._clock} if self._clock else {}
        client = TestnetClient(api_key, api_secret, transport=self._transport, **kw)
        client.sincronizar_relogio()
        info = client.conta()  # valida: chave errada ou de outra corretora falha aqui (só a Testnet é contatada)
        if not info.get("canTrade"):
            raise ValueError("a chave não permite negociar no Spot de teste")
        if self.carteira().positions or self._pendentes() or self.a_conciliar():
            self._mesma_conta(client)
        detalhes = {"chave_mascarada": mascarar(api_key), "conectada_em": utcnow().isoformat(),
                    "tipo_conta": info.get("accountType"), "permissoes": info.get("permissions", []),
                    "saque_reportado_pela_corretora": info.get("canWithdraw"),
                    "ambiente": TESTNET_URL}
        marcos = {}
        for symbol in sorted(self.oficiais.allowed_symbols):
            try:
                marcos[symbol] = max((int(t["id"]) for t in client.negocios(symbol, None)), default=0)
            except TestnetError:
                pass  # sem marco agora: fica para a primeira conferência
        with self.store.db.transaction():
            self.store.put("credencial", self.cofre.cifrar(self.conta, {"api_key": api_key, "api_secret": api_secret}))
            self.store.put("credencial_info", detalhes)
            if info.get("uid") and not (self.em_recuperacao and self.store.get("uid_corretora")):
                self.store.put("uid_corretora", info["uid"])
            for symbol, ultimo in marcos.items():
                if ultimo < max(self._ultimo_local(symbol), self.store.get(f"marco_{symbol}") or 0):  # a numeração recuou: a Testnet foi zerada
                    self._nova_numeracao(symbol, ultimo)
                elif self.store.get(f"marco_{symbol}") is None:  # nunca avança: esconderia ordens de uma cópia antiga
                    self.store.put(f"marco_{symbol}", ultimo)
            self.registrar("testnet_conectada", {"por": por, "chave_mascarada": detalhes["chave_mascarada"]})
        return detalhes

    def _mesma_conta(self, client: TestnetClient) -> None:
        """Com posição ou ordem em aberto, uma chave nova só entra se enxergar uma ordem que já conhecemos: a chave de
        outra conta responderia "não existe" para uma venda que foi feita."""
        row = self.store.db.execute("SELECT client_id, symbol, order_id FROM tn_ordens WHERE order_id IS NOT NULL "
                                    f"ORDER BY criada_em DESC, {_desempate(self.store.db)} DESC LIMIT 1")
        try:
            cid, symbol, order_id = row[0]
            mesma = client.ordem_por_id(symbol, order_id).get("clientOrderId") == cid
        except (IndexError, TestnetError):
            mesma = False
        if not mesma:
            raise ValueError("há posição ou ordem em aberto e esta chave não mostra as ordens anteriores desta conta")

    def desconectar(self, por: str) -> None:
        if self.carteira().positions:
            raise ValueError("há posições geridas abertas: encerre-as (parada com liquidação) antes de desconectar")
        if self._pendentes() or self.a_conciliar():
            raise ValueError("há ordem sem resultado: concilie antes de desconectar")
        with self.store.db.transaction():
            self.store.put("credencial", None)
            self.store.put("automatico", False)
            self.registrar("testnet_desconectada", {"por": por})

    def definir_limites(self, novos: LimitesConta, por: str) -> RiskLimits:
        erros = mais_frouxos(self.oficiais, novos)
        if erros:
            raise ValueError("; ".join(erros))
        atuais = self.individuais().model_dump(exclude_none=True)
        mescla = LimitesConta.model_validate({**atuais, **novos.model_dump(exclude_none=True)})
        if novos.capital_usdt is not None and novos.capital_usdt != self.capital():
            if self.carteira().positions or self._pendentes():
                raise ValueError("o capital alocado só muda sem posições nem ordens pendentes")
        with self.store.db.transaction():
            self.store.put("limites", mescla.model_dump(mode="json", exclude_none=True))
            if novos.capital_usdt is not None and self.store.get("carteira") is not None:
                p = self._recalcular(mescla.capital_usdt)
                p.peak_equity = p.day_start_equity = p.cash
                self._salvar(p)
            self.registrar("testnet_limites", {"por": por, "limites": mescla.model_dump(mode="json", exclude_none=True)})
        return self.limites()

    def definir_automatico(self, ativo: bool, por: str) -> None:
        if ativo and not self.conectada:
            raise ValueError("conecte a Testnet antes de ativar a execução automática")
        with self.store.db.transaction():
            self.store.put("automatico", bool(ativo))
            self.registrar("testnet_automatico", {"ativo": bool(ativo), "por": por})

    # ---- ordens ----
    def _pendentes(self) -> list[dict]:
        return self.ordens(status=PENDENTES)

    def ordens(self, limit: int = 200, status: tuple[str, ...] | None = None) -> list[dict]:
        nomes = ("client_id", "decision_id", "origem", "symbol", "side", "quantity", "status", "exchange_status",
                 "order_id", "executed_qty", "quote_qty", "motivo", "criada_em", "atualizada_em")
        sql = f"SELECT {','.join(nomes)} FROM tn_ordens"
        params: tuple = ()
        if status:
            sql += f" WHERE status IN ({','.join('?' * len(status))})"
            params = status
        rows = self.store.db.execute(sql + f" ORDER BY criada_em DESC, {_desempate(self.store.db)} DESC LIMIT ?", (*params, limit))
        return [dict(zip(nomes, r)) for r in rows]

    def execucoes(self, limit: int = 500) -> list[dict]:
        nomes = ("trade_id", "client_id", "symbol", "side", "price", "qty", "quote_qty", "commission",
                 "commission_asset", "at")
        rows = self.store.db.execute(f"SELECT {','.join(nomes)} FROM tn_execucoes ORDER BY at DESC LIMIT ?", (limit,))
        return [dict(zip(nomes, r)) for r in rows]

    def _decidir(self, d: Decision, origem: str, resultado: str, motivos, **extra) -> dict:
        out = {"decision_id": d.id, "origem": origem, "acao": str(d.action), "symbol": d.symbol,
               "quantidade": None if d.quantity is None else str(d.quantity), "resultado": resultado,
               "motivos": list(motivos), "teste_controlado": origem in ORIGENS_TESTE, **extra}
        if origem in SAIDAS_DE_PROTECAO and resultado in ("recusada", "rejeitada_pela_corretora", "incerta") and motivos:
            repetida = (self.store.get("protecao_falhando") or {}).get(d.symbol) == motivos[0]
            # ordem desconhecida: o aviso já foi dado (e escalonado) por _bloqueada
            if motivos[0] != DESCONHECIDA:
                self._alertar(d.symbol, motivos[0])
            if repetida and resultado == "recusada":
                return out
        self.registrar("testnet_decisao", out)
        return out

    def executar(self, decision: Decision, quote: Quote, now: datetime, origem: str = "conselho",
                 escala: Decimal | None = None, parado=lambda: False) -> dict:
        """decisão → ajuste à carteira da conta → regras da corretora → motor de risco → registro → envio."""
        with self.lock:
            if not self.conectada:
                return self._decidir(decision, origem, "ignorada", ["conta não conectada"])
            if decision.action not in (Action.BUY, Action.SELL, Action.CLOSE):
                return self._decidir(decision, origem, "ignorada", [f"{decision.action} não gera ordem"])
            comprando = decision.action is Action.BUY
            if self.em_recuperacao:  # nem compra nem venda, venha de onde vier
                if origem in SAIDAS_DE_PROTECAO:  # o trabalhador repete a cada ciclo: não enche o histórico
                    return {"origem": origem, "symbol": decision.symbol, "resultado": "aguardando",
                            "motivos": [RECUPERACAO]}
                return self._decidir(decision, origem, "recusada", [RECUPERACAO])
            alvos = {p["symbol"] for p in self.a_conciliar()} if comprando else {decision.symbol}
            if any([self._bloqueada(s) for s in sorted(alvos)]):
                # venda: só o mesmo ativo (stop, alvo, liquidação, CLOSE). Compra: qualquer ativo, porque não se
                # sabe quanto já foi gasto. Reenviar ou comprar de novo poderia executar duas vezes.
                return self._decidir(decision, origem, "recusada", [DESCONHECIDA])
            if not self._recuperar(decision.symbol):
                return self._decidir(decision, origem, "recusada", [SEM_HISTORICO])
            if not comprando:
                try:
                    explicada = self._explicada(decision.symbol)
                except (TestnetError, CofreIndisponivel) as exc:  # recalcular consulta as regras do ativo
                    return self._decidir(decision, origem, "recusada", [f"corretora indisponível: {exc}"])
                if not explicada:
                    return self._decidir(decision, origem, "recusada", [INCONSISTENTE])
            dedupe = decision.dedupe_key or decision.id
            cid = client_id(self.conta, dedupe)
            if origem in SAIDAS_DE_PROTECAO:
                cid = self._nova_tentativa(dedupe, cid, origem)
                # já há uma tentativa em curso ou na espera: não é uma decisão nova (encheria o histórico)
                if cid is None or self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (cid,)):
                    return {"origem": origem, "symbol": decision.symbol, "resultado": "aguardando", "motivos": []}
            # saída de proteção já percorreu os dois formatos em `_nova_tentativa`
            antigo = cid if origem in SAIDAS_DE_PROTECAO else _id_antigo(self.conta, dedupe)
            if self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id IN (?,?)", (cid, antigo)):
                return self._decidir(decision, origem, "recusada", ["ordem duplicada"], client_id=cid)
            # pendência de outro ativo não impede vender este; compra espera por qualquer uma
            if any(comprando or o["symbol"] == decision.symbol for o in self._pendentes()):
                return self._decidir(decision, origem, "recusada",
                                     ["há ordem com resultado pendente de reconciliação"], client_id=cid)
            p, symbol = self.carteira(), decision.symbol
            if comprando and self.parada_global():
                return self._decidir(decision, origem, "recusada", ["parada de emergência do sistema"], client_id=cid)
            if comprando and self.parada:
                return self._decidir(decision, origem, "recusada",
                                     [f"conta parada: {self.store.get('halt_motivo', '')}"], client_id=cid)
            try:
                client = self.cliente()
                regras = self.regras(symbol, client)
            except (TestnetError, CofreIndisponivel) as exc:
                return self._decidir(decision, origem, "recusada", [f"corretora indisponível: {exc}"])
            try:  # antes de qualquer envio: a corretora já tem uma ordem com este identificador?
                chave_n = self._chave_tentativa if origem in SAIDAS_DE_PROTECAO else dedupe
                for existente in (cid, _id_antigo(self.conta, chave_n)):
                    try:  # defesa extra: se só a consulta falhar, vale o histórico já conferido (o stop não para)
                        ordem = self._consultar(client, symbol, existente)
                    except TestnetError:
                        ordem = None
                    if ordem is not None:
                        self._adotar(client, symbol, existente, ordem)
                        return self._decidir(decision, origem, "recusada",
                                             ["a corretora já tem esta ordem: nada foi enviado"], client_id=existente)
            except (TestnetError, CofreIndisponivel) as exc:
                return self._decidir(decision, origem, "recusada", [f"corretora indisponível: {exc}"])
            step, preco = Decimal(regras["step"]), quote.price
            quotes = {symbol: quote}
            if comprando:
                if symbol in p.positions:
                    return self._decidir(decision, origem, "recusada", ["já existe posição neste ativo"])
                try:  # para comprar, o risco avalia o patrimônio inteiro: cotação de cada posição na própria Testnet
                    for s in p.positions:
                        quotes[s] = Quote(symbol=s, price=Decimal(client.preco(s)), observed_at=utcnow(),
                                          source="binance spot testnet")
                except TestnetError as exc:
                    return self._decidir(decision, origem, "recusada", [f"sem cotação na Testnet: {exc.message}"])
                qty = decision.quantity * (escala if escala is not None else Decimal(1))
                # dimensionamento (o motor de risco confere depois): nunca acima do valor máximo por ordem nem do
                # limite por ativo já descontada a taxa, para a ordem não nascer recusada por arredondamento
                equity = p.cash + sum(q * quotes[s].price for s, q in p.positions.items())
                teto = self.limites().max_position_pct / 100 * equity / (1 + TAXA_PCT / 100) * Decimal("0.999")
                qty = min(qty, self.max_ordem() / preco, teto / preco)
            else:
                held = p.positions.get(symbol, ZERO)
                if not held:
                    return self._decidir(decision, origem, "ignorada", ["a conta não tem posição neste ativo"])
                qty = held if decision.action is Action.CLOSE else min(held, decision.quantity)
            qty = _passo(qty, step)
            motivos = []
            if qty < Decimal(regras["min_qty"]) or qty <= 0:
                motivos.append("quantidade abaixo do mínimo da corretora")
            elif qty * preco < Decimal(regras["min_notional"]):
                motivos.append(f"valor abaixo do mínimo da corretora ({regras['min_notional']} {regras['quote']})")
            if motivos:
                return self._decidir(decision, origem, "recusada", motivos)
            ajustada = decision.model_copy(update={"quantity": qty})
            limites = self.limites()
            if not comprando:  # tirar o ativo da lista impede comprar, nunca desfaz a proteção do que já se tem
                limites = limites.model_copy(update={"allowed_symbols": limites.allowed_symbols | {symbol}})
            engine = RiskEngine(limites)
            if self.parada:
                engine.halt()
            avaliada = (p.cash, dict(p.positions), dict(p.last_buy_at))
            resultado = engine.check(ajustada, p, quotes, now, TAXA_PCT)
            if not resultado.approved:
                return self._decidir(ajustada, origem, "recusada", resultado.reasons)
            if comprando:  # o saldo de teste real precisa cobrir a ordem (verificação na própria corretora)
                try:
                    livres = {b["asset"]: Decimal(b["free"]) for b in client.conta()["balances"]}
                except TestnetError as exc:
                    return self._decidir(ajustada, origem, "recusada", [f"saldo indisponível: {exc.message}"])
                if livres.get(regras["quote"], ZERO) < qty * preco * (1 + TAXA_PCT / 100):
                    return self._decidir(ajustada, origem, "recusada", ["saldo de teste insuficiente na corretora"])
            # relido agora: a parada (da conta ou do sistema) pode ter chegado durante as consultas à corretora
            if comprando and (self.parada or parado() or self.parada_global()):
                return self._decidir(ajustada, origem, "recusada", ["parada de emergência"], client_id=cid)
            side = "BUY" if comprando else "SELL"
            agora = _instante_unico()
            saldo = self._saldo(client, symbol)
            with self.store.db.transaction():  # trava local gravada ANTES do envio
                # relido com o banco travado para escrita: outro processo pode ter agido enquanto consultávamos
                p = self.carteira()
                ocupado = (self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (cid,))
                           or any(comprando or o["symbol"] == symbol
                                  for o in self._pendentes() + self.a_conciliar())
                           or (symbol in p.positions if comprando else p.positions.get(symbol, ZERO) < qty)
                           # o motor de risco avaliou outra carteira: a decisão não vale mais
                           or (comprando and (p.cash, dict(p.positions), dict(p.last_buy_at)) != avaliada)
                           or (comprando and (self.parada or parado() or self.parada_global())))
                if ocupado:
                    return self._decidir(ajustada, origem, "recusada", ["parada acionada ou outro processo já agiu nesta posição"])
                if saldo is not None:
                    self.store.put(f"saldo_antes_{cid}", saldo)
                self.store.db.execute(
                    "INSERT INTO tn_ordens(client_id,decision_id,dedupe,origem,symbol,side,quantity,status,criada_em,"
                    "atualizada_em) VALUES (?,?,?,?,?,?,?,'enviando',?,?)",
                    (cid, decision.id, dedupe, origem, symbol, side, _texto(qty), agora, agora))
                if comprando:
                    p.last_buy_at[symbol] = now
                    self._salvar(p)
            try:
                resposta = client.enviar_mercado(symbol, side, _texto(qty), cid)
            except TestnetError as exc:
                if exc.incerto:
                    self._atualizar(cid, "incerta", de=("enviando",), motivo=exc.message)
                    # consulta a corretora. "Não existe" só vira definitivo depois de 60 s: passado o recvWindow
                    # (5 s) a Binance recusa a ordem atrasada, então ela não pode mais executar.
                    self._resolver(client, cid, symbol, idade_min=60)
                    return self._decidir(ajustada, origem, "incerta", [exc.message], client_id=cid,
                                         status=self._status(cid))
                self._atualizar(cid, "rejeitada", de=("enviando",), motivo=f"{exc.code}: {exc.message}")
                return self._decidir(ajustada, origem, "rejeitada_pela_corretora", [exc.message], client_id=cid)
            trades = [{"id": f["tradeId"], "price": f["price"], "qty": f["qty"], "commission": f["commission"],
                       "commissionAsset": f["commissionAsset"]} for f in resposta.get("fills", [])]
            if self._completos(resposta, trades):
                self._registrar(cid, resposta, trades)
            else:  # executada sem o detalhe dos negócios: só se aplica depois de ler tudo na corretora
                self._atualizar(cid, "incerta", de=("enviando",), motivo="resposta sem os negócios executados")
                self._resolver(client, cid, symbol, idade_min=60)
            return self._decidir(ajustada, origem, "enviada", [], client_id=cid, status=self._status(cid),
                                 order_id=resposta.get("orderId"), executada=resposta.get("executedQty"))

    def _nova_tentativa(self, dedupe: str, cid: str, origem: str) -> str | None:
        """Identificador para (re)enviar uma saída de proteção, ou None enquanto não for hora. Só se reenvia o que a
        corretora comprovadamente não executou por inteiro (recusa, cancelamento, execução parcial) ou o que um
        operador liberou. Recusa repetida espaça as tentativas (até 2 min); resto parcial e liberação saem já; pedido
        de liquidação posterior à última tentativa não espera."""
        n, recusas, ultima, status = 0, 0, None, None
        chave_n = self._chave_tentativa = dedupe
        while True:  # cada tentativa pode ter sido gravada no formato atual ou no anterior à atualização
            row = self.store.db.execute("SELECT status, criada_em, client_id FROM tn_ordens WHERE client_id IN (?,?) "
                                        f"ORDER BY criada_em DESC, {_desempate(self.store.db)} DESC LIMIT 1", (cid, _id_antigo(self.conta, chave_n)))
            if not row:
                break
            status, ultima, gravado = row[0]
            if status not in SEM_CONCLUIR:
                return gravado
            recusas = recusas + 1 if status == "rejeitada" else 0
            n += 1
            chave_n = self._chave_tentativa = f"{dedupe}#{n}"
            cid = client_id(self.conta, chave_n)
        if not n:
            return cid
        espera = (0 if status in ("parcial", "liberada") else REPETIR_APOS_S if not recusas
                  else min(REPETIR_APOS_S * 2 ** min(recusas - 1, 8), REPETIR_MAX_S))
        if origem == "liquidacao" and ultima <= (self.store.get("liquidar_desde") or ""):
            espera = 0
        if (utcnow() - datetime.fromisoformat(ultima)).total_seconds() < espera:
            return None
        return cid

    # ---- vendas com resultado desconhecido ----
    def a_conciliar(self, symbol: str | None = None) -> list[dict]:
        """Ordens cujo envio não teve resposta e que a corretora não mostrou: podem ou não ter sido executadas."""
        linhas = self.store.db.execute(
            "SELECT client_id, symbol, criada_em, side FROM tn_ordens WHERE status='nao_enviada'")
        return [{"client_id": c, "symbol": s, "criada_em": e, "side": d} for c, s, e, d in linhas
                if symbol in (None, s)]

    def _bloqueada(self, symbol: str, ja: bool = False) -> bool:
        """True se há venda desconhecida neste ativo. No máximo uma vez por minuto, procura por ela na corretora."""
        pendentes = self.a_conciliar(symbol)
        if not pendentes:
            return False
        agora = utcnow()
        visto = self.store.get(f"procurada_{symbol}")
        if ja or not visto or (agora - datetime.fromisoformat(visto)).total_seconds() >= REPETIR_APOS_S:
            self.store.put(f"procurada_{symbol}", agora.isoformat())
            self._localizar(symbol, {p["client_id"] for p in pendentes})
            if not self.a_conciliar(symbol):
                self._limpar_alerta(symbol)
                return False
        self._alertar(symbol, self._aviso(symbol))
        return True

    def _aviso(self, symbol: str) -> str:
        desde = min(datetime.fromisoformat(p["criada_em"]) for p in self.a_conciliar(symbol))
        minutos = (utcnow() - desde).total_seconds() / 60
        for limite in ESCALADA_MIN:
            if minutos >= limite:
                return f"{DESCONHECIDA} (há mais de {limite} min)"
        return DESCONHECIDA

    @staticmethod
    def _completos(ordem: dict, trades: list[dict]) -> bool:
        return sum(Decimal(str(t["qty"])) for t in trades) >= Decimal(ordem.get("executedQty") or "0")

    def _localizar(self, symbol: str, antigas: set[str]) -> bool:
        """Procura a ordem pelo identificador e, se a consulta não a mostrar, pelos negócios da conta (a ordem é
        reconhecida pelo nosso identificador; venda manual não conta). O que for achado é registrado."""
        try:
            client = self.cliente()
            for antiga in antigas:
                self._resolver(client, antiga, symbol)
            if not any(p["client_id"] in antigas for p in self.a_conciliar(symbol)):
                return True
            negocios = client.negocios(symbol, None)
            for order_id, ordem in self._nao_registradas(client, symbol, negocios):
                if ordem.get("clientOrderId") in antigas:
                    dela = [t for t in negocios if t["orderId"] == order_id]
                    if not self._completos(ordem, dela):
                        return False
                    self._registrar(ordem["clientOrderId"], ordem, dela)
            return True
        except (TestnetError, CofreIndisponivel):
            return False

    def _nao_registradas(self, client: TestnetClient, symbol: str, negocios: list[dict]):
        """(orderId, ordem) dos negócios que o banco não conhece. Ordem que não é do Palácio fica anotada e não é
        consultada de novo."""
        conhecidas = {str(r[0]) for r in self.store.db.execute(
            "SELECT order_id FROM tn_ordens WHERE order_id IS NOT NULL")}
        alheias = set(self.store.get(f"alheias_{symbol}") or [])
        for order_id in sorted({t["orderId"] for t in negocios} - alheias):
            if str(order_id) in conhecidas:
                continue
            ordem = client.ordem_por_id(symbol, order_id)
            if not ordem.get("clientOrderId", "").startswith(PREFIXO):
                alheias.add(order_id)
                self.store.put(f"alheias_{symbol}", sorted(alheias))
                continue
            yield order_id, ordem

    def _explicada(self, symbol: str) -> bool:
        """A posição gravada tem de ser exatamente o que as execuções gravadas produzem. Se não for (cópia parcial,
        linhas perdidas), não se vende: a quantidade pode já ter saído. Saída humana: `conciliar_posicao`. Não se
        completa o histórico sozinho: fecharia a conta sem mostrar o que foi feito depois da cópia."""
        with self.store.db.transaction():
            gravada = self.carteira().positions.get(symbol, ZERO)
            if not gravada or self._recalcular().positions.get(symbol, ZERO) == gravada:
                return True
            if not self.parada:
                self.parar(f"{symbol}: {INCONSISTENTE}")
        return False

    def _importar(self, cid: str, symbol: str, ordem: dict, dela: list[dict], motivo: str) -> None:
        with self.store.db.transaction():
            if not self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (cid,)):
                agora = _instante_unico()
                self.store.db.execute(
                    "INSERT INTO tn_ordens(client_id,decision_id,dedupe,origem,symbol,side,quantity,status,"
                    "criada_em,atualizada_em) VALUES (?,'recuperada','recuperada','recuperada',?,?,?,'enviando',?,?)",
                    (cid, symbol, ordem.get("side") or ("BUY" if dela[0]["isBuyer"] else "SELL"),
                     ordem.get("executedQty"), agora, agora))
            self._registrar(cid, ordem, dela)
            self.parar(motivo)

    def _ultimo_local(self, symbol: str) -> int:
        """Maior número de negócio gravado na numeração atual (a Testnet zerada recomeça a contar)."""
        return self.store.db.execute("SELECT COALESCE(MAX(trade_id),0) FROM tn_execucoes WHERE symbol=? AND at>?",
                                     (symbol, self.store.get(f"epoca_{symbol}") or ""))[0][0]

    def _nova_numeracao(self, symbol: str, ultimo: int) -> None:
        self.store.put(f"epoca_{symbol}", utcnow().isoformat())
        self.store.put(f"marco_{symbol}", ultimo)
        self.store.put(f"alheias_{symbol}", [])
        self.store.put(f"revisar_{symbol}", None)

    def _piso(self, symbol: str) -> int:
        """Até que negócio o histórico já está visto. Nunca passa de uma ordem antiga sem dono ainda não revisada:
        importar uma ordem mais nova não pode fazê-la ser esquecida."""
        visto = max(self._ultimo_local(symbol), self.store.get(f"marco_{symbol}") or 0)
        revisar = self.store.get(f"revisar_{symbol}")
        return visto if revisar is None else min(visto, revisar)

    def _sem_dono(self, lista: list, negocios: list[dict], piso: int) -> list[dict]:
        """Ordens de formato antigo (não dizem de qual conta são) que o banco não conhece."""
        return [ordem for order_id, ordem in lista
                if "-" not in ordem["clientOrderId"]
                and not self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (ordem["clientOrderId"],))
                and any(t["orderId"] == order_id and int(t["id"]) > piso for t in negocios)]

    def _historico(self, client: TestnetClient, symbol: str, piso: int) -> list[dict]:
        """Negócios do ativo desde `piso`. A consulta simples traz só os 500 mais recentes: se cortou, pagina."""
        negocios = client.negocios(symbol, None)
        if len(negocios) < 500 or min(int(t["id"]) for t in negocios) <= piso + 1:
            return negocios
        todos, desde = {int(t["id"]): t for t in negocios}, piso + 1
        for _ in range(50):
            lote = client.negocios(symbol, None, desde)
            todos.update({int(t["id"]): t for t in lote})
            if len(lote) < 1000:
                return [todos[i] for i in sorted(todos)]
            desde = max(int(t["id"]) for t in lote) + 1
        raise TestnetError(0, None, "histórico longo demais para conferir")

    def _consultar(self, client: TestnetClient, symbol: str, cid: str) -> dict | None:
        try:
            return client.ordem(symbol, cid)
        except TestnetError as exc:
            if exc.code == -2013:
                return None
            raise

    def _adotar(self, client: TestnetClient, symbol: str, cid: str, ordem: dict) -> bool:
        """A corretora já tem uma ordem com este identificador e o banco não: registra em vez de enviar."""
        dela = client.negocios(symbol, ordem["orderId"]) if Decimal(ordem.get("executedQty") or "0") > 0 else []
        motivo = f"{symbol}: a corretora tinha uma ordem que o banco não registrava (cópia restaurada?)"
        if ordem.get("status") not in FINAIS or not self._completos(ordem, dela):
            self.parar(motivo)
            return False
        if dela or ordem.get("side"):
            self._importar(cid, symbol, ordem, dela, motivo)
        return True

    def _recuperar(self, symbol: str, revisando: bool = False) -> bool:
        """Confere o histórico da corretora ANTES de qualquer ordem. Ordem DESTA conta que o banco não registra (cópia
        restaurada) ou que foi liberada como não executada e aparece depois é registrada e a conta é parada.
        False = não deu para conferir. Limite: se a corretora ainda não mostra a ordem, nada aqui a descobre.
        `revisando`: a conciliação humana vai tratar as ordens antigas sem dono; qualquer outra falha continua False."""
        local, marco = self._ultimo_local(symbol), self.store.get(f"marco_{symbol}")
        liberadas = {r[0]: r[1] for r in self.store.db.execute(
            "SELECT client_id, dedupe FROM tn_ordens WHERE symbol=? AND status='liberada'", (symbol,))}
        entregues = {r[0] for r in self.store.db.execute(
            "SELECT client_id FROM tn_ordens WHERE symbol=? AND status='entregue'", (symbol,))}
        try:
            client = self.cliente()
            negocios = (self._historico(client, symbol, self._piso(symbol)) if marco is not None or local
                        else client.negocios(symbol, None))
            if marco is None and not local:  # conta anterior a este marco e sem histórico: o de agora é o ponto de partida
                marco = max((int(t["id"]) for t in negocios), default=0)
                self.store.put(f"marco_{symbol}", marco)
            piso = self._piso(symbol)
            for cid in entregues:  # já saiu da carteira gerida: registra a evidência, não aplica de novo
                ordem = self._consultar(client, symbol, cid)
                if ordem is None or Decimal(ordem.get("executedQty") or "0") <= 0:
                    continue
                dela = client.negocios(symbol, ordem["orderId"])
                if not self._completos(ordem, dela):
                    return False
                with self.store.db.transaction():
                    for t in dela:
                        self._gravar_negocio(cid, symbol, ordem.get("side") or "SELL", t)
                    self._atualizar(cid, "executada_fora", order_id=ordem["orderId"],
                                    executed_qty=ordem.get("executedQty"))
                    self.parar(f"{symbol}: a ordem entregue ao operador TINHA sido executada; "
                               "confira se você não a vendeu de novo na corretora")
            candidatas = negocios if liberadas else [t for t in negocios if int(t["id"]) > piso]
            lista = list(self._nao_registradas(client, symbol, candidatas))
            antigas = {o["orderId"] for o in self._sem_dono(lista, negocios, piso)}
            if antigas:  # anotado ANTES de importar qualquer coisa: vale também se algo falhar no meio
                self.store.put(f"revisar_{symbol}",
                               min(int(t["id"]) for t in negocios if t["orderId"] in antigas) - 1)
                if not revisando:
                    if not self.parada:
                        self.parar(f"{symbol}: {SEM_DONO}")
                    return False
            for order_id, ordem in lista:
                cid = ordem["clientOrderId"]
                dela = [t for t in negocios if t["orderId"] == order_id]
                if cid in entregues:
                    continue
                if cid in liberadas:
                    motivo = f"{symbol}: a ordem liberada como não executada tinha sido executada"
                    if self.store.db.execute("SELECT 1 FROM tn_ordens WHERE dedupe=? AND client_id<>? AND status IN "
                                             "('executada','parcial')", (liberadas[cid], cid)):
                        motivo = f"{symbol}: a mesma saída foi executada duas vezes; confira a corretora"
                elif self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (cid,)):
                    continue  # enviada por nós e ainda sem order_id: quem resolve é a conciliação
                elif not any(int(t["id"]) > piso for t in dela):
                    continue
                elif "-" not in cid:  # antiga sem dono: quem trata é a conciliação humana
                    continue
                elif not cid.startswith(f"{PREFIXO}{_marca(self.conta)}-"):
                    self.store.put(f"alheias_{symbol}",
                                   sorted({*(self.store.get(f"alheias_{symbol}") or []), order_id}))
                    self.registrar("testnet_ordem_de_outra_conta", {"symbol": symbol, "order_id": order_id})
                    continue
                else:
                    motivo = f"{symbol}: a corretora tinha uma ordem que o banco não registrava (cópia restaurada?)"
                if not self._completos(ordem, dela):  # o histórico do ativo vem cortado: pede os negócios da ordem
                    dela = client.negocios(symbol, order_id)
                if ordem.get("status") not in FINAIS or not self._completos(ordem, dela):
                    return False
                self._importar(cid, symbol, ordem, dela, motivo)
            return True
        except (TestnetError, CofreIndisponivel):
            return False

    def _antigas_sem_dono(self, client: TestnetClient, symbol: str) -> list[dict]:
        """Ordens do Palácio no formato antigo, que o banco não conhece e que ninguém revisou."""
        piso = self._piso(symbol)
        negocios = self._historico(client, symbol, piso)
        novos = [t for t in negocios if int(t["id"]) > piso]
        return self._sem_dono(list(self._nao_registradas(client, symbol, novos)), negocios, piso)

    def _ajustar(self, symbol: str, alvo: Decimal) -> Decimal:
        """Dentro de uma transação: a carteira gerida passa a ter `alvo` deste ativo, com um lançamento de ajuste
        (ao custo médio) que explica a diferença; o caixa gravado passa a valer junto. Devolve o ajuste de caixa."""
        p = self.carteira()
        custo = p.avg_cost.get(symbol, ZERO)
        diferenca = alvo - self._recalcular().positions.get(symbol, ZERO)
        if alvo != p.positions.get(symbol, ZERO):
            if alvo:
                p.positions[symbol] = alvo
            else:
                for tabela in (p.positions, p.avg_cost, p.protection, p.entry_id):
                    tabela.pop(symbol, None)
            self._salvar(p)
        if diferenca:
            agora, numero = _instante_unico(), time.time_ns()
            cid = f"{PREFIXO}{_marca(self.conta)}-aj{numero}"[:36]
            lado = "BUY" if diferenca > 0 else "SELL"
            seq = (self.store.db.execute("SELECT COALESCE(MAX(aplicada),0) FROM tn_ordens")[0][0] or 0) + 1
            self.store.db.execute(
                "INSERT INTO tn_ordens(client_id,decision_id,dedupe,origem,symbol,side,quantity,status,"
                "criada_em,atualizada_em,aplicada) VALUES (?,'ajuste',?,'ajuste',?,?,?,'executada',?,?,?)",
                (cid, cid, symbol, lado, _texto(abs(diferenca)), agora, agora, seq))
            self._gravar_negocio(cid, symbol, lado, {"id": -numero, "qty": _texto(abs(diferenca)),
                                                    "price": str(custo), "commission": "0", "commissionAsset": ""})
        sobra = p.cash - self._recalcular().cash
        if sobra:
            self.store.put("ajuste_caixa", str(Decimal(self.store.get("ajuste_caixa") or "0") + sobra))
        return sobra

    def encerrar_sem_reenviar(self, symbol: str, por: str, confirmacao: str) -> dict:
        """Saída do impasse que NUNCA envia ordem: a posição incerta deixa de ser gerida (sem stop-loss do sistema) e
        passa a ser responsabilidade de quem confere na corretora. A ordem desconhecida continua sendo procurada."""
        with self.lock:
            if confirmacao != f"ENCERRAR {symbol}":
                raise ValueError(f"para confirmar, escreva ENCERRAR {symbol}: o sistema deixa de proteger esta posição")
            em_andamento = {o["client_id"] for o in self._pendentes() if o["symbol"] == symbol}
            if em_andamento:
                try:
                    self.cliente().conta()
                    morta = False
                except TestnetError as exc:
                    morta = exc.credencial_invalida  # só a chave morta: fora do ar passa, aguarde
                except CofreIndisponivel:
                    morta = False
                if not morta:
                    raise ValueError("há ordem em andamento neste ativo; aguarde a consulta à corretora")
            desconhecidas = {p["client_id"] for p in self.a_conciliar(symbol)}
            if desconhecidas:
                self._localizar(symbol, desconhecidas)
                desconhecidas = {p["client_id"] for p in self.a_conciliar(symbol)}
            gravada = self.carteira().positions.get(symbol, ZERO)
            saldo, sem_acesso, sem_dono = None, False, self.store.get(f"revisar_{symbol}") is not None
            try:
                client = self.cliente()
                client.conta()
                sem_dono = sem_dono or bool(self._antigas_sem_dono(client, symbol))
                # o que for desta conta entra antes: avançar o marco não pode esconder uma compra própria
                if sem_dono and not self._recuperar(symbol, revisando=True):
                    raise ValueError("não deu para conferir o histórico na corretora; nada foi alterado")
                gravada = self.carteira().positions.get(symbol, ZERO)
                saldo = self._saldo(client, symbol)
                sem_dono = sem_dono or bool(self._antigas_sem_dono(client, symbol))
                ultimo = max((int(t["id"]) for t in client.negocios(symbol, None)), default=0)
            except TestnetError as exc:
                sem_acesso, ultimo = exc.credencial_invalida, None  # chave morta: o sistema não vende mais por ela
            except CofreIndisponivel:
                ultimo = None
            # incerto: ordem desconhecida, histórico que não fecha ou corretora sem as moedas (Testnet zerada)
            falta = saldo is not None and Decimal(saldo) < gravada * Decimal("0.999999")
            if sem_acesso:  # com a chave morta, ordem em andamento nunca será consultada: é entregue junto
                desconhecidas |= em_andamento
            if (not desconhecidas and not falta and not sem_acesso and not sem_dono
                    and gravada == self._recalcular().positions.get(symbol, ZERO)):
                raise ValueError("não há incerteza neste ativo: use a parada com liquidação")
            with self.store.db.transaction():
                p = self.carteira()  # o trabalhador pode ter agido durante as consultas
                incertas = {o["client_id"] for o in self.a_conciliar(symbol)} | {
                    o["client_id"] for o in self._pendentes() if o["symbol"] == symbol}
                if p.positions.get(symbol, ZERO) != gravada or incertas != desconhecidas:
                    raise ValueError("a posição mudou durante a conferência; nada foi entregue. Confira de novo")
                for cid in desconhecidas:
                    self._atualizar(cid, "entregue", de=("nao_enviada", *PENDENTES),
                                    motivo=f"entregue a {por}, sem reenvio")
                p.cash += gravada * p.avg_cost.get(symbol, ZERO)  # sai da carteira gerida ao custo médio
                self._salvar(p)
                self._ajustar(symbol, ZERO)
                if sem_dono and ultimo is not None:
                    self._nova_numeracao(symbol, ultimo)  # as ordens antigas foram revisadas pela pessoa
                self.registrar("testnet_posicao_entregue",
                               {"symbol": symbol, "por": por, "quantidade_gravada": str(gravada),
                                "ordens_desconhecidas": sorted(desconhecidas), "saldo_na_corretora": saldo})
                self.parar(f"{symbol}: {ENTREGUE}", por)
            self._limpar_alerta(symbol)
            return {"symbol": symbol, "quantidade_entregue": str(gravada), "ordem_enviada": False,
                    "protegida_pelo_sistema": False, "saldo_na_corretora": saldo}

    # ---- recuperação após restauração ----
    def _procurar_saidas(self, client: TestnetClient) -> None:
        """Para cada posição, pergunta pelas saídas que este sistema teria enviado, na ordem das tentativas."""
        p = self.carteira()
        for symbol in list(p.positions):
            dedupe = f"saida:{symbol}:{p.entry_id.get(symbol, 'legado')}"
            ausentes = 0
            for n in range(300):  # tentativas recusadas não ficam na corretora: um id ausente não encerra a busca
                if ausentes >= 30:
                    break
                chave_n = dedupe if not n else f"{dedupe}#{n}"
                ids = (client_id(self.conta, chave_n), _id_antigo(self.conta, chave_n))
                if any(self.store.db.execute("SELECT 1 FROM tn_ordens WHERE client_id=?", (c,)) for c in ids):
                    continue
                achada = next(((c, o) for c in ids if (o := self._consultar(client, symbol, c)) is not None), None)
                if achada is None:
                    ausentes += 1
                    continue
                ausentes = 0
                self._adotar(client, symbol, *achada)

    def verificar_recuperacao(self, outra_conta: bool = False) -> dict:
        """Confere identidade, ordens, histórico, posições e saldo. Não autoriza nada. `outra_conta`: a pessoa declara
        que a conta anterior não existe mais; só vale sem posição nem ordem a conferir."""
        with self.lock:
            problemas = []
            try:
                client = self.cliente()
                uid, salvo = client.conta().get("uid"), self.store.get("uid_corretora")
                if salvo and uid != salvo:
                    vazia = not (self.carteira().positions or self._pendentes() or self.a_conciliar())
                    if not (outra_conta and vazia):
                        problemas.append("a chave conectada é de outra conta da corretora" + (
                            '; se a anterior não existe mais, conclua com a confirmação "OUTRA CONTA"' if vazia else
                            "; reconecte a anterior ou encerre as posições sem reenviar"))
                elif not salvo and (self.carteira().positions or self._pendentes() or self.a_conciliar()):
                    try:
                        self._mesma_conta(client)
                    except ValueError as exc:
                        problemas.append(f"identidade da conta não confirmada: {exc}")
                if not problemas:
                    achados = self.store.get("parada_seq", 0)
                    self._procurar_saidas(client)
                    problemas += self.reconciliar()["problemas"]
                    if self.store.get("parada_seq", 0) != achados:  # algo foi importado ou parou a conta agora
                        problemas.append(f"divergência encontrada, confira e verifique de novo: "
                                         f"{self.store.get('halt_motivo')}")
                    problemas += [f"{s}: {INCONSISTENTE}" for s in self.carteira().positions if not self._explicada(s)]
                    problemas += [f"{o['symbol']}: ordem ainda sem resultado" for o in self._pendentes()]
            except (TestnetError, CofreIndisponivel) as exc:
                problemas.append(f"corretora indisponível: {exc}")
            r = {"ok": not problemas, "at": utcnow().isoformat(), "problemas": sorted(set(problemas)),
                 "posicoes_sem_protecao": {s: str(q) for s, q in self.carteira().positions.items()}
                 if self.em_recuperacao else {}}
            self.store.put("recuperacao_relatorio", r)
            self.registrar("testnet_recuperacao", r)
            return r

    def concluir_recuperacao(self, por: str, confirmacao: str | None = None) -> dict:
        """Decisão humana, só com tudo conferido. Devolve as proteções; comprar continua exigindo retomar."""
        with self.lock:
            marca = self.em_recuperacao
            if not marca:
                raise ValueError("não há recuperação pendente")
            r = self.verificar_recuperacao(outra_conta=confirmacao == "OUTRA CONTA")
            if not r["ok"]:
                raise ValueError("recuperação bloqueada: " + "; ".join(r["problemas"]))
            uid = self.cliente().conta().get("uid") if confirmacao == "OUTRA CONTA" else None
            with self.store.db.transaction():
                self.store.put("recuperado", marca)
                if uid:
                    self.store.put("uid_corretora", uid)
                self.parar("recuperação concluída: proteções ativas; retome para voltar a comprar", por)
                self.registrar("testnet_recuperacao_concluida", {"por": por, "marca": marca})
            for symbol in self.carteira().positions:
                self._limpar_alerta(symbol)
            return {**r, "concluida": True, "posicoes_sem_protecao": {}}

    # ---- três comandos de parada ----
    def pausar(self, por: str) -> dict:
        """Só impede entradas novas. Stop-loss, alvos e ordens abertas continuam como estão."""
        self.parar("pausada: sem novas entradas; proteções mantidas", por)
        return {"comando": "pausar", **self.estado()}

    def parar_e_proteger(self, por: str) -> dict:
        """Desliga a estratégia, cancela só as ordens de COMPRA abertas, mantém as proteções e confere pendências."""
        self.parar("estratégia parada: proteções mantidas, pendências em reconciliação", por)
        with self.store.db.transaction():
            self.store.put("automatico", False)
            self.store.put("liquidar", False)  # proteger não vende: retira a liquidação pendente
        canceladas, erros = [], []
        if self.conectada:
            try:
                client = self.cliente()
                for symbol in self._ativos():
                    try:
                        for o in client.abertas(symbol):
                            if o.get("clientOrderId", "").startswith(PREFIXO) and o.get("side") == "BUY":
                                client.cancelar(symbol, o["clientOrderId"])
                                canceladas.append(o["clientOrderId"])
                    except TestnetError as exc:
                        erros.append(f"{symbol}: {exc}")
                erros += self.reconciliar()["problemas"]
            except (TestnetError, CofreIndisponivel) as exc:
                erros.append(str(exc))
        self.registrar("testnet_parada_emergencia", {"por": por, "comando": "parar_e_proteger",
                                                     "canceladas": canceladas, "erros": erros})
        return {"comando": "parar_e_proteger", "canceladas": canceladas, "erros": erros, **self.estado()}

    def parar_e_liquidar(self, por: str, confirmacao: str) -> dict:
        """Vende o que puder ser vendido com segurança. Posição incerta não é vendida."""
        if confirmacao != "LIQUIDAR":
            raise ValueError("para confirmar a liquidação, escreva LIQUIDAR")
        r = self.parada_emergencia(por, liquidar=True)
        estado = self.estado()
        por_estado = estado["posicoes_estado"].items()
        return {"comando": "parar_e_liquidar", **r, **estado,
                "nao_serao_liquidadas": [s for s, e in por_estado
                                         if e["estado"] not in ("protegida_pelo_trabalhador", "protecao_falhando")],
                # o trabalhador ainda tenta: não venda na corretora sem conferir antes
                "liquidacao_incerta": [s for s, e in por_estado if e["estado"] == "protecao_falhando"]}

    def estado(self) -> dict:
        """O que o sistema sabe de cada posição, sem consultar a corretora."""
        p, falhas = self.carteira(), self.store.get("protecao_falhando") or {}
        desconhecidas = {o["symbol"] for o in self.a_conciliar()}
        andamento = {o["symbol"] for o in self._pendentes()}
        posicoes = {}
        conferidas = (self.store.get("reconciliacao") or {}).get("problemas") or []
        try:
            refeita = self._recalcular().positions
        except (TestnetError, CofreIndisponivel):
            refeita = None
        for s in sorted(set(p.positions) | desconhecidas | andamento):
            if self.store.get(f"revisar_{s}") is not None or (refeita is not None
                                                              and refeita.get(s, ZERO) != p.positions.get(s, ZERO)):
                falhas = {**falhas, s: falhas.get(s) or "bloqueada: conferir e encerrar sem reenviar"}
                bloqueada = True
            else:
                bloqueada = False
            if any(x.startswith(("sem acesso: ", "cofre", f"corretora indisponível na reconciliação: {s} "))
                   for x in conferidas):
                falhas = {**falhas, s: falhas.get(s) or "sem acesso à corretora na última conferência"}
            if any(x.startswith(f"saldo de {s.removesuffix('USDT')} ") for x in conferidas):
                falhas = {**falhas, s: falhas.get(s) or "a corretora não tem as moedas: conferir e encerrar"}
            estado = ("recuperacao_sem_protecao" if self.em_recuperacao or not self.conectada
                      else "aguardando_reconciliacao_sem_protecao" if s in desconhecidas
                      else "ordem_em_andamento" if s in andamento
                      else "bloqueada_sem_protecao" if bloqueada
                      else "protecao_falhando" if s in falhas else "protegida_pelo_trabalhador")
            posicoes[s] = {"estado": estado, "quantidade": str(p.positions.get(s, ZERO)), "aviso": falhas.get(s)}
        for (s,) in self.store.db.execute("SELECT DISTINCT symbol FROM tn_ordens WHERE status='entregue'"):
            posicoes.setdefault(s, {"estado": "entregue_ao_operador_sem_protecao", "quantidade": "0", "aviso": ENTREGUE})
        conta = ("recuperacao" if self.em_recuperacao else "liquidando" if self.store.get("liquidar", False)
                 else "parada" if self.parada or self.parada_global() else "operando")
        return {"estado_conta": conta, "parada": self.parada, "automatico": self.automatico,
                "posicoes_estado": posicoes}

    def conciliar_posicao(self, symbol: str, por: str, aceito_risco: bool = False) -> dict:
        """Saída humana para histórico que não fecha, depois de conferir na corretora. Primeiro busca o que a
        corretora mostra; a posição gravada passa a valer (menos vendas antigas sem dono: nunca vende de novo o que
        aparece vendido) e um lançamento de ajuste registra a diferença de quantidade e de caixa."""
        with self.lock:
            if not aceito_risco:
                raise ValueError("confira na corretora: se a posição gravada já foi vendida sem a corretora mostrar, "
                                 "ela será vendida de novo. Confirme que aceita esse risco")
            if any(o["symbol"] == symbol for o in self._pendentes() + self.a_conciliar()):
                raise ValueError("há ordem sem resultado neste ativo: resolva-a antes")
            client = self.cliente()
            # importa o que for desta conta antes de qualquer ajuste
            conferido = self._recuperar(symbol, revisando=True)
            antigas = self._antigas_sem_dono(client, symbol)
            if not conferido:
                raise ValueError("não deu para conferir o histórico na corretora; nada foi alterado")
            vendidas = sum((Decimal(o.get("executedQty") or "0") for o in antigas if o.get("side") == "SELL"), ZERO)
            saldo = self._saldo(client, symbol)
            alvo = max(ZERO, self.carteira().positions.get(symbol, ZERO) - vendidas)
            if saldo is None or Decimal(saldo) < alvo:
                raise ValueError("o saldo na corretora não cobre a posição gravada")
            ultimo = max((int(t["id"]) for t in client.negocios(symbol, None)), default=0)
            with self.store.db.transaction():
                p, refeita = self.carteira(), self._recalcular()
                gravada = p.positions.get(symbol, ZERO)
                alvo = max(ZERO, gravada - vendidas)
                diferenca = alvo - refeita.positions.get(symbol, ZERO)
                if not diferenca and not antigas and abs(p.cash - refeita.cash) <= Decimal("0.000001"):
                    raise ValueError("o histórico deste ativo confere: não há o que conciliar")
                if alvo and not self.liberacao_manual:
                    raise ValueError("conciliar manteria esta posição sob venda automática, e não há prova de que ela "
                                     "não foi vendida. Use encerrar-sem-reenviar")
                sobra = self._ajustar(symbol, alvo)
                self._nova_numeracao(symbol, ultimo)
                self.registrar("testnet_posicao_conciliada",
                               {"symbol": symbol, "por": por, "posicao": str(alvo), "ajuste": str(diferenca),
                                "ajuste_caixa": str(sobra), "vendas_antigas": str(vendidas)})
            self._limpar_alerta(symbol)
            return {"symbol": symbol, "posicao": str(alvo), "ajuste": str(diferenca)}

    def liberar_reenvio(self, symbol: str, por: str, aceito_risco: bool = False) -> dict:
        """Decisão humana. Nada na corretora PROVA que uma ordem não foi executada (as consultas e o saldo podem
        atrasar): quem libera declara que aceita o risco de a ordem sair duas vezes. Uma contradição recusa."""
        with self.lock:
            pendentes = self.a_conciliar(symbol)
            if not pendentes:
                return {"liberadas": [], "achadas_na_corretora": False}
            consultou = self._localizar(symbol, {p["client_id"] for p in pendentes})
            if not consultou:
                raise ValueError("a corretora não respondeu; não dá para liberar sem conferir")
            if not self.a_conciliar(symbol):
                self._limpar_alerta(symbol)
                return {"liberadas": [], "achadas_na_corretora": True}
            restantes = self.a_conciliar(symbol)
            client = self.cliente()
            if not self.liberacao_manual:
                self.registrar("testnet_reenvio_recusado",
                               {"symbol": symbol, "por": por, "ordens": [p["client_id"] for p in restantes],
                                "saldo_na_corretora": self._saldo(client, symbol)})
                raise ValueError("liberar o reenvio está desativado: nada prova que a ordem não foi executada. O ativo "
                                 "fica bloqueado até a corretora mostrá-la; para sair do impasse, use "
                                 "encerrar-sem-reenviar")
            if not aceito_risco:
                raise ValueError("não há prova de que a ordem não foi executada; liberar pode executá-la duas vezes. "
                                 "Confira e confirme que aceita esse risco")
            for p in restantes:
                if (utcnow() - datetime.fromisoformat(p["criada_em"])).total_seconds() < REPETIR_APOS_S:
                    raise ValueError("ordem recente demais; aguarde um minuto e confira de novo")
                if self._saldo_contradiz(client, p["client_id"], symbol, p["side"]):
                    raise ValueError("o saldo na corretora mudou como se a ordem tivesse sido executada; não libero")
                try:
                    client.ordem(symbol, p["client_id"])
                except TestnetError as exc:
                    if exc.code == -2013:
                        continue
                    raise ValueError("a corretora não respondeu; não dá para liberar sem conferir") from None
                raise ValueError("a corretora mostra esta ordem; ela não pode ser liberada")
            liberadas = [p["client_id"] for p in restantes]
            with self.store.db.transaction():  # só o que ainda está desconhecido: o trabalhador pode ter achado
                liberadas = [c for c in liberadas if self._status(c) == "nao_enviada"]
                for cid in liberadas:
                    self._atualizar(cid, "liberada", motivo=f"reenvio liberado por {por}")
            self.registrar("testnet_protecao_repetida", {"symbol": symbol, "motivo": "reenvio liberado", "por": por})
            self._limpar_alerta(symbol)
            return {"liberadas": liberadas, "achadas_na_corretora": False}

    def _saldo(self, client: TestnetClient, symbol: str) -> str | None:
        try:
            base = self.regras(symbol, client)["base"]
            return str(sum((Decimal(b["free"]) + Decimal(b["locked"]) for b in client.conta()["balances"]
                            if b["asset"] == base), ZERO))
        except TestnetError:
            return None

    def _saldo_contradiz(self, client: TestnetClient, cid: str, symbol: str, side: str) -> bool:
        """Saldo igual não prova nada; saldo que andou no sentido da ordem impede a liberação."""
        antes, agora = self.store.get(f"saldo_antes_{cid}"), self._saldo(client, symbol)
        if agora is None:
            raise ValueError("a corretora não respondeu; não dá para liberar sem conferir")
        if antes is None:
            return False
        qty = Decimal(self.store.db.execute("SELECT quantity FROM tn_ordens WHERE client_id=?", (cid,))[0][0])
        variacao = Decimal(agora) - Decimal(antes)
        return (-variacao if side == "SELL" else variacao) >= qty * Decimal("0.99")

    def _limpar_alerta(self, symbol: str) -> None:
        with self.store.db.transaction():
            falhas = self.store.get("protecao_falhando") or {}
            if falhas.pop(symbol, None) is not None:
                self.store.put("protecao_falhando", falhas)

    def _cobrar_pendentes(self) -> None:
        """Ordem sem resultado não fica esquecida: a cada minuto pergunta de novo; passados 5 min, alerta."""
        with self.lock:
            self._cobrar(utcnow())

    def _cobrar(self, agora: datetime) -> None:
        for o in self._pendentes():
            idade = (agora - datetime.fromisoformat(o["criada_em"])).total_seconds()
            chave_ = f"cobrado_{o['client_id']}"
            visto = self.store.get(chave_)
            if idade < 5:
                continue
            # no primeiro minuto pergunta a cada 5 s: achar cedo devolve a proteção cedo
            intervalo = 5 if idade < REPETIR_APOS_S else REPETIR_APOS_S
            if not visto or (agora - datetime.fromisoformat(visto)).total_seconds() >= intervalo:
                self.store.put(chave_, agora.isoformat())
                try:
                    self._resolver(self.cliente(), o["client_id"], o["symbol"], REPETIR_APOS_S)
                except (TestnetError, CofreIndisponivel):
                    pass
            if idade > 300 and self._status(o["client_id"]) in PENDENTES:
                self._alertar(o["symbol"], SEM_RESULTADO)

    def _alertar(self, symbol: str, motivo: str) -> None:
        with self.store.db.transaction():
            falhas = self.store.get("protecao_falhando") or {}
            if falhas.get(symbol) != motivo:
                self.registrar("testnet_protecao_repetida", {"symbol": symbol, "motivo": motivo})
                log.error("Testnet, %s: %s", symbol, motivo)
            falhas[symbol] = motivo
            self.store.put("protecao_falhando", falhas)

    def _status(self, cid: str) -> str:
        row = self.store.db.execute("SELECT status FROM tn_ordens WHERE client_id=?", (cid,))
        return row[0][0] if row else "desconhecida"

    def _atualizar(self, cid: str, status: str, de: tuple[str, ...] = (), **campos) -> None:
        """Com `de`, só muda quem ainda está num desses estados (outro processo pode ter resolvido antes)."""
        sets = ", ".join(f"{k}=?" for k in campos)
        self.store.db.execute(f"UPDATE tn_ordens SET status=?, atualizada_em=?{', ' + sets if sets else ''} "
                              "WHERE client_id=?" + (f" AND status IN ({','.join('?' * len(de))})" if de else ""),
                              (status, utcnow().isoformat(), *campos.values(), cid, *de))

    def _gravar_negocio(self, cid: str, symbol: str, side: str, t: dict) -> None:
        q = Decimal(str(t["qty"])) * Decimal(str(t["price"]))
        self.store.db.execute(
            "INSERT INTO tn_execucoes(trade_id,client_id,symbol,side,price,qty,quote_qty,commission,"
            "commission_asset,at) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(symbol, trade_id, client_id) DO NOTHING",
            (int(t["id"]), cid, symbol, side, str(t["price"]), str(t["qty"]), _texto(q),
             str(t["commission"]), t["commissionAsset"], utcnow().isoformat()))

    def _registrar(self, cid: str, ordem: dict, trades: list[dict]) -> None:
        """Grava o retorno da corretora; ordem encerrada é aplicada na carteira UMA vez (coluna aplicada)."""
        st = ordem.get("status", "")
        executada = Decimal(ordem.get("executedQty") or "0")
        local = ("aberta" if st not in FINAIS else "executada" if st == "FILLED"
                 else "parcial" if executada > 0 else "cancelada" if st == "CANCELED"
                 else "rejeitada" if st == "REJECTED" else "expirada")
        row = self.store.db.execute("SELECT symbol, side, aplicada FROM tn_ordens WHERE client_id=?", (cid,))[0]
        symbol, side, _ = row
        with self.store.db.transaction():
            for t in trades:
                self._gravar_negocio(cid, symbol, side, t)
            if self.store.db.execute("SELECT aplicada FROM tn_ordens WHERE client_id=?", (cid,))[0][0]:
                return  # já encerrada e aplicada: resposta atrasada não muda o que foi conferido
            self._atualizar(cid, local, exchange_status=st, order_id=ordem.get("orderId"),
                            executed_qty=ordem.get("executedQty"), quote_qty=ordem.get("cummulativeQuoteQty"))
            if local != "aberta":
                seq = (self.store.db.execute("SELECT COALESCE(MAX(aplicada),0) FROM tn_ordens")[0][0] or 0) + 1
                self.store.db.execute("UPDATE tn_ordens SET aplicada=? WHERE client_id=?", (seq, cid))
                p = self.carteira()
                self._aplicar(p, cid)
                self._salvar(p)
                self.registrar("testnet_ordem", {"client_id": cid, "status": local, "symbol": symbol, "side": side,
                                                 "executada": ordem.get("executedQty"),
                                                 "valor": ordem.get("cummulativeQuoteQty"),
                                                 "order_id": ordem.get("orderId")})

    def _agregado(self, cid: str) -> tuple[str, str, Decimal, Decimal, Decimal, Decimal]:
        symbol, side = self.store.db.execute("SELECT symbol, side FROM tn_ordens WHERE client_id=?", (cid,))[0]
        regras = self.regras(symbol)
        qty = quote = fee_base = fee_quote = ZERO
        for price, q, c, asset in self.store.db.execute(
                "SELECT price, qty, commission, commission_asset FROM tn_execucoes WHERE client_id=?", (cid,)):
            qty += Decimal(q)
            quote += Decimal(q) * Decimal(price)
            if asset == regras["base"]:
                fee_base += Decimal(c)
            elif asset == regras["quote"]:
                fee_quote += Decimal(c)
            # taxa em outro ativo (ex.: BNB de teste) não altera a carteira gerida; fica no histórico de execuções
        return symbol, side, qty, quote, fee_base, fee_quote

    def _aplicar(self, p: Portfolio, cid: str, quando: datetime | None = None) -> None:
        symbol, side, qty, quote, fee_base, fee_quote = self._agregado(cid)
        if qty <= 0:
            return
        lim = self.limites()
        held = p.positions.get(symbol, ZERO)
        if side == "BUY":
            custo, liquida = quote + fee_quote, qty - fee_base
            p.cash -= custo
            p.avg_cost[symbol] = (held * p.avg_cost.get(symbol, ZERO) + custo) / (held + liquida)
            p.positions[symbol] = held + liquida
            p.entry_id[symbol] = cid
            p.protection[symbol] = {"stop": p.avg_cost[symbol] * (1 - lim.stop_loss_pct / 100),
                                    "take": p.avg_cost[symbol] * (1 + lim.take_profit_pct / 100)}
        else:
            recebido = quote - fee_quote
            p.cash += recebido
            resultado = recebido - qty * p.avg_cost.get(symbol, ZERO)
            if resultado < 0:
                p.consecutive_losses += 1
                p.last_loss_at = quando or utcnow()
            else:
                p.consecutive_losses = 0
            restante = held - qty - fee_base
            if self._poeira(symbol, restante, quote / qty):
                for tabela in (p.positions, p.avg_cost, p.protection, p.entry_id):
                    tabela.pop(symbol, None)
            else:
                p.positions[symbol] = restante

    def _poeira(self, symbol: str, qty: Decimal, preco: Decimal) -> bool:
        """Resto que a corretora não aceita vender (abaixo do lote mínimo ou do valor mínimo). Fase 15: a taxa da
        compra é cobrada no próprio ativo, então a venda arredondada ao lote deixa um resíduo. Ele sai da posição
        gerida (não bloqueia novas compras nem conta como posição aberta) e continua no saldo da Testnet, visível
        em `residuos_nao_negociaveis`. O patrimônio gerido fica menor por esse valor: conservador."""
        r = self.regras(symbol)
        step = Decimal(r["step"])
        vendavel = _passo(qty, step)
        return (qty <= step / 2 or vendavel < Decimal(r["min_qty"]) or vendavel <= 0
                or vendavel * preco < Decimal(r["min_notional"]))

    def _recalcular(self, capital: Decimal | None = None) -> Portfolio:
        """Refaz caixa e posições só a partir das execuções aplicadas (fonte da verdade local)."""
        c = capital or self.capital()
        p = Portfolio(cash=c, peak_equity=c, day_start_equity=c)
        for (cid,) in self.store.db.execute("SELECT client_id FROM tn_ordens WHERE aplicada>0 ORDER BY aplicada"):
            self._aplicar(p, cid)
        p.cash += Decimal(self.store.get("ajuste_caixa") or "0")  # conciliações humanas
        return p

    def _resolver(self, client: TestnetClient, cid: str, symbol: str, idade_min: float = 0) -> str:
        """Consulta a corretora sobre uma ordem pendente."""
        try:
            ordem = client.ordem(symbol, cid)
        except TestnetError as exc:
            if exc.code == -2013:  # a corretora não conhece: a ordem não chegou
                row = self.store.db.execute("SELECT criada_em FROM tn_ordens WHERE client_id=?", (cid,))
                idade = (utcnow() - datetime.fromisoformat(row[0][0])).total_seconds()
                if self._status(cid) == "nao_enviada":
                    return "nao_enviada"
                if idade >= idade_min:
                    self._atualizar(cid, "nao_enviada", de=PENDENTES, motivo="a corretora não tem esta ordem")
                    self._alertar(symbol, DESCONHECIDA)
                    self.registrar("testnet_ordem", {"client_id": cid, "status": "nao_enviada"})
                    return "nao_enviada"
            return "pendente"
        trades = []
        if Decimal(ordem.get("executedQty") or "0") > 0:
            try:
                trades = client.negocios(symbol, ordem["orderId"])
            except TestnetError:
                return "pendente"
            if not self._completos(ordem, trades):
                return "pendente"
        self._registrar(cid, ordem, trades)
        return self._status(cid)

    # ---- proteção, perda diária e reconciliação ----
    def equity(self, precos: Mapping[str, Decimal]) -> Decimal | None:
        p = self.carteira()
        if not set(p.positions) <= set(precos):
            return None
        return p.cash + sum(q * precos[s] for s, q in p.positions.items())

    def vigiar(self, quotes: Mapping[str, Quote], now: datetime) -> list[dict]:
        """Stop-loss/take profit e limite diário de perda. Regra de código; nenhum agente participa."""
        feitas = []
        if self.em_recuperacao:
            self._cobrar_pendentes()  # só consulta
            for symbol in self.carteira().positions:
                self._alertar(symbol, RECUPERACAO)
            return feitas
        p = self.carteira()
        precos = {s: q.price for s, q in quotes.items()}
        equity = self.equity(precos)
        if equity is not None:
            with self.store.db.transaction():
                p = self.carteira()
                if p.day != now.date():
                    p.day, p.day_start_equity = now.date(), equity
                p.peak_equity = max(p.peak_equity, equity)
                self._salvar(p)
            lim = self.limites()
            perda = (p.day_start_equity - equity) / p.day_start_equity * 100 if p.day_start_equity else ZERO
            if perda >= lim.max_daily_loss_pct and not self.parada:
                self.parar(f"limite diário de perda atingido ({perda:.2f}% ≥ {lim.max_daily_loss_pct}%)")
        self._cobrar_pendentes()
        with self.lock:  # procura sozinha as ordens desconhecidas (no máximo 1x/min): volta a conexão, resolve
            for s in sorted({o["symbol"] for o in self.a_conciliar()}):
                self._bloqueada(s)
        p = self.carteira()
        falhas = self.store.get("protecao_falhando") or {}
        abertos = set(p.positions) | {o["symbol"] for o in self.a_conciliar()} | {o["symbol"] for o in self._pendentes()}
        em_aberto = {o["symbol"] for o in self.a_conciliar()} | {o["symbol"] for o in self._pendentes()}
        vivos = {s: m for s, m in falhas.items()
                 if s in abertos and (not m.startswith((DESCONHECIDA, SEM_RESULTADO)) or s in em_aberto)}
        if vivos != falhas:
            self.store.put("protecao_falhando", vivos)
        liquidar = bool(self.store.get("liquidar", False))
        for symbol, qty in list(p.positions.items()):
            quote = quotes.get(symbol)
            if quote is None:
                self._alertar(symbol, SEM_COTACAO)
                continue
            if (self.store.get("protecao_falhando") or {}).get(symbol) == SEM_COTACAO:
                self._limpar_alerta(symbol)
            niveis = p.protection.get(symbol) or {}
            tipo = ("liquidacao" if liquidar else "stop_loss" if niveis and quote.price <= niveis["stop"]
                    else "take_profit" if niveis and quote.price >= niveis["take"] else None)
            if tipo is None:  # nada a proteger agora: o aviso de falha anterior não vale mais
                if symbol not in em_aberto:
                    self._limpar_alerta(symbol)
                continue
            d = Decision(action=Action.CLOSE, symbol=symbol, quantity=qty, price=quote.price,
                         rationale=f"{tipo} automático na Testnet: preço {quote.price}",
                         evidence=(Evidence(statement=f"cotação de {symbol}: {quote.price}", source=quote.source,
                                            observed_at=quote.observed_at, kind=Kind.FACT),),
                         dedupe_key=f"saida:{symbol}:{p.entry_id.get(symbol, 'legado')}",
                         created_at=now, valid_until=now + timedelta(seconds=30))
            r = self.executar(d, quote, now, origem=tipo)
            if r["resultado"] == "enviada":
                self._limpar_alerta(symbol)
            feitas.append(r)
        with self.store.db.transaction():  # compra em voo pode criar a posição depois: o pedido continua valendo
            if (liquidar and not self.carteira().positions
                    and not any(o["side"] == "BUY" for o in self._pendentes() + self.a_conciliar())):
                self.store.put("liquidar", False)
        return feitas

    def reconciliar(self, idade_min: float = 60) -> dict:
        """Local × corretora. Qualquer divergência para a conta."""
        with self.lock:
            problemas, resolvidas = [], []
            if not self.conectada:
                return {"ok": True, "conectada": False, "problemas": []}
            try:
                client = self.cliente()
                for o in self._pendentes():
                    resolvidas.append({o["client_id"]: self._resolver(client, o["client_id"], o["symbol"], idade_min)})
                for symbol in self._ativos():
                    if not self._recuperar(symbol):
                        problemas.append(f"corretora indisponível na reconciliação: {symbol} sem histórico conferido")
                recentes = self.store.db.execute(
                    "SELECT client_id, symbol FROM tn_ordens WHERE side='BUY' AND status='nao_enviada' "
                    "AND criada_em>?", ((utcnow() - timedelta(days=1)).isoformat(),))
                for cid, symbol in recentes:
                    self._resolver(client, cid, symbol)
                for symbol in {p["symbol"] for p in self.a_conciliar()}:
                    if self._bloqueada(symbol, ja=True):
                        problemas.append(f"{symbol}: {DESCONHECIDA}")
                ainda = self._pendentes()
                velhas = [o["client_id"] for o in ainda
                          if (utcnow() - datetime.fromisoformat(o["criada_em"])).total_seconds() > 300]
                if velhas:
                    problemas.append(f"ordens sem resultado há mais de 5 min: {velhas}")
                conhecidas = {r[0] for r in self.store.db.execute("SELECT client_id FROM tn_ordens")}
                for symbol in self._ativos():
                    for o in client.abertas(symbol):
                        cid = o.get("clientOrderId", "")
                        if cid.startswith(PREFIXO) and cid not in conhecidas:
                            problemas.append(f"ordem {cid} na corretora sem registro local")
                p = self.carteira()
                if p.positions:
                    saldos = {b["asset"]: Decimal(b["free"]) + Decimal(b["locked"]) for b in client.conta()["balances"]}
                    for symbol, qty in p.positions.items():
                        base = self.regras(symbol, client)["base"]
                        if saldos.get(base, ZERO) < qty * Decimal("0.999999"):
                            problemas.append(f"saldo de {base} na corretora ({saldos.get(base, ZERO)}) menor que a "
                                             f"posição registrada ({qty}); a Testnet pode ter sido reiniciada")
            except TestnetError as exc:
                problemas.append(("sem acesso: " if exc.credencial_invalida else "")
                                 + f"corretora indisponível na reconciliação: {exc.message}")
            except CofreIndisponivel as exc:
                problemas.append(str(exc))
            with self.store.db.transaction():
                refeita, p = self._recalcular(), self.carteira()
                # Fase 15: carteira gravada antes da regra de resíduo pode ter uma "posição" que é só resíduo não
                # negociável. Se essa é a ÚNICA diferença, a carteira refeita das execuções vale e fica registrado.
                sobra = {s: q for s, q in p.positions.items() if s not in refeita.positions}
                if (sobra and abs(refeita.cash - p.cash) <= Decimal("0.000001")
                        and {s: q for s, q in p.positions.items() if s in refeita.positions} == refeita.positions
                        and all(self._poeira(s, q, p.avg_cost.get(s, ZERO)) for s, q in sobra.items())):
                    for s_, q_ in sobra.items():
                        for tabela in (p.positions, p.avg_cost, p.protection, p.entry_id):
                            tabela.pop(s_, None)
                    self._salvar(p)
                    resolvidas.append(f"resíduo não negociável retirado da posição gerida: {', '.join(f'{k} {v}' for k, v in sobra.items())}")
                if refeita.positions != p.positions or abs(refeita.cash - p.cash) > Decimal("0.000001"):
                    problemas.append("carteira gerida não confere com as execuções registradas")
            rede = problemas and all("indisponível" in x for x in problemas)
            resultado = {"ok": not problemas, "at": utcnow().isoformat(), "problemas": problemas,
                         "resolvidas": resolvidas, "pendentes": len(self._pendentes())}
            self.store.put("reconciliacao", resultado)
            if problemas and not rede and not self.parada:
                self.parar("divergência na reconciliação: " + "; ".join(problemas)[:400])
            if problemas or resolvidas:
                self.registrar("testnet_reconciliacao", resultado)
            return resultado

    def parada_emergencia(self, por: str, liquidar: bool = False) -> dict:
        """Para a conta já: bloqueia compras e cancela as ordens abertas do Palácio. Com liquidar, vende o gerido."""
        self.parar("parada de emergência", por)
        canceladas, erros = [], []
        if self.conectada:
            try:
                client = self.cliente()
                for symbol in self._ativos():
                    try:  # falha num ativo não deixa os outros sem cancelamento
                        for o in client.abertas(symbol):
                            if o.get("clientOrderId", "").startswith(PREFIXO):
                                client.cancelar(symbol, o["clientOrderId"])
                                canceladas.append(o["clientOrderId"])
                    except TestnetError as exc:
                        erros.append(f"{symbol}: {exc}")
            except (TestnetError, CofreIndisponivel) as exc:
                erros.append(str(exc))
        if liquidar:
            self.store.put("liquidar", True)
            self.store.put("liquidar_desde", utcnow().isoformat())
        for symbol in sorted({o["symbol"] for o in self._pendentes()}):
            erros.append(f"{symbol}: ordem em envio ou sem resultado; pode executar depois desta resposta")
        for symbol in sorted({p["symbol"] for p in self.a_conciliar()}):
            erros.append(f"{symbol}: {DESCONHECIDA}")
        self.registrar("testnet_parada_emergencia", {"por": por, "liquidar": liquidar, "canceladas": canceladas,
                                                     "erros": erros})
        return {"parada": True, "canceladas": canceladas, "liquidar": liquidar, "erros": erros}

    def retomar(self, por: str) -> dict:
        if self.em_recuperacao:
            raise ValueError("não é possível retomar: " + RECUPERACAO)
        antes = self.store.get("parada_seq", 0)
        r = self.reconciliar(idade_min=0)
        if not r["ok"]:
            raise ValueError("não é possível retomar: " + "; ".join(r["problemas"]))
        with self.store.db.transaction():
            if self.store.get("parada_seq", 0) != antes:
                raise ValueError("chegou uma nova parada enquanto conferia; nada foi retomado")
            self.store.put("halt", False)
            self.store.put("halt_motivo", "")
            self.store.put("liquidar", False)
            self.registrar("testnet_retomada", {"por": por})
        return {"parada": False, "reconciliacao": r}

    def resumo(self) -> dict:
        info = self.store.get("credencial_info") or {}
        conectada = self.conectada
        return {"ambiente": "testnet", "dinheiro_real": False, "saque": "bloqueado",
                "conectada": conectada, "chave_mascarada": info.get("chave_mascarada") if conectada else None,
                "conectada_em": info.get("conectada_em") if conectada else None,
                "saque_reportado_pela_corretora": info.get("saque_reportado_pela_corretora") if conectada else None,
                "automatico": self.automatico, "parada": self.parada, "parada_sistema": bool(self.parada_global()), "motivo_parada": self.store.get("halt_motivo") or None,
                "liquidando": bool(self.store.get("liquidar", False)),
                "protecao_falhando": self.store.get("protecao_falhando") or {},
                "a_conciliar": self.a_conciliar(), **self.estado(),
                "reconciliacao": self.store.get("reconciliacao"),
                "pendentes": len(self._pendentes()),
                "limites": {**self.limites().model_dump(mode="json"), "capital_usdt": str(self.capital()),
                            "max_ordem_usdt": str(self.max_ordem())}}


class ContasTestnet:
    """Todas as contas de Testnet. Disponível só com a chave mestra do cofre (falha fechada)."""

    def __init__(self, pasta: Path, oficiais: RiskLimits, cofre: Cofre | None, transport=http, clock=None,
                 motivo: str = "", parada_global: Callable[[], bool] = lambda: False):
        self.parada_global = parada_global
        self.pasta, self.oficiais, self.cofre, self._transport, self._clock = pasta, oficiais, cofre, transport, clock
        self.motivo = motivo or ("" if cofre else "PALACIO_CREDENCIAIS_CHAVE ausente")
        self.pasta.mkdir(parents=True, exist_ok=True)
        self._abertas: dict[str, ContaTestnet] = {}
        self._lock = threading.RLock()
        kw = {"clock": clock} if clock else {}
        self.publico = TestnetClient(transport=transport, **kw)
        self.ilegiveis: set[str] = set()

    @classmethod
    def do_ambiente(cls, pasta: Path, oficiais: RiskLimits, env, transport=http,
                    parada_global: Callable[[], bool] = lambda: False) -> "ContasTestnet":
        try:
            cofre, motivo = Cofre.do_ambiente(env), ""
        except CofreIndisponivel as exc:
            cofre, motivo = None, str(exc)
        return cls(pasta, oficiais, cofre, transport, motivo=motivo, parada_global=parada_global)

    @property
    def disponivel(self) -> bool:
        return self.cofre is not None

    def de(self, user_id: str) -> ContaTestnet:
        if user_id in ("servico", "anonimo", "sistema", ""):
            raise PermissionError("a Testnet é individual: use uma conta pessoal")
        return self._abrir(chave(user_id))

    def _abrir(self, k: str) -> ContaTestnet:
        with self._lock:
            if k not in self._abertas:
                self._abertas[k] = ContaTestnet(self.pasta / f"{k}.db", k, self.oficiais, self.cofre,
                                                self._transport, self._clock, lambda: self.parada_global())
            return self._abertas[k]

    def todas(self) -> list[ContaTestnet]:
        for f in sorted(self.pasta.glob("*.db")):
            try:  # um banco ilegível não pode desligar a proteção das outras contas
                self._abrir(f.stem)
                self.ilegiveis.discard(f.stem)
            except Exception:
                self.ilegiveis.add(f.stem)
                log.exception("conta da Testnet ilegível: %s", f.name)
        with self._lock:
            return list(self._abertas.values())

    def cotacao(self, symbol: str, volatilidade: Decimal | None = None) -> Quote:
        """Preço da própria Testnet (é nela que a ordem executa)."""
        return Quote(symbol=symbol, price=Decimal(self.publico.preco(symbol)), volatility_pct=volatilidade,
                     observed_at=utcnow(), source="binance spot testnet")

    def replicar(self, decision: Decision, quotes: Mapping[str, Quote], now: datetime,
                 equity_sistema: Decimal, parado=lambda: False) -> list[dict]:
        """Decisão do conselho → cada conta conectada com execução automática ligada."""
        if not self.disponivel or decision.action not in (Action.BUY, Action.SELL, Action.CLOSE):
            return []
        contas = [c for c in self.todas() if c.conectada and c.automatico]
        if not contas:
            return []
        base = quotes.get(decision.symbol)
        try:
            quote = self.cotacao(decision.symbol, base.volatility_pct if base else None)
        except TestnetError as exc:
            log.warning("Testnet sem cotação: %s", exc.message)
            return []
        out = []
        for conta in contas:
            try:
                escala = None
                if decision.action is Action.BUY:
                    if not equity_sistema:
                        continue
                    eq = conta.equity({s: quote.price for s in [decision.symbol]}) or conta.carteira().cash
                    escala = eq / equity_sistema
                out.append(conta.executar(decision, quote, now, "conselho", escala, parado))
            except Exception:  # uma conta com problema não impede as outras
                log.exception("falha ao executar a decisão numa conta da Testnet")
        return out

    def vigiar(self, volatilidade: Mapping[str, Decimal | None] | None = None) -> None:
        contas = [c for c in self.todas() if c.conectada]
        simbolos = sorted({s for c in contas for s in c.carteira().positions})
        quotes = {}
        for s in simbolos:
            try:
                quotes[s] = self.cotacao(s, (volatilidade or {}).get(s))
            except TestnetError:
                log.warning("Testnet sem cotação de %s; proteção desta posição aguarda", s)
        now = utcnow()
        for conta in contas:
            try:
                conta.vigiar(quotes, now)
            except Exception:
                log.exception("falha na vigilância de uma conta da Testnet")

    def reconciliar_todas(self) -> dict:
        r = {"contas": 0, "paradas": 0, "divergentes": 0, "pendentes": 0, "automaticas": 0}
        for conta in self.todas():
            if not conta.conectada:
                continue
            r["contas"] += 1
            try:
                res = conta.reconciliar()
            except Exception:
                log.exception("falha na reconciliação de uma conta da Testnet")
                res = {"ok": False, "pendentes": 0}
            r["divergentes"] += not res["ok"]
            r["pendentes"] += res.get("pendentes", 0)
            r["paradas"] += conta.parada
            r["automaticas"] += conta.automatico
        if self.ilegiveis:
            r["ilegiveis"] = len(self.ilegiveis)
        falhando = sum(len(c.store.get("protecao_falhando") or {}) for c in self.todas())
        if falhando:
            r["protecoes_falhando"] = falhando
        return r
