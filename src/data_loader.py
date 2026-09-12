"""CSV loading with schema validation and contextual errors."""

import csv
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from .models import (
    ExchangeRate, FinancialEvent, FinancialProfile, ImageRef, Message, OutputRow,
    PaymentOption, Request, SampleRequest,
)

ModelT = TypeVar("ModelT", bound=BaseModel)


class DatasetValidationError(ValueError):
    """A CSV row failed its declared Pydantic schema."""


def _load_csv(path: str | Path, model: type[ModelT]) -> list[ModelT]:
    csv_path = Path(path)
    records: list[ModelT] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise DatasetValidationError(f"{csv_path}: missing CSV header row")
        expected = list(model.model_fields)
        if reader.fieldnames != expected:
            raise DatasetValidationError(
                f"{csv_path}: headers do not match {model.__name__}; "
                f"expected {expected!r}, got {reader.fieldnames!r}"
            )
        for line_number, row in enumerate(reader, start=2):
            normalized = {key: (None if value == "" else value) for key, value in row.items()}
            try:
                records.append(model.model_validate(normalized))
            except ValidationError as error:
                details = "; ".join(
                    f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']}"
                    for issue in error.errors()
                )
                raise DatasetValidationError(
                    f"{csv_path}: row {line_number} failed {model.__name__} validation: {details}"
                ) from error
    return records


def load_requests(path: str | Path) -> list[Request]: return _load_csv(path, Request)
def load_sample_requests(path: str | Path) -> list[SampleRequest]: return _load_csv(path, SampleRequest)
def load_financial_profiles(path: str | Path) -> list[FinancialProfile]: return _load_csv(path, FinancialProfile)
def load_financial_events(path: str | Path) -> list[FinancialEvent]: return _load_csv(path, FinancialEvent)
def load_exchange_rates(path: str | Path) -> list[ExchangeRate]: return _load_csv(path, ExchangeRate)
def load_payment_options(path: str | Path) -> list[PaymentOption]: return _load_csv(path, PaymentOption)
def load_messages(path: str | Path) -> list[Message]: return _load_csv(path, Message)
def load_images(path: str | Path) -> list[ImageRef]: return _load_csv(path, ImageRef)
def load_output_rows(path: str | Path) -> list[OutputRow]: return _load_csv(path, OutputRow)
