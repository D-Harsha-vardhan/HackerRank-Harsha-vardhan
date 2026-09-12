from datetime import date
from decimal import Decimal

from src.extraction import ExtractedFact
from src.ledger import FACT_OVERRIDE_CONFIDENCE_THRESHOLD, last_fact_merge_audit, merge_extracted_facts
from src.models import FinancialEvent


def event(status: str = "pending", amount: str = "100") -> FinancialEvent:
    return FinancialEvent(
        event_id="event_1", user_id="user_1", event_type="expense", description="Bill",
        category="utilities", direction="debit", amount=Decimal(amount), currency="INR",
        event_date=date(2026, 1, 1), settlement_date=date(2026, 1, 2), status=status,
        linked_event_id=None, flexibility="fixed", minimum_allowed_amount=None,
    )


def fact(kind: str, *, confidence: float = 0.9, value=None) -> ExtractedFact:
    return ExtractedFact("event", "event_1", kind, value, None, confidence, f"message_{kind}")


def test_confirm_fact_makes_pending_event_confirmed():
    merged = merge_extracted_facts([event()], [fact("confirm")])
    assert merged[0].status == "scheduled"
    assert "message_confirm" in last_fact_merge_audit()[("event", "event_1")].applied_fact_ids


def test_cancellation_of_already_cancelled_event_is_no_op():
    merged = merge_extracted_facts([event(status="cancelled")], [fact("cancel")])
    assert merged[0].status == "cancelled"
    assert "message_cancel" in last_fact_merge_audit()[("event", "event_1")].ignored_fact_ids


def test_low_confidence_amend_does_not_override_confirmed_amount():
    merged = merge_extracted_facts([event(status="settled", amount="100")], [fact("amend", confidence=FACT_OVERRIDE_CONFIDENCE_THRESHOLD - 0.01, value=999)])
    assert merged[0].amount == Decimal("100")
    assert "message_amend" in last_fact_merge_audit()[("event", "event_1")].low_confidence_fact_ids
