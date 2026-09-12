"""Exact-date currency conversion using the supplied exchange-rate records."""

from datetime import date
from decimal import Decimal
from typing import Iterable

from .models import ExchangeRate


class ExchangeRateNotFoundError(LookupError):
    """No exact supplied exchange rate exists for a requested conversion."""


RateKey = tuple[date, str, str]
_rates: dict[RateKey, Decimal] = {}


def configure_exchange_rates(rates: Iterable[ExchangeRate]) -> None:
    """Replace the in-memory exact-date rate registry with validated records."""
    configured: dict[RateKey, Decimal] = {}
    for record in rates:
        key = (record.rate_date, record.from_currency, record.to_currency)
        if key in configured:
            raise ValueError(
                "Duplicate exchange rate for "
                f"date={record.rate_date}, from_currency={record.from_currency}, "
                f"to_currency={record.to_currency}"
            )
        configured[key] = record.rate
    _rates.clear()
    _rates.update(configured)


def convert_amount(
    amount: float,
    from_currency: str,
    to_currency: str,
    as_of_date: date,
) -> float:
    """Convert ``amount`` using only an exact supplied date/currency-pair rate.

    Same-currency conversions deliberately bypass the registry. Cross-currency
    conversions never use inverse, interpolated, extrapolated, or nearby-date rates.
    """
    if from_currency == to_currency:
        return amount

    key = (as_of_date, from_currency, to_currency)
    try:
        rate = _rates[key]
    except KeyError as error:
        raise ExchangeRateNotFoundError(
            "No exact exchange rate for "
            f"date={as_of_date.isoformat()}, from_currency={from_currency}, "
            f"to_currency={to_currency}. No fallback rate is permitted."
        ) from error
    return float(Decimal(str(amount)) * rate)
