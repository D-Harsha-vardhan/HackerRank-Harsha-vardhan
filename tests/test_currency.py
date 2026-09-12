from datetime import date

import pytest

from src.currency import (
    ExchangeRateNotFoundError,
    configure_exchange_rates,
    convert_amount,
)
from src.models import ExchangeRate


def test_same_currency_conversion_needs_no_rate_lookup():
    configure_exchange_rates([])
    assert convert_amount(123.45, "INR", "INR", date(2026, 1, 1)) == 123.45


def test_real_dataset_rate_converts_with_hand_checked_result():
    # `dataset/exchange_rates.csv`: 2023-10-15, EUR -> ZAR, rate 20.
    configure_exchange_rates([
        ExchangeRate(rate_date=date(2023, 10, 15), from_currency="EUR", to_currency="ZAR", rate=20)
    ])
    assert convert_amount(12.5, "EUR", "ZAR", date(2023, 10, 15)) == 250.0


def test_missing_exact_date_rate_raises_without_fallback():
    configure_exchange_rates([])
    with pytest.raises(ExchangeRateNotFoundError, match="No exact exchange rate"):
        convert_amount(1.0, "EUR", "ZAR", date(2023, 10, 15))
