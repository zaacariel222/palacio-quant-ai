"""Motor da arena v2 — Quant Research Lab, Fase 05.2 (W3).

ESCOLHA DE ADAPTAÇÃO (registrada conforme a tarefa):
- Os arquivos da Fase 05 em ``quant-arena/`` NÃO foram editados.
  São a linha de base congelada da Fase 05 (31 testes, OK).
- Este motor é uma NOVA VERSÃO VERSIONADA (v2): cópia documentada da
  lógica de ``quant-arena/arena.py`` (mesma regra de execução: o sinal
  do período ``i`` executa no preço de fechamento de ``i+1``; posição
  ainda aberta no fim é liquidada ao preço final), estendida com o
  ``CostModel`` unificado de ``cost_model.py``:
  taxa + slippage + metade do spread + impacto de liquidez +
  custo computacional explícito, e execuções parciais por teto de volume.
- As ESTRATÉGIAS da Fase 05 são reutilizadas sem cópia: ``adapter.py``
  importa ``quant-arena/strategies.py`` por caminho e roda os sinais
  neste motor. Só o motor foi versionado; as estratégias não.

Diferenças face à v1 (todas intencionais e testadas):
1. Custos decompostos por componente (fee/slippage/spread/impact/compute)
   em cada perna; v1 somava taxa+slippage num único número.
2. Teto de liquidez: com ``volumes`` informados e
   ``max_volume_fraction`` definido, uma compra/venda acima do teto
   executa só até o teto (execução parcial); o restante fica em caixa
   (compra) ou em posição (venda) e pode ser executado nos períodos
   seguintes, se o sinal persistir. Sem volumes, não há teto.
3. Cada trade registra ``pnl_gross`` (variação de preço sobre o capital
   investido) e ``pnl_net = pnl_gross - custos``; v1 registrava só o
   líquido. O invariante de reconciliação é verificável nas duas formas:
   ``equity_final - equity_inicial == soma(pnl_net)``
   ``== soma(pnl_gross) - soma(custos)`` (para runs totalmente liquidados).
4. Livro de fills (``fills``): uma entrada por perna executada, com
   decomposição de custos — é a fonte única para reconciliar PnL,
   como pede H10/LOSS_INVESTIGATION §7.

Contabilidade de uma perna de compra (exata, sem arredondamento):
  N = caixa comprometido na perna; r = fee+slippage+half_spread+impact;
  custo = N*r + compute; unidades = (N - custo) / preço.
  Sem teto, N = todo o caixa. Com teto, N é o valor que compra
  exatamente ``max_qty`` unidades, se couber no caixa.
Contabilidade de uma perna de venda:
  bruto = qty * preço; custo = bruto*r + compute;
  caixa += bruto - custo.

Python puro, stdlib apenas. Sem rede, sem credenciais, sem dinheiro real.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cost_model import CostModel, LegCost, leg_cost

INITIAL_CAPITAL = 10_000.0


@dataclass
class Fill:
    """Uma perna executada (compra ou venda), com custos decompostos."""

    index: int
    side: str  # "buy" | "sell"
    price: float
    qty: float
    notional: float  # compra: caixa efetivamente gasto (qty*preço+custo);
                     # venda: bruto (qty*preço), antes de custos
    cost: LegCost
    partial: bool = False

    def as_dict(self) -> dict:
        d = self.cost.as_dict()
        d.update({"index": self.index, "side": self.side,
                  "price": self.price, "qty": self.qty,
                  "partial": self.partial})
        return d


@dataclass
class Trade:
    """Um trade completo (compra -> venda), com PnL bruto e líquido."""

    entry_index: int
    exit_index: int
    entry_price: float
    exit_price: float
    qty: float
    capital_before_entry: float
    pnl_gross: float  # variação de preço sobre o capital investido
    pnl_net: float    # pnl_gross - custos das duas pernas
    cost: float       # custos totais do trade (compra + venda)
    partial: bool = False


@dataclass
class ArenaV2:
    prices: list[float]
    cost_model: CostModel = field(default_factory=CostModel)
    initial_capital: float = INITIAL_CAPITAL
    volumes: list[float] | None = None
    trades: list[Trade] = field(default_factory=list, init=False)
    fills: list[Fill] = field(default_factory=list, init=False)
    equity: list[float] = field(default_factory=list, init=False)
    residual_units: float = field(default=0.0, init=False)
    """Unidades não liquidadas no fim por teto de volume (0 no caso normal)."""

    def __post_init__(self) -> None:
        if not self.prices:
            raise ValueError("prices vazia")
        if any(p <= 0 for p in self.prices):
            raise ValueError("todos os preços devem ser > 0")
        if self.initial_capital <= 0:
            raise ValueError("initial_capital deve ser > 0")
        if self.volumes is not None:
            if len(self.volumes) != len(self.prices):
                raise ValueError("volumes deve ter o mesmo comprimento de prices")
            if any(v < 0 for v in self.volumes):
                raise ValueError("volumes devem ser >= 0")

    # -- teto de liquidez -------------------------------------------------
    def _max_qty(self, index: int) -> float | None:
        if self.volumes is None or self.cost_model.max_volume_fraction is None:
            return None
        vol = self.volumes[index]
        if vol <= 0:
            return 0.0
        return self.cost_model.max_volume_fraction * vol

    def _participation(self, index: int, qty: float) -> float:
        if self.volumes is None:
            return 0.0
        vol = self.volumes[index]
        if vol <= 0:
            return 0.0
        return min(1.0, qty / vol)

    def _rate(self, index: int, qty: float) -> float:
        """Taxa proporcional total (fee+slippage+spread+impact) da perna."""
        m = self.cost_model
        return (m.fee_rate + m.slippage_rate + m.half_spread_rate
                + m.impact_coeff * self._participation(index, qty))

    # -- pernas ------------------------------------------------------------
    def _buy(self, index: int, cash: float) -> tuple[float, float, LegCost, bool, float]:
        """Executa uma compra com o caixa ``cash`` no período ``index``.

        Retorna (caixa_restante, qty_comprada, custo, partial,
        caixa_gasto). O caixa gasto é sempre ``qty*preço + custo``,
        por construção — nunca um nocional estimado.
        """
        price = self.prices[index]
        m = self.cost_model
        max_qty = self._max_qty(index)
        # Sem teto: compromete todo o caixa.
        qty_full = max(0.0, (cash - m.compute_cost_per_leg)
                       / price) if cash > m.compute_cost_per_leg else 0.0
        # Ajuste fino: o custo proporcional incide sobre o nocional N;
        # unidades = (N - N*r - compute) / preço. Resolve-se com a
        # participação estimada pela quantidade sem custo.
        rate = self._rate(index, qty_full)
        if rate >= 1.0:
            return cash, 0.0, LegCost(notional=0.0), False, 0.0
        # Forma exata: N=cash -> unidades=(cash - cash*r - compute)/preço.
        qty = (cash * (1.0 - rate) - m.compute_cost_per_leg) / price
        partial = False
        if max_qty is not None and qty > max_qty:
            partial = True
            qty = max_qty
            # N tal que (N - N*r - compute)/price = max_qty.
            rate_capped = self._rate(index, max_qty)
            notional = (max_qty * price + m.compute_cost_per_leg) \
                / (1.0 - rate_capped) if rate_capped < 1 else cash
            if notional > cash:  # não cabe no caixa: usa o caixa todo
                partial = False
                notional = cash
                qty = (cash * (1.0 - rate) - m.compute_cost_per_leg) / price
            cash_used = notional
        else:
            notional = cash
            cash_used = cash
        if qty <= 0:
            return cash, 0.0, LegCost(notional=0.0), False, 0.0
        cost = leg_cost(m, notional, self._participation(index, qty))
        # Reconciliação exata: caixa gasto = qty*preço + custo total.
        # O nocional devolvido é o caixa efetivamente gasto, não o estimado.
        cash_spent = qty * price + cost.total
        return cash - cash_spent, qty, cost, partial, cash_spent

    def _sell(self, index: int, qty: float) -> tuple[float, LegCost, bool, float]:
        """Executa uma venda de até ``qty`` unidades no período ``index``.

        Retorna (caixa_recebido_líquido, custo, partial, qty_vendida).
        """
        price = self.prices[index]
        max_qty = self._max_qty(index)
        partial = False
        if max_qty is not None and qty > max_qty:
            qty = max_qty
            partial = True
        proceeds = qty * price
        cost = leg_cost(self.cost_model, proceeds,
                        self._participation(index, qty))
        return proceeds - cost.total, cost, partial, qty

    # -- execução ---------------------------------------------------------
    def run(self, signals: list[int]) -> dict:
        """Executa os sinais; retorna equity, trades, fills e métricas.

        ``signals`` tem o mesmo comprimento de ``prices``; valores 0/1.
        O sinal de ``i`` executa no preço de ``i+1`` (sem look-ahead).
        Posição aberta no fim é liquidada ao preço final.
        """
        if len(signals) != len(self.prices):
            raise ValueError("signals deve ter o mesmo comprimento de prices")
        if any(s not in (0, 1) for s in signals):
            raise ValueError("signals devem ser 0 ou 1")

        self.trades = []
        self.fills = []
        self.equity = []
        self.residual_units = 0.0

        cash = self.initial_capital
        units = 0.0
        entry_index: int | None = None
        entry_price: float | None = None
        entry_cost = 0.0
        exit_cost = 0.0  # acumula o custo das pernas de venda (parciais incluídas)
        entry_qty = 0.0  # unidades totais compradas no round-trip
        capital_before_entry = 0.0
        entry_partial = False

        self.equity.append(cash)

        for i in range(len(self.prices) - 1):
            desired = signals[i]
            if desired == 1 and cash > 0:
                cash_before = cash
                cash, qty, cost, partial, notional = self._buy(i + 1, cash)
                if qty > 0:
                    if entry_index is None:
                        entry_index = i + 1
                        entry_price = self.prices[i + 1]
                        capital_before_entry = cash_before
                        entry_cost = 0.0
                        exit_cost = 0.0
                        entry_qty = 0.0
                        entry_partial = False
                    entry_cost += cost.total
                    entry_qty += qty
                    entry_partial = entry_partial or partial
                    units += qty
                    self.fills.append(Fill(index=i + 1, side="buy",
                                           price=self.prices[i + 1], qty=qty,
                                           notional=notional, cost=cost,
                                           partial=partial))
            elif desired == 0 and units > 0:
                received, cost, partial, sold_qty = self._sell(i + 1, units)
                cash += received
                units -= sold_qty
                exit_cost += cost.total
                self.fills.append(Fill(index=i + 1, side="sell",
                                       price=self.prices[i + 1], qty=sold_qty,
                                       notional=sold_qty * self.prices[i + 1],
                                       cost=cost, partial=partial))
                if units == 0:
                    assert entry_index is not None and entry_price is not None
                    pnl_net = cash - capital_before_entry
                    total_cost = entry_cost + exit_cost
                    self.trades.append(Trade(
                        entry_index=entry_index, exit_index=i + 1,
                        entry_price=entry_price,
                        exit_price=self.prices[i + 1],
                        qty=entry_qty, capital_before_entry=capital_before_entry,
                        pnl_gross=pnl_net + total_cost, pnl_net=pnl_net,
                        cost=total_cost, partial=entry_partial or partial))
                    entry_index = None
                    entry_price = None
                    entry_cost = 0.0
                    exit_cost = 0.0
                    entry_qty = 0.0
                    capital_before_entry = 0.0
                    entry_partial = False
            self.equity.append(cash + units * self.prices[i + 1])

        # Liquidação final de posição aberta, ao preço final.
        if units > 0:
            assert entry_index is not None and entry_price is not None
            last = len(self.prices) - 1
            received, cost, partial, sold_qty = self._sell(last, units)
            cash += received
            units -= sold_qty
            exit_cost += cost.total
            self.fills.append(Fill(index=last, side="sell",
                                   price=self.prices[last], qty=sold_qty,
                                   notional=sold_qty * self.prices[last],
                                   cost=cost, partial=partial))
            if units == 0:
                pnl_net = cash - capital_before_entry
                total_cost = entry_cost + exit_cost
                self.trades.append(Trade(
                    entry_index=entry_index, exit_index=last,
                    entry_price=entry_price, exit_price=self.prices[last],
                    qty=entry_qty, capital_before_entry=capital_before_entry,
                    pnl_gross=pnl_net + total_cost, pnl_net=pnl_net,
                    cost=total_cost, partial=entry_partial or partial))
            self.residual_units = units
            self.equity[-1] = cash + units * self.prices[last]

        return {
            "equity": list(self.equity),
            "trades": list(self.trades),
            "fills": list(self.fills),
            "trade_pnls": [t.pnl_net for t in self.trades],
            "trade_pnls_gross": [t.pnl_gross for t in self.trades],
            "total_cost": sum(t.cost for t in self.trades),
            "residual_units": self.residual_units,
            "initial_capital": self.initial_capital,
            "cost_model": self.cost_model,
        }
