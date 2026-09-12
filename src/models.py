"""Validated records matching the supplied CSV schemas exactly."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CsvModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Request(CsvModel):
    request_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    request_date: date
    request_type: Literal[
        "purchase", "travel", "education", "family_transfer", "debt_repayment",
        "investment", "housing", "emergency_expense", "other",
    ]
    requested_amount: Decimal
    desired_completion_date: date
    allows_partial_payment: bool
    request_text: str = Field(min_length=1)


class FinancialProfile(CsvModel):
    user_id: str = Field(min_length=1)
    home_currency: str = Field(min_length=1)
    current_available_balance: Decimal
    minimum_balance_to_keep: Decimal
    financial_priorities: str = Field(min_length=1)
    expense_categories_to_protect: str = Field(min_length=1)
    expense_categories_user_is_willing_to_reduce: str | None = None
    expense_categories_user_is_willing_to_stop: str | None = None
    payment_methods_user_will_consider: str = Field(min_length=1)
    max_installment_months: int | None = None


class FinancialEvent(CsvModel):
    event_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    direction: str = Field(min_length=1)
    amount: Decimal | None = None
    currency: str = Field(min_length=1)
    event_date: date
    settlement_date: date | None = None
    status: str = Field(min_length=1)
    linked_event_id: str | None = None
    flexibility: str = Field(min_length=1)
    minimum_allowed_amount: Decimal | None = None


class PaymentOption(CsvModel):
    payment_option_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)
    payment_method: str = Field(min_length=1)
    payment_amount: Decimal
    number_of_payments: int
    first_payment_date: date
    payment_frequency_days: int | None = None
    financing_fee: Decimal
    total_payable_amount: Decimal


class Message(CsvModel):
    message_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    request_id: str | None = None
    related_event_id: str | None = None
    sent_at: datetime
    source_type: str = Field(min_length=1)
    message_text: str = Field(min_length=1)


class ImageRef(CsvModel):
    image_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    request_id: str | None = None
    related_event_id: str | None = None


class ExchangeRate(CsvModel):
    rate_date: date
    from_currency: str = Field(min_length=1)
    to_currency: str = Field(min_length=1)
    rate: Decimal


class OutputRow(CsvModel):
    request_id: str = Field(min_length=1)
    amount_safe_to_pay: Decimal | None = None
    affordability_status: str | None = None
    recommended_payment_method: str | None = None
    payment_plan: str | None = None
    earliest_date_for_full_payment: date | None = None
    spending_changes_needed: str | None = None
    decision_explanation: str | None = None


class SampleRequest(Request):
    amount_safe_to_pay: Decimal
    affordability_status: str = Field(min_length=1)
    recommended_payment_method: str = Field(min_length=1)
    payment_plan: str = Field(min_length=1)
    earliest_date_for_full_payment: date | None = None
    spending_changes_needed: str = Field(min_length=1)
    decision_explanation: str = Field(min_length=1)
