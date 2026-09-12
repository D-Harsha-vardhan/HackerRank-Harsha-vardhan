from datetime import date
from decimal import Decimal

import pandas as pd

from src.forecast import build_daily_balance, compute_amount_safe_to_pay, compute_earliest_date_for_full_payment
from src.models import FinancialEvent, FinancialProfile, Request


def profile(minimum: str = "100") -> FinancialProfile:
    return FinancialProfile(
        user_id="user_1", home_currency="INR", current_available_balance=Decimal("1000"),
        minimum_balance_to_keep=Decimal(minimum), financial_priorities="emergency_savings",
        expense_categories_to_protect="rent|utilities", expense_categories_user_is_willing_to_reduce="streaming",
        expense_categories_user_is_willing_to_stop=None, payment_methods_user_will_consider="full_payment",
    )


def event(event_id: str, *, kind: str, category: str, direction: str, amount: str, when: date, status: str = "scheduled", flexibility: str = "fixed") -> FinancialEvent:
    return FinancialEvent(
        event_id=event_id, user_id="user_1", event_type=kind, description=event_id, category=category,
        direction=direction, amount=Decimal(amount), currency="INR", event_date=when,
        settlement_date=when, status=status, linked_event_id=None, flexibility=flexibility,
        minimum_allowed_amount=None,
    )


def test_daily_balance_matches_hand_computed_synthetic_ledger():
    # Opening 1000; day 1 salary +500; day 2 rent -200; day 3 flexible streaming -50;
    # day 4 confirmed one-time purchase -100. Both recurring expenses remain in baseline.
    ledger = [
        event("salary", kind="income", category="salary", direction="credit", amount="500", when=date(2026, 1, 1)),
        event("rent", kind="expense", category="rent", direction="debit", amount="200", when=date(2026, 1, 2)),
        event("streaming", kind="subscription", category="streaming", direction="debit", amount="50", when=date(2026, 1, 3), flexibility="reducible"),
        event("purchase", kind="expense", category="shopping", direction="debit", amount="100", when=date(2026, 1, 4), status="settled"),
    ]

    actual = build_daily_balance(ledger, profile(), date(2026, 1, 1), horizon_days=5)

    assert actual.to_dict() == {
        actual.index[0]: 1500.0,
        actual.index[1]: 1300.0,
        actual.index[2]: 1250.0,
        actual.index[3]: 1150.0,
        actual.index[4]: 1150.0,
    }


def request(amount: str) -> Request:
    return Request(
        request_id="request_1", user_id="user_1", request_date=date(2026, 1, 1),
        request_type="purchase", requested_amount=Decimal(amount), desired_completion_date=date(2026, 3, 31),
        allows_partial_payment=True, request_text="Can I pay?",
    )


def test_amount_safe_to_pay_is_safe_on_day_zero_exactly():
    balance = pd.Series([1200.0, 1000.0, 1100.0], index=pd.date_range("2026-01-01", periods=3))
    assert compute_amount_safe_to_pay(balance, minimum_balance_to_keep=800.0, requested_amount=200.0) == 200.0


def test_earliest_full_payment_date_is_day_of_future_salary():
    ledger = [
        event("salary", kind="income", category="salary", direction="credit", amount="400", when=date(2026, 1, 3)),
    ]
    assert compute_earliest_date_for_full_payment(ledger, profile("500"), request("800")) == date(2026, 1, 3)


def test_full_payment_that_never_protects_minimum_returns_none():
    assert compute_earliest_date_for_full_payment([], profile("500"), request("600")) is None
