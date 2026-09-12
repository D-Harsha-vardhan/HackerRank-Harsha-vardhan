from datetime import date
from decimal import Decimal

from src.ledger import last_chain_audit, resolve_chains
from src.models import FinancialEvent


def event(event_id: str, *, amount: str, status: str, linked_event_id: str | None = None, direction: str = "debit", event_date: date = date(2026, 1, 1)) -> FinancialEvent:
    return FinancialEvent(
        event_id=event_id, user_id="user_01", event_type="expense", description=event_id,
        category="shopping", direction=direction, amount=Decimal(amount), currency="INR",
        event_date=event_date, settlement_date=event_date, status=status,
        linked_event_id=linked_event_id, flexibility="fixed", minimum_allowed_amount=None,
    )


def test_cancelled_charge_has_no_effective_expense():
    original = event("charge_1", amount="100", status="settled")
    cancellation = event("cancel_1", amount="100", status="cancelled", linked_event_id="charge_1", event_date=date(2026, 1, 2))

    assert resolve_chains([original, cancellation]) == []
    audit = last_chain_audit()["charge_1"]
    assert audit.effective_event is None
    assert "cancellation" in audit.reason


def test_settled_amount_beats_later_estimate():
    settled = event("purchase_1", amount="125", status="settled")
    estimate = event("estimate_1", amount="175", status="unrealized", linked_event_id="purchase_1", event_date=date(2026, 1, 2))

    assert resolve_chains([settled, estimate]) == [settled]
    assert "settled record takes precedence" in last_chain_audit()["purchase_1"].reason


def test_equal_priority_debits_choose_higher_expense_conservatively():
    lower = event("pending_1", amount="80", status="pending")
    higher = event("pending_2", amount="120", status="pending", linked_event_id="pending_1")

    assert resolve_chains([lower, higher]) == [higher]
    assert "financially safer interpretation" in last_chain_audit()["pending_1"].reason
