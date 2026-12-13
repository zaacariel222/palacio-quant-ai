import pytest
from pydantic import ValidationError

from core.schemas import (
    DecisionType,
    FinalDecision,
    InformationType,
    RiskCheckResult,
    create_evidence,
)


def test_evidence_requires_source():
    ev = create_evidence("Fato verificado", InformationType.FACT, "fonte oficial")
    assert ev.source.name == "fonte oficial"


def test_buy_without_risk_approval_is_rejected():
    with pytest.raises(ValidationError):
        FinalDecision(decision=DecisionType.BUY, symbol="BTCUSDT", rationale="teste")


def test_buy_with_risk_approval_is_accepted():
    d = FinalDecision(
        decision=DecisionType.BUY, symbol="BTCUSDT", rationale="teste",
        risk_check=RiskCheckResult(approved=True),
        proposed_quantity=0.01, proposed_price=65000.0,
    )
    assert d.decision == DecisionType.BUY


def test_wait_needs_no_risk_approval():
    d = FinalDecision(decision=DecisionType.WAIT, rationale="evidências insuficientes")
    assert d.decision == DecisionType.WAIT
