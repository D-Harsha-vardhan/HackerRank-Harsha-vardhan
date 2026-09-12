"""Diagnostic exact-rate conversion check; this is not production pipeline code."""

from datetime import date
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.currency import ExchangeRateNotFoundError, configure_exchange_rates, convert_amount
from src.data_loader import (
    load_exchange_rates,
    load_financial_events,
    load_financial_profiles,
    load_payment_options,
    load_requests,
    load_sample_requests,
)


DATASET = ROOT / "dataset"


def main() -> int:
    profiles = {profile.user_id: profile for profile in load_financial_profiles(DATASET / "financial_profiles.csv")}
    requests = {request.request_id: request for request in load_requests(DATASET / "requests.csv")}
    requests.update(
        {request.request_id: request for request in load_sample_requests(DATASET / "sample_requests.csv")}
    )
    configure_exchange_rates(load_exchange_rates(DATASET / "exchange_rates.csv"))
    failures: list[str] = []
    converted = 0

    for event in load_financial_events(DATASET / "financial_events.csv"):
        if event.amount is None:
            failures.append(f"financial_events.csv {event.event_id}: blank amount; image extraction required")
            continue
        home_currency = profiles[event.user_id].home_currency
        if event.currency != home_currency and event.settlement_date is None:
            failures.append(f"financial_events.csv {event.event_id}: missing settlement_date for exact-rate conversion")
            continue
        try:
            as_of_date = event.settlement_date or event.event_date
            convert_amount(float(event.amount), event.currency, home_currency, as_of_date)
            converted += 1
        except (ExchangeRateNotFoundError, KeyError) as error:
            failures.append(f"financial_events.csv {event.event_id}: {error}")

    # Profiles and payment options are specified as already being in the user's home currency.
    for profile in profiles.values():
        for field, amount in (("current_available_balance", profile.current_available_balance), ("minimum_balance_to_keep", profile.minimum_balance_to_keep)):
            convert_amount(float(amount), profile.home_currency, profile.home_currency, date.min)
            converted += 1
    for option in load_payment_options(DATASET / "request_payment_options.csv"):
        request = requests.get(option.request_id)
        if request is None:
            failures.append(f"request_payment_options.csv {option.payment_option_id}: unknown request_id={option.request_id}")
            continue
        currency = profiles[request.user_id].home_currency
        for amount in (option.payment_amount, option.financing_fee, option.total_payable_amount):
            convert_amount(float(amount), currency, currency, option.first_payment_date)
            converted += 1

    print(f"Converted/no-op-validated amounts: {converted}")
    print(f"Conversion failures: {len(failures)}")
    for failure in failures:
        print(f"FAIL: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
