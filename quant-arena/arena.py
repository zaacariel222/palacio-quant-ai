"""Motor da Quant Arena — Palácio Quant AI / QUANT RESEARCH LAB.

Carteira virtual independente de 10.000 USDT por experimento.
Mesmas condições e mesmos dados para todos os participantes.

Regras de execução (deliberadamente simples e explícitas):
- Capital inicial: 10.000 USDT (``INITIAL_CAPITAL``). Todo experimento
  começa do mesmo valor, sem aportes nem retiradas.
- Posição: 0 (caixa) ou 1 (100% do capital comprado). Sem alavancagem,
  sem short, sem fracionamento parcial nesta versão.
- O sinal do período ``i`` é executado no preço de fechamento do
  período ``i+1`` (execução no período seguinte) — nunca no mesmo
  preço que gerou o sinal, para não haver look-ahead.
- Custos por virada de posição (compra ou venda): taxa (``fee_rate``)
  + slippage (``slippage_rate``), ambos como fração do valor negociado,
  configuráveis. Padrão: taxa 0,1% e slippage 0,05% por operação.
- O caixa não rende: retorno 0 enquanto fora do mercado. Não inventar
  rendimento de caixa.
- Cada trade (ida e volta completa) é registrado com resultado líquido
  em USDT, já descontados os custos das duas pernas. O PnL de um trade
  é (caixa após a venda) - (caixa antes da compra).

Uso:
    from arena import Arena
    result = Arena(prices, fee_rate=0.001, slippage_rate=0.0005).run(signals)
    result["metrics"]  # dict de metrics.summarize(...)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from metrics import summarize

INITIAL_CAPITAL = 10_000.0
DEFAULT_FEE_RATE = 0.001  # 0,1% por operação
DEFAULT_SLIPPAGE_RATE = 0.0005  # 0,05% por operação


@dataclass
class Trade:
    """Um trade completo (compra -> venda), com resultado líquido em USDT."""

    entry_index: int
    exit_index: int
    entry_price: float
    exit_price: float
    pnl: float  # líquido, já com custos das duas pernas
    cost: float  # custos totais do trade (compra + venda)


@dataclass
class Arena:
    prices: list[float]
    fee_rate: float = DEFAULT_FEE_RATE
    slippage_rate: float = DEFAULT_SLIPPAGE_RATE
    initial_capital: float = INITIAL_CAPITAL
    trades: list[Trade] = field(default_factory=list, init=False)
    equity: list[float] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        if not self.prices:
            raise ValueError("prices vazia")
        if any(p <= 0 for p in self.prices):
            raise ValueError("todos os preços devem ser > 0")
        if self.fee_rate < 0 or self.slippage_rate < 0:
            raise ValueError("fee_rate e slippage_rate devem ser >= 0")
        if self.initial_capital <= 0:
            raise ValueError("initial_capital deve ser > 0")

    def _cost(self, notional: float) -> float:
        return notional * (self.fee_rate + self.slippage_rate)

    def run(self, signals: list[int]) -> dict:
        """Executa a série de sinais e retorna equity, trades e métricas.

        ``signals`` tem o mesmo comprimento de ``prices``; valores
        válidos são 0 ou 1. A posição desejada em ``i`` é executada no
        preço de ``i+1``; o último sinal não tem período seguinte para
        executar e é ignorado na execução. Uma posição ainda aberta no
        fim é liquidada ao preço final (com o custo normal de venda)
        para fechar o experimento e registrar o trade.
        """
        if len(signals) != len(self.prices):
            raise ValueError("signals deve ter o mesmo comprimento de prices")
        if any(s not in (0, 1) for s in signals):
            raise ValueError("signals devem ser 0 ou 1")

        self.trades = []
        self.equity = []

        cash = self.initial_capital
        units = 0.0
        position = 0
        entry_index: int | None = None
        entry_price: float | None = None
        entry_cost = 0.0
        capital_before_entry = 0.0

        # Equity no período 0: capital inicial (nenhuma execução ainda).
        self.equity.append(cash)

        for i in range(len(self.prices) - 1):
            desired = signals[i]
            exec_price = self.prices[i + 1]
            if desired != position:
                if desired == 1:
                    # Compra: aplica todo o caixa, menos o custo da compra.
                    capital_before_entry = cash
                    entry_cost = self._cost(cash)
                    investable = cash - entry_cost
                    units = investable / exec_price
                    cash = 0.0
                    position = 1
                    entry_index = i + 1
                    entry_price = exec_price
                else:
                    # Venda: liquida tudo, menos o custo da venda.
                    proceeds = units * exec_price
                    exit_cost = self._cost(proceeds)
                    cash = proceeds - exit_cost
                    units = 0.0
                    position = 0
                    assert entry_index is not None and entry_price is not None
                    self.trades.append(
                        Trade(
                            entry_index=entry_index,
                            exit_index=i + 1,
                            entry_price=entry_price,
                            exit_price=exec_price,
                            pnl=cash - capital_before_entry,
                            cost=entry_cost + exit_cost,
                        )
                    )
                    entry_index = None
                    entry_price = None
                    entry_cost = 0.0
            # Marca a equity a mercado no fechamento do período i+1.
            self.equity.append(cash + units * exec_price)

        # Posição ainda aberta no fim: liquida ao preço final (com o
        # custo normal de venda) e ajusta a equity final por esse custo.
        if position == 1:
            assert entry_index is not None and entry_price is not None
            exit_price = self.prices[-1]
            proceeds = units * exit_price
            exit_cost = self._cost(proceeds)
            final_cash = proceeds - exit_cost
            self.trades.append(
                Trade(
                    entry_index=entry_index,
                    exit_index=len(self.prices) - 1,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    pnl=final_cash - capital_before_entry,
                    cost=entry_cost + exit_cost,
                )
            )
            self.equity[-1] = final_cash

        trade_pnls = [t.pnl for t in self.trades]
        return {
            "equity": list(self.equity),
            "trades": list(self.trades),
            "trade_pnls": trade_pnls,
            "metrics": summarize(self.equity, trade_pnls),
            "initial_capital": self.initial_capital,
            "fee_rate": self.fee_rate,
            "slippage_rate": self.slippage_rate,
        }
