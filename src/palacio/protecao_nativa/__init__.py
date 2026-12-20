"""EXPERIMENTAL e ISOLADO: stop-loss guardado na corretora, convivendo com um vendedor local.

Não é usado por nenhum outro módulo e não fala com rede: a corretora e o diário são injetados.
Só foi exercitado com corretora falsa (docs/finalizacao/PROTECAO_NATIVA.md).

Regra central: no máximo UMA ordem de venda nossa pode estar viva. Só se envia outra depois que a
corretora mostrou a anterior em estado final (ou a recusou com certeza). Resultado desconhecido fica
pendente e bloqueia; nada é reenviado.

Contratos injetados:
  Corretora.enviar(cid, qtd, stop, limite) -> Ordem   stop=None: MARKET; limite=None: STOP_LOSS;
                                                      senão STOP_LOSS_LIMIT (GTC). Sempre SELL.
  Corretora.consultar(cid) -> Ordem | None            None = a consulta não achou (-2013), que NÃO prova
                                                      que o pedido não chegou nem que não vai chegar.
  Corretora.cancelar(cid) -> Ordem
  Erros: Recusada só quando é certo que o pedido não teve efeito. Timeout, 5xx, -1006, -1007 e
  "Duplicate order sent" são Desconhecido.
  Diario.ler() -> (versao, dict) ; Diario.gravar(versao_lida, dict) levanta Conflito se outro gravou.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal

FINAIS = ("FILLED", "CANCELED", "EXPIRED", "EXPIRED_IN_MATCH", "REJECTED")

# estados
LIVRE = "livre"              # sem ordem nossa viva: pode enviar (posição SEM proteção na corretora)
ENVIANDO = "enviando_stop"   # stop enviado (ou prestes a), sem confirmação
PROTEGIDA = "protegida"      # stop visto aberto na corretora
CANCELANDO = "cancelando"    # cancelamento pedido e ainda não confirmado
VENDENDO = "vendendo"        # venda local a mercado sem estado final
ENCERRADA = "encerrada"      # quantidade toda vendida
BLOQUEADA = "bloqueada"      # contradição: só um humano resolve


class Recusada(Exception):
    """A corretora com certeza não fez nada."""


class Desconhecido(Exception):
    """Não se sabe se o pedido foi (ou será) processado."""


class Conflito(RuntimeError):
    """Outro processo alterou o diário."""


@dataclass(frozen=True)
class Ordem:
    status: str
    executado: Decimal = Decimal(0)


@dataclass
class Registro:
    posicao: str
    quantidade: Decimal            # quantidade a proteger (líquida de comissão)
    estado: str = LIVRE
    seq: int = 0
    cid: str | None = None         # única ordem que pode estar viva
    stop: Decimal | None = None
    limite: Decimal | None = None
    vendido: Decimal = Decimal(0)  # soma das ordens já encerradas
    parcial: Decimal = Decimal(0)  # executado já visto na ordem viva (nunca diminui)
    alerta: str = ""

    @property
    def restante(self) -> Decimal:
        return self.quantidade - self.vendido - self.parcial


class Protecao:
    def __init__(self, corretora, diario):
        self.corretora, self.diario = corretora, diario
        self._versao, dados = diario.ler()
        self.r = Registro(**dados)

    # ---- diário ----
    def _ler(self) -> None:
        self._versao, dados = self.diario.ler()
        self.r = Registro(**dados)

    def _gravar(self) -> None:
        self._versao = self.diario.gravar(self._versao, asdict(self.r))

    # ---- núcleo ----
    def _aplicar(self, ordem: Ordem) -> None:
        """Incorpora o que a corretora mostrou sobre a ordem viva."""
        r = self.r
        r.parcial = max(r.parcial, ordem.executado)
        if r.restante < 0:
            r.estado, r.alerta = BLOQUEADA, "executado maior que a posição"
        elif ordem.status in FINAIS:
            r.vendido, r.parcial, r.cid = r.vendido + r.parcial, Decimal(0), None
            r.estado = LIVRE if r.restante else ENCERRADA
            r.alerta = "" if r.estado == ENCERRADA or ordem.status == "CANCELED" \
                else f"ordem terminou {ordem.status} com {r.restante} sem vender"
        else:  # aberta: consulta atrasada não desfaz um cancelamento pedido
            if r.estado == ENVIANDO:
                r.estado = PROTEGIDA
            r.alerta = ""
        self._gravar()

    def _enviar(self, pendente: str, stop: Decimal | None, limite: Decimal | None) -> None:
        r = self.r
        cid = f"pn-{r.posicao}-{r.seq + 1}"
        # diário restaurado de cópia antiga repetiria o número; a Binance aceita reusar ID de ordem já encerrada
        try:
            existente = self.corretora.consultar(cid)
        except (Recusada, Desconhecido) as exc:
            r.alerta = f"nada enviado, consulta prévia falhou: {exc}"
            return self._gravar()
        if existente is not None:
            r.estado, r.alerta = BLOQUEADA, f"{cid} já existe na corretora: diário atrasado"
            return self._gravar()
        r.seq, r.cid, r.estado, r.stop, r.limite, r.alerta = r.seq + 1, cid, pendente, stop, limite, ""
        self._gravar()  # antes do envio: se cair aqui, fica pendente, nunca é reenviado
        try:
            ordem = self.corretora.enviar(cid, r.restante, stop, limite)
        except Recusada as exc:
            r.estado, r.cid, r.alerta = LIVRE, None, f"recusada: {exc}"
            return self._gravar()
        except Desconhecido as exc:
            r.alerta = f"envio sem resposta: {exc}"
            return self._gravar()
        self._aplicar(ordem)

    def _liberar(self) -> bool:
        """Cancela o stop e só devolve True com o estado final confirmado pela corretora."""
        r = self.r
        if r.estado in (PROTEGIDA, CANCELANDO):
            r.estado = CANCELANDO
            self._gravar()
            try:
                self._aplicar(self.corretora.cancelar(r.cid))  # repetir cancelamento não vende nada
            except (Recusada, Desconhecido) as exc:
                r.alerta = f"cancelamento não confirmado: {exc}"
                self._gravar()
                self._consultar()  # recusa pode significar "já executou"
        return r.estado == LIVRE

    def _consultar(self) -> None:
        r = self.r
        try:
            ordem = self.corretora.consultar(r.cid)
        except (Recusada, Desconhecido) as exc:
            ordem, r.alerta = None, f"consulta falhou: {exc}"
        else:
            if ordem is None:
                r.alerta = f"corretora não mostra {r.cid}: atraso, pedido perdido ou Testnet zerada"
        if ordem is None:
            self._gravar()
        else:
            self._aplicar(ordem)

    # ---- operações ----
    def reconciliar(self, preco: Decimal | None = None) -> str:
        """Uso no ciclo normal e no reinício. Só consulta: nunca envia nem cancela."""
        self._ler()
        r = self.r
        if r.cid and r.estado != BLOQUEADA:
            self._consultar()
            if preco is not None and r.estado == PROTEGIDA and preco <= r.stop:
                r.alerta = "stop atingido e ordem ainda aberta (limite sem liquidez ou consulta atrasada)"
                self._gravar()
        return r.estado

    def proteger(self, stop: Decimal, limite: Decimal | None = None) -> str:
        """Cria o stop na corretora; se já houver outro, substitui (cancela, confirma, cria)."""
        self._ler()
        if self.r.estado == LIVRE or self._liberar():
            self._enviar(ENVIANDO, stop, limite)
        return self.r.estado

    def vender_local(self) -> str:
        """Saída a mercado pelo vendedor local, somente sem stop vivo."""
        self._ler()
        if self.r.estado == LIVRE or self._liberar():
            self._enviar(VENDENDO, None, None)
        return self.r.estado
