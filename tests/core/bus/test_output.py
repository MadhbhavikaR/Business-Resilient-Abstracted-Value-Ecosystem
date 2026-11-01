"""Tests for the strongly typed Output envelope."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from brave.core.bus.output import Output


def test_required_fields():
    out = Output(type_name="lineage.graph", payload={"nodes": 2})
    assert out.type_name == "lineage.graph"
    assert out.payload == {"nodes": 2}


def test_defaults_are_generated():
    out = Output(type_name="t")
    assert out.id
    assert out.producer == ""
    assert out.attributes == {}
    assert isinstance(out.created_at, datetime)
    assert out.created_at.tzinfo is not None


def test_explicit_values_win():
    stamp = datetime(2026, 1, 2, tzinfo=timezone.utc)
    out = Output(
        type_name="t",
        producer="ext",
        attributes={"k": "v"},
        created_at=stamp,
        id="abc",
    )
    assert out.producer == "ext"
    assert out.attributes == {"k": "v"}
    assert out.created_at is stamp
    assert out.id == "abc"


def test_output_is_immutable():
    out = Output(type_name="t")
    with pytest.raises(FrozenInstanceError):
        out.type_name = "other"  # type: ignore[misc]


def test_empty_type_name_rejected():
    with pytest.raises(ValueError, match="type_name"):
        Output(type_name="")
    with pytest.raises(ValueError, match="type_name"):
        Output(type_name="   ")
