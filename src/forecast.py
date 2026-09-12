"""Deterministic daily cash-balance forecasting."""

import calendar
from datetime import date, timedelta
from decimal import Decimal

import pandas as pd

from .models import FinancialEvent, FinancialProfile, Request


_RECURRING_CATEGORIES = {"rent", "utilities", "insurance", "salary"}


def _cash_date(event: FinancialEvent) -> date:
    return event.settlement_date or event.event_date


def _is_recurring(event: FinancialEvent) -> bool:
    return event.event_type == "subscription" or event.category in _RECURRING_CATEGORIES


def _add_months(anchor: date, months: int) -> date:
    month_index = anchor.month - 1 + months
    year = anchor.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(anchor.day, calendar.monthrange(year, month)[1]))


def _recurring_dates(anchor: date, start: date, end: date) -> list[date]:
    dates: list[date] = []
    offset = 0
    occurrence = anchor
    while occurrence < start:
        offset += 1
        occurrence = _add_months(anchor, offset)
    while occurrence <= end:
        dates.append(occurrence)
        offset += 1
        occurrence = _add_months(anchor, offset)
    return dates


def _eligible(event: FinancialEvent) -> bool:
    """Apply the specification's cash-flow exclusions before scheduling an event."""
    if event.status in {"failed", "cancelled", "duplicate", "unrealized"}:
        return False
    if event.event_type == "investment_valuation" or event.direction == "non_cash":
        return False
    # Pending debits remain reserved; pending credits are not spendable.
    if event.status == "pending" and event.direction == "credit":
        return False
    return event.amount is not None


def _signed_amount(event: FinancialEvent) -> Decimal:
    amount = event.amount or Decimal("0")
    return -amount if event.direction == "debit" else amount


def build_daily_balance(
    final_ledger: list[FinancialEvent],
    profile: FinancialProfile,
    start_date: date,
    horizon_days: int = 90,
) -> pd.Series:
    """Forecast daily balance from the profile's available balance for ``horizon_days``.

    Recurring records use their observed calendar day as a monthly anchor. To avoid
    replaying every historical occurrence, only the latest observed record for each
    `(event_type, category, direction, currency)` recurring stream is scheduled.
    """
    if horizon_days <= 0:
        raise ValueError("horizon_days must be positive")
    end = start_date + timedelta(days=horizon_days - 1)
    cash_flows: dict[date, Decimal] = {}

    recurring: dict[tuple[str, str, str, str], FinancialEvent] = {}
    one_time: list[FinancialEvent] = []
    for event in final_ledger:
        if not _eligible(event):
            continue
        if _is_recurring(event):
            key = (event.event_type, event.category, event.direction, event.currency)
            existing = recurring.get(key)
            if existing is None or _cash_date(event) > _cash_date(existing):
                recurring[key] = event
        else:
            one_time.append(event)

    for event in recurring.values():
        for occurrence in _recurring_dates(_cash_date(event), start_date, end):
            cash_flows[occurrence] = cash_flows.get(occurrence, Decimal("0")) + _signed_amount(event)
    for event in one_time:
        occurrence = _cash_date(event)
        if start_date <= occurrence <= end:
            cash_flows[occurrence] = cash_flows.get(occurrence, Decimal("0")) + _signed_amount(event)

    balance = profile.current_available_balance
    values: list[float] = []
    dates = pd.date_range(start=start_date, periods=horizon_days, freq="D")
    for timestamp in dates:
        balance += cash_flows.get(timestamp.date(), Decimal("0"))
        values.append(float(balance))
    return pd.Series(values, index=dates, name="balance")


def compute_amount_safe_to_pay(
    daily_balance: pd.Series,
    minimum_balance_to_keep: float,
    requested_amount: float,
) -> float:
    """Return the exact day-zero lump sum that leaves every forecast day protected."""
    if daily_balance.empty:
        raise ValueError("daily_balance must contain at least one forecast day")
    minimum_forecast_balance = min(Decimal(str(value)) for value in daily_balance.tolist())
    protected_minimum = Decimal(str(minimum_balance_to_keep))
    requested = Decimal(str(requested_amount))
    safe = max(Decimal("0"), minimum_forecast_balance - protected_minimum)
    return float(min(safe, requested))


def compute_earliest_date_for_full_payment(
    final_ledger: list[FinancialEvent],
    profile: FinancialProfile,
    request: Request,
) -> date | None:
    """Find the first day in the request-date 90-day window a full payment is safe."""
    daily_balance = build_daily_balance(final_ledger, profile, request.request_date, horizon_days=90)
    minimum = Decimal(str(profile.minimum_balance_to_keep))
    full_payment = Decimal(str(request.requested_amount))

    for position, timestamp in enumerate(daily_balance.index):
        before_payment = daily_balance.iloc[:position]
        after_payment = daily_balance.iloc[position:]
        # Earlier days are unchanged by a later payment; the candidate payment
        # reduces its day and every remaining forecast day by the same full amount.
        if (
            all(Decimal(str(value)) >= minimum for value in before_payment)
            and all(Decimal(str(value)) - full_payment >= minimum for value in after_payment)
        ):
            return timestamp.date()
    return None
