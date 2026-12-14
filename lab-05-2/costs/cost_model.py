"""Modelo unificado de custos — Quant Research Lab, Fase 05.2 (W3).

Um único modelo de custos para simulação, backtest, scorecard,
Quant Arena e avaliação de agentes. Substitui (sem apagar) os três
modelos divergentes encontrados na auditoria estática da Fase 05
(LOSS_INVESTIGATION.md H5/H7/H18/H19/H26):

- simulação (broker.py): taxa 0,1% + slippage 0,05% por perna, sem spread;
- backtest (engine.py): taxa 0,1% + slippage 0,05% + metade do spread
  (0,01%) por lado, com teto de 1% do volume do candle;
- scorecard (evaluation.py): retorno BRUTO, sem custos.

Com este modelo, os três passam a usar os mesmos parâmetros e a mesma
decomposição; a diferença restante entre motores passa a ser explícita
(preço de execução, stop/take, risco) e não mais um custo escondido.

Convenções (fixas, documentadas em COST_MODEL.md):
- Todo custo é função do valor nocional da perna (exceto o custo
  computacional, que é fixo em USDT por perna e 0 por defeito).
- ``pnl_gross`` de um trade = variação de preço sobre o capital
  investido (sem custos). ``pnl_net = pnl_gross - custo_total``.
- Invariante de reconciliação (testado em test_costs.py):
  ``equity_final - equity_inicial == soma(pnl_net)``
  e, equivalentemente,
  ``equity_final - equity_inicial == soma(pnl_gross) - soma(custos)``.
  O teste FALHA se o invariante não fechar (tolerância 1e-6 relativa).

Python puro, stdlib apenas. Sem rede, sem credenciais, sem dinheiro real.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# Padrões herdados da arena da Fase 05 / do backend auditado:
# taxa 0,1% + slippage 0,05% por perna (broker.py / arena.py).
DEFAULT_FEE_RATE = 0.001
DEFAULT_SLIPPAGE_RATE = 0.0005
# Metade do spread: o backtest usa spread total de 0,02% (0,01% por lado).
DEFAULT_HALF_SPREAD_RATE = 0.0001
# Teto de liquidez do backtest: 1% do volume do candle por execução.
DEFAULT_MAX_VOLUME_FRACTION = 0.01


@dataclass(frozen=True)
class CostModel:
    """Parâmetros únicos de custo. Uma instância = uma configuração.

    fee_rate: taxa de corretagem por perna, fração do nocional.
    slippage_rate: slippage por perna, fração do nocional.
    half_spread_rate: metade do spread (custo de atravessar o livro)
        por perna, fração do nocional. 0 = mercado sem spread modelado
        (comportamento da simulação original).
    impact_coeff: coeficiente de impacto de liquidez. O impacto por
        perna é ``impact_coeff * participacao``, onde participacao =
        quantidade negociada / volume do candle (0..1). 0 = sem impacto
        (comportamento original). Ex.: impact_coeff=0,01 e participação
        de 10% -> impacto de 0,1% do nocional naquela perna.
    max_volume_fraction: teto de liquidez por execução, fração do
        volume do candle. Execuções acima do teto são parciais
        (ver engine_v2). None = sem teto.
    compute_cost_per_leg: custo computacional (ex.: inferência de IA,
        chamadas de API) em USDT por perna executada. Parâmetro
        explícito, 0 por defeito, documentado: só deve ser diferente
        de zero quando houver medição real do custo computacional;
        nunca inventar um valor.
    """

    fee_rate: float = DEFAULT_FEE_RATE
    slippage_rate: float = DEFAULT_SLIPPAGE_RATE
    half_spread_rate: float = DEFAULT_HALF_SPREAD_RATE
    impact_coeff: float = 0.0
    max_volume_fraction: float | None = DEFAULT_MAX_VOLUME_FRACTION
    compute_cost_per_leg: float = 0.0

    def __post_init__(self) -> None:
        for name in ("fee_rate", "slippage_rate", "half_spread_rate",
                     "impact_coeff", "compute_cost_per_leg"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} deve ser >= 0")
        if self.max_volume_fraction is not None and not (
            0 < self.max_volume_fraction <= 1
        ):
            raise ValueError("max_volume_fraction deve estar em (0, 1]")

    # -- configurações nomeadas (reproduzem os motores antigos) --------
    @classmethod
    def arena_v1(cls) -> "CostModel":
        """Custos da arena da Fase 05: taxa + slippage, sem spread,
        sem impacto, sem teto de volume, sem custo computacional."""
        return cls(half_spread_rate=0.0, impact_coeff=0.0,
                   max_volume_fraction=None, compute_cost_per_leg=0.0)

    @classmethod
    def simulation(cls) -> "CostModel":
        """Custos da simulação auditada (broker.py): igual à arena v1."""
        return cls.arena_v1()

    @classmethod
    def backtest(cls) -> "CostModel":
        """Custos do backtest auditado (engine.py): taxa + slippage +
        metade do spread, com teto de 1% do volume."""
        return cls()

    @classmethod
    def full(cls) -> "CostModel":
        """Modelo completo: todos os componentes ligados (impacto com
        coeficiente de exemplo 0,01 — valor de exemplo, não calibrado;
        calibrar contra execução real antes de usar como referência)."""
        return cls(impact_coeff=0.01)


@dataclass
class LegCost:
    """Decomposição do custo de UMA perna (compra ou venda)."""

    notional: float
    fee: float = 0.0
    slippage: float = 0.0
    spread: float = 0.0
    impact: float = 0.0
    compute: float = 0.0

    @property
    def total(self) -> float:
        return self.fee + self.slippage + self.spread + self.impact + self.compute

    def as_dict(self) -> dict:
        return {
            "notional": self.notional,
            "fee": self.fee,
            "slippage": self.slippage,
            "spread": self.spread,
            "impact": self.impact,
            "compute": self.compute,
            "total": self.total,
        }


def leg_cost(model: CostModel, notional: float,
             participation: float = 0.0) -> LegCost:
    """Custo de uma perna sobre ``notional`` (USDT).

    participation: fração do volume do candle negociada nesta perna
    (quantidade / volume). Só afeta o impacto; 0 quando não há volume.
    """
    if notional < 0:
        raise ValueError("notional deve ser >= 0")
    if not 0.0 <= participation <= 1.0:
        raise ValueError("participation deve estar em [0, 1]")
    impact_rate = model.impact_coeff * participation
    return LegCost(
        notional=notional,
        fee=notional * model.fee_rate,
        slippage=notional * model.slippage_rate,
        spread=notional * model.half_spread_rate,
        impact=notional * impact_rate,
        compute=model.compute_cost_per_leg,
    )


def round_trip_cost(buy: LegCost, sell: LegCost) -> float:
    """Custo total de um trade completo (compra + venda)."""
    return buy.total + sell.total


def reconcile(equity_initial: float, equity_final: float,
              pnl_gross: list[float], costs: list[float],
              tol: float = 1e-6) -> dict:
    """Verifica o invariante de reconciliação do PnL.

    Retorna dict com os dois lados da igualdade, a diferença e se o
    invariante fecha dentro de ``tol`` (relativa ao capital inicial).
    Não levanta exceção: quem decide falhar é o teste que chama isto.
    """
    lhs = equity_final - equity_initial
    rhs_net = sum(pnl_gross) - sum(costs)
    diff = lhs - rhs_net
    ok = abs(diff) <= tol * max(1.0, abs(equity_initial))
    return {
        "equity_change": lhs,
        "sum_pnl_gross_minus_costs": rhs_net,
        "diff": diff,
        "ok": ok,
    }
