"""Tests for the core blocking gate contract."""

import pytest

from brave_core_sdk.blocking_gate import (
    BLOCKING_REQUESTED,
    BLOCKING_RESOLVED,
    SECRETS_LOCKED_KIND,
    BlockingGate,
)


def _gate() -> tuple[BlockingGate, list]:
    published: list = []
    return BlockingGate(publish=published.append), published


def test_block_opens_event_and_publishes_requested() -> None:
    gate, published = _gate()

    event = gate.block(SECRETS_LOCKED_KIND, "locked")

    assert gate.is_blocked()
    assert gate.is_blocked(SECRETS_LOCKED_KIND)
    assert gate.first_open() == event
    assert published[0].type_name == BLOCKING_REQUESTED
    assert published[0].payload["kind"] == SECRETS_LOCKED_KIND


def test_resolve_closes_event_and_publishes_resolved() -> None:
    gate, published = _gate()
    event = gate.block(SECRETS_LOCKED_KIND, "locked")

    assert gate.resolve(event.event_id) is True

    assert not gate.is_blocked()
    assert published[-1].type_name == BLOCKING_RESOLVED


def test_resolve_unknown_event_returns_false_and_publishes_nothing() -> None:
    gate, published = _gate()

    assert gate.resolve("missing") is False
    assert published == []


def test_resolve_kind_closes_only_matching_events() -> None:
    gate, _ = _gate()
    gate.block(SECRETS_LOCKED_KIND, "locked")
    gate.block(SECRETS_LOCKED_KIND, "locked again")
    other = gate.block("other.kind", "other")

    assert gate.resolve_kind(SECRETS_LOCKED_KIND) == 2

    assert not gate.is_blocked(SECRETS_LOCKED_KIND)
    assert gate.first_open() == other


def test_is_blocked_filters_by_kind() -> None:
    gate, _ = _gate()
    gate.block("other.kind", "other")

    assert gate.is_blocked()
    assert not gate.is_blocked(SECRETS_LOCKED_KIND)


def test_block_rejects_empty_kind() -> None:
    gate, _ = _gate()

    with pytest.raises(ValueError, match="fix:"):
        gate.block("  ", "reason")
