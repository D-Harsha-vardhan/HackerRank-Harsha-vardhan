from datetime import date
from decimal import Decimal

import pytest

from src.ledger import EventClass, classify_event, configure_profiles
from src.models import FinancialEvent, FinancialProfile


def profile(user_id: str, protected: str, reduce: str | None = None, stop: str | None = None) -> FinancialProfile:
    return FinancialProfile(
        user_id=user_id, home_currency="INR", current_available_balance=Decimal("1"),
        minimum_balance_to_keep=Decimal("0"), financial_priorities="education",
        expense_categories_to_protect=protected,
        expense_categories_user_is_willing_to_reduce=reduce,
        expense_categories_user_is_willing_to_stop=stop,
        payment_methods_user_will_consider="full_payment",
    )


def event(**overrides: object) -> FinancialEvent:
    row: dict[str, object] = {
        "event_id": "fixture", "user_id": "user_01", "event_type": "expense",
        "description": "fixture", "category": "shopping", "direction": "debit",
        "amount": Decimal("1"), "currency": "INR", "event_date": date(2024, 1, 1),
        "settlement_date": date(2024, 1, 1), "status": "settled",
        "linked_event_id": None, "flexibility": "fixed", "minimum_allowed_amount": None,
    }
    row.update(overrides)
    return FinancialEvent(**row)


@pytest.fixture(autouse=True)
def configured_profiles():
    configure_profiles([
        profile("user_01", "rent|education|groceries|debt_repayment", "dining", "delivery_membership"),
        profile("user_03", "rent|utilities|groceries", "streaming|shopping", "streaming|cloud_storage"),
        profile("user_16", "rent|groceries|transport"),
        profile("user_20", "housing|utilities|education", "dining|entertainment", "cloud_storage"),
        profile("user_21", "rent|utilities|groceries", "dining|streaming|shopping", "streaming|cloud_storage"),
    ])


@pytest.mark.parametrize(("row", "expected"), [
    # Source event_01: settled, fixed rent expense.
    (event(event_id="event_01", category="rent", description="Apartment rent transfer", amount=Decimal("5148"), currency="ZAR", event_date=date(2023, 10, 2), settlement_date=date(2023, 10, 2)),
     EventClass("recurring", "purchase", "protected", "settled")),
    # Source event_03: settled, fixed education expense.
    (event(event_id="event_03", category="education", description="Professional training fee", amount=Decimal("1821.6"), currency="ZAR", event_date=date(2023, 10, 8), settlement_date=date(2023, 10, 8)),
     EventClass("one_time", "purchase", "protected", "settled")),
    # Source event_99: settled shopping refund linked to event_98.
    (event(event_id="event_99", event_type="refund", description="Settled card charge reversal", direction="credit", category="shopping", amount=Decimal("583"), currency="ZAR", event_date=date(2024, 1, 28), settlement_date=date(2024, 1, 29), linked_event_id="event_98"),
     EventClass("one_time", "refund", "protected", "settled")),
    # Source event_253: settled salary income; amount is intentionally blank in the CSV.
    (event(event_id="event_253", user_id="user_03", event_type="income", description="August 2019 net salary", direction="credit", category="salary", amount=None, currency="IDR", event_date=date(2019, 8, 31), settlement_date=date(2019, 8, 31)),
     EventClass("recurring", "salary", "protected", "settled")),
    # Source event_1442: scheduled fixed rent expense.
    (event(event_id="event_1442", user_id="user_16", category="rent", description="Outstanding rent balance", amount=None, currency="INR", event_date=date(2023, 8, 11), status="scheduled", settlement_date=date(2023, 8, 16)),
     EventClass("recurring", "purchase", "protected", "confirmed")),
    # Source event_1785: pending refund; its settled linked expense must not change its status.
    (event(event_id="event_1785", user_id="user_20", event_type="refund", description="Pending merchant refund", direction="credit", category="shopping", amount=Decimal("8640"), currency="INR", event_date=date(2026, 2, 4), settlement_date=date(2026, 2, 14), status="pending", linked_event_id="event_1784"),
     EventClass("one_time", "refund", "protected", "pending")),
    # Source event_1815: stoppable cloud-storage subscription allowed by user_21's profile.
    (event(event_id="event_1815", user_id="user_21", event_type="subscription", description="Online backup subscription", category="cloud_storage", amount=Decimal("11"), currency="USD", event_date=date(2026, 3, 12), settlement_date=date(2026, 3, 12), flexibility="stoppable"),
     EventClass("recurring", "other", "flexible", "settled")),
    # Source event_1856: unrealized non-cash investment valuation.
    (event(event_id="event_1856", user_id="user_21", event_type="investment_valuation", description="Current portfolio valuation", direction="non_cash", category="investment", amount=Decimal("270.72"), currency="USD", event_date=date(2026, 4, 1), settlement_date=None, status="unrealized", linked_event_id="event_1855"),
     EventClass("one_time", "investment", "protected", "estimate")),
])
def test_classify_real_dataset_rows(row, expected):
    assert classify_event(row) == expected
