"""Classify supplied financial events without inferring cash flow from links."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Literal

from .models import FinancialEvent, FinancialProfile


TemporalKind = Literal["recurring", "one_time"]
Nature = Literal["purchase", "transfer", "refund", "salary", "investment", "unusual", "other"]
Flexibility = Literal["flexible", "protected"]
LifecycleStatus = Literal["confirmed", "pending", "cancelled", "failed", "duplicate", "estimate", "settled"]


@dataclass(frozen=True)
class EventClass:
    temporal_kind: TemporalKind
    nature: Nature
    flexibility: Flexibility
    lifecycle_status: LifecycleStatus


@dataclass(frozen=True)
class ChainAudit:
    """Traceable resolution for one linked-event lifecycle."""

    chain_id: str
    raw_events: tuple[FinancialEvent, ...]
    effective_event: FinancialEvent | None
    reason: str


_profiles: dict[str, FinancialProfile] = {}
_last_chain_audit: dict[str, ChainAudit] = {}


def configure_profiles(profiles: Iterable[FinancialProfile]) -> None:
    """Set the profile lookup used by the one-argument classifier."""
    _profiles.clear()
    _profiles.update({profile.user_id: profile for profile in profiles})


def _pipe_values(value: str | None) -> set[str]:
    return set(value.split("|")) if value else set()


def classify_event(event: FinancialEvent) -> EventClass:
    """Return a conservative class from observed dataset values and the user's profile.

    A populated ``linked_event_id`` is deliberately not used to decide lifecycle
    status or cash-flow relevance: the linked record can have a different status.
    """
    try:
        profile = _profiles[event.user_id]
    except KeyError as error:
        raise KeyError(f"No FinancialProfile configured for event user_id={event.user_id}") from error

    if event.event_type == "subscription" or event.category in {"rent", "utilities", "insurance", "salary"}:
        temporal_kind: TemporalKind = "recurring"
    else:
        temporal_kind = "one_time"

    if event.event_type == "refund":
        nature: Nature = "refund"
    elif event.event_type in {"investment_purchase", "investment_sale", "investment_valuation"}:
        nature = "investment"
    elif event.event_type == "income" and event.category == "salary":
        nature = "salary"
    elif event.event_type == "debt_payment" or event.category == "family_support":
        nature = "transfer"
    elif event.category in {"windfall", "work_expense"}:
        nature = "unusual"
    elif event.event_type == "expense":
        nature = "purchase"
    else:
        nature = "other"

    adjustable = _pipe_values(profile.expense_categories_user_is_willing_to_reduce)
    adjustable |= _pipe_values(profile.expense_categories_user_is_willing_to_stop)
    is_adjustable_expense = (
        event.direction == "debit"
        and event.category in adjustable
        and event.flexibility in {"reducible", "reducible_or_stoppable", "stoppable"}
    )
    flexibility: Flexibility = "flexible" if is_adjustable_expense else "protected"

    lifecycle_by_status: dict[str, LifecycleStatus] = {
        "settled": "settled",
        "pending": "pending",
        "scheduled": "confirmed",
        "cancelled": "cancelled",
        "failed": "failed",
        "unrealized": "estimate",
    }
    try:
        lifecycle_status = lifecycle_by_status[event.status]
    except KeyError as error:
        raise ValueError(f"Unsupported observed event status: {event.status!r}") from error

    return EventClass(temporal_kind, nature, flexibility, lifecycle_status)


def last_chain_audit() -> dict[str, ChainAudit]:
    """Return the audit trail produced by the most recent ``resolve_chains`` call."""
    return dict(_last_chain_audit)


def _root_id(event: FinancialEvent, events_by_id: dict[str, FinancialEvent]) -> str:
    """Walk links backward to the supplied chain root, with malformed-link guards."""
    current = event
    visited = {event.event_id}
    while current.linked_event_id:
        parent_id = current.linked_event_id
        parent = events_by_id.get(parent_id)
        if parent is None:
            return parent_id
        if parent.event_id in visited:
            return min(visited)
        visited.add(parent.event_id)
        current = parent
    return current.event_id


def _latest(events: list[FinancialEvent]) -> FinancialEvent:
    return max(
        events,
        key=lambda event: (event.event_date, event.settlement_date or event.event_date, event.event_id),
    )


def _record_order(event: FinancialEvent) -> tuple[object, object, str]:
    return (event.event_date, event.settlement_date or event.event_date, event.event_id)


def _safer(events: list[FinancialEvent]) -> FinancialEvent:
    """Choose the balance-conservative record when no higher-priority fact exists."""
    known_amounts = [event for event in events if event.amount is not None]
    candidates = known_amounts or events
    directions = {event.direction for event in candidates}
    if directions == {"debit"}:
        return max(candidates, key=lambda event: (event.amount or Decimal("0"), event.event_id))
    if directions == {"credit"}:
        return min(candidates, key=lambda event: (event.amount or Decimal("0"), event.event_id))
    return _latest(candidates)


def _resolve_chain(chain_id: str, raw_events: list[FinancialEvent]) -> ChainAudit:
    ordered = tuple(sorted(raw_events, key=lambda event: (event.event_date, event.event_id)))
    cancelled = [event for event in ordered if event.status == "cancelled"]
    latest_cancellation = _latest(cancelled) if cancelled else None
    if latest_cancellation and not any(
        event.status != "cancelled" and _record_order(event) > _record_order(latest_cancellation)
        for event in ordered
    ):
        return ChainAudit(
            chain_id, ordered, None,
            f"latest explicit cancellation: {latest_cancellation.event_id}; no effective cash-flow event",
        )

    settled = [event for event in ordered if event.status == "settled"]
    if settled:
        chosen = _safer(settled) if len(settled) > 1 else settled[0]
        return ChainAudit(
            chain_id, ordered, chosen,
            f"settled record takes precedence over estimate/forecast: {chosen.event_id}",
        )

    failed = [event for event in ordered if event.status == "failed"]
    if failed and len(failed) == len(ordered):
        return ChainAudit(
            chain_id, ordered, None,
            f"all records failed; no effective cash-flow event (latest: {_latest(failed).event_id})",
        )

    chosen = _safer(list(ordered))
    return ChainAudit(
        chain_id, ordered, chosen,
        "no explicit cancellation, settlement, or amendment field is present; "
        f"used financially safer interpretation: {chosen.event_id}",
    )


def resolve_chains(events: list[FinancialEvent]) -> list[FinancialEvent]:
    """Resolve linked lifecycle chains to their effective events and retain an audit trail.

    Priority follows the challenge statement: explicit cancellation, settlement,
    amendment, newer same-source record, settled over estimate/forecast, then the
    financially safer interpretation. The supplied financial-event schema has no
    source or amendment field, so those two signals are not invented; resolution
    falls through to the next available priority. A ``linked_event_id`` never by
    itself establishes duplicate or cash-flow status.
    """
    events_by_id = {event.event_id: event for event in events}
    chains: dict[str, list[FinancialEvent]] = {}
    for event in events:
        chains.setdefault(_root_id(event, events_by_id), []).append(event)

    _last_chain_audit.clear()
    effective: list[FinancialEvent] = []
    for chain_id in sorted(chains):
        audit = _resolve_chain(chain_id, chains[chain_id])
        _last_chain_audit[chain_id] = audit
        if audit.effective_event is not None:
            effective.append(audit.effective_event)
    return effective
