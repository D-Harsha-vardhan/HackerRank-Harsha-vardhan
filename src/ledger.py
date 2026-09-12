"""Classify supplied financial events without inferring cash flow from links."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Literal

from .extraction import ExtractedFact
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


@dataclass(frozen=True)
class FactMergeAudit:
    """Applied and retained extracted-message evidence for a ledger target."""

    target_type: str
    target_id: str
    applied_fact_ids: tuple[str, ...]
    low_confidence_fact_ids: tuple[str, ...]
    ignored_fact_ids: tuple[str, ...]
    reason: str


_profiles: dict[str, FinancialProfile] = {}
_last_chain_audit: dict[str, ChainAudit] = {}
_last_fact_merge_audit: dict[tuple[str, str], FactMergeAudit] = {}

# A 0.60 cutoff accepts moderately supported factual notices but protects an
# already-confirmed record from a weak extraction guess.
FACT_OVERRIDE_CONFIDENCE_THRESHOLD = 0.60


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


def last_fact_merge_audit() -> dict[tuple[str, str], FactMergeAudit]:
    """Return evidence retained by the most recent ``merge_extracted_facts`` call."""
    return dict(_last_fact_merge_audit)


def merge_extracted_facts(
    effective_events: list[FinancialEvent], extracted_facts: list[ExtractedFact]
) -> list[FinancialEvent]:
    """Apply high-confidence explicit event updates and retain all other signals.

    The same conflict ordering used for chain resolution is preserved: explicit
    cancellation/settlement/amendment updates are considered first; unsupported
    newer-same-source ordering is not invented because ExtractedFact has no source
    timestamp or source type; then the pre-resolved settled/estimate state remains;
    finally unchanged records retain the conservative state selected by
    ``resolve_chains``. Request facts are audited but not applied because this
    function's final ledger contains financial events only.
    """
    events_by_id = {event.event_id: event for event in effective_events}
    grouped: dict[tuple[str, str], list[ExtractedFact]] = {}
    for fact in extracted_facts:
        grouped.setdefault((fact.target_type, fact.target_id), []).append(fact)

    _last_fact_merge_audit.clear()
    for target, facts in grouped.items():
        target_type, target_id = target
        applied: list[str] = []
        low_confidence: list[str] = []
        ignored: list[str] = []
        if target_type != "event" or target_id not in events_by_id:
            ignored.extend(fact.source_message_id for fact in facts)
            _last_fact_merge_audit[target] = FactMergeAudit(
                target_type, target_id, tuple(applied), tuple(low_confidence), tuple(ignored),
                "request or missing-event facts retained for downstream request handling; no event changed",
            )
            continue

        event = events_by_id[target_id]
        high_confidence = [fact for fact in facts if fact.confidence >= FACT_OVERRIDE_CONFIDENCE_THRESHOLD]
        low_confidence = [fact.source_message_id for fact in facts if fact.confidence < FACT_OVERRIDE_CONFIDENCE_THRESHOLD]

        cancellations = [fact for fact in high_confidence if fact.fact_type == "cancel"]
        confirmations = [fact for fact in high_confidence if fact.fact_type == "confirm"]
        amendments = [fact for fact in high_confidence if fact.fact_type == "amend"]
        delays = [fact for fact in high_confidence if fact.fact_type == "delay"]
        clarifications = [fact for fact in high_confidence if fact.fact_type == "clarify"]

        # Explicit cancellation is the strongest supplied update. An already
        # cancelled event remains unchanged, making repeated cancellation a no-op.
        if cancellations:
            if event.status != "cancelled":
                event = event.model_copy(update={"status": "cancelled"})
                applied.extend(fact.source_message_id for fact in cancellations)
            else:
                ignored.extend(fact.source_message_id for fact in cancellations)
        elif confirmations:
            # `scheduled` is the real dataset status that classify_event exposes as
            # lifecycle_status="confirmed".
            if event.status == "pending":
                event = event.model_copy(update={"status": "scheduled"})
                applied.extend(fact.source_message_id for fact in confirmations)
            else:
                ignored.extend(fact.source_message_id for fact in confirmations)
        elif amendments:
            amendment = amendments[-1]
            updates: dict[str, object] = {}
            if isinstance(amendment.value, (int, float)):
                updates["amount"] = Decimal(str(amendment.value))
            if amendment.new_date:
                updates["settlement_date"] = amendment.new_date
            if updates:
                event = event.model_copy(update=updates)
                applied.append(amendment.source_message_id)
                ignored.extend(fact.source_message_id for fact in amendments[:-1])
            else:
                ignored.extend(fact.source_message_id for fact in amendments)
        elif delays:
            delay = delays[-1]
            if delay.new_date:
                event = event.model_copy(update={"settlement_date": delay.new_date})
                applied.append(delay.source_message_id)
                ignored.extend(fact.source_message_id for fact in delays[:-1])
            else:
                ignored.extend(fact.source_message_id for fact in delays)
        ignored.extend(fact.source_message_id for fact in clarifications)
        events_by_id[target_id] = event
        _last_fact_merge_audit[target] = FactMergeAudit(
            target_type, target_id, tuple(applied), tuple(low_confidence), tuple(ignored),
            "explicit high-confidence cancellation/confirmation/amendment/delay considered before retained settled-or-estimate state; "
            "same-source recency is unavailable in ExtractedFact",
        )

    return [events_by_id[event.event_id] for event in effective_events]
