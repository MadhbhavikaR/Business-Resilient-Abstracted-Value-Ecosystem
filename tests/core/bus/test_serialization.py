"""Tests for output JSON serialization."""

import pytest

from brave_core_sdk.output import Output
from brave.core.bus.serialization import OutputSerializer
from brave.core.exceptions import SerializationError


def test_round_trip_preserves_fields():
    serializer = OutputSerializer()
    out = Output(
        type_name="lineage.graph",
        payload={"nodes": [1, 2], "depth": 3},
        producer="lineage-ext",
        attributes={"run": "42"},
    )
    back = serializer.deserialize(serializer.serialize(out))
    assert back.id == out.id
    assert back.type_name == out.type_name
    assert back.payload == {"nodes": [1, 2], "depth": 3}
    assert back.producer == "lineage-ext"
    assert back.attributes == {"run": "42"}
    assert back.created_at == out.created_at


def test_round_trip_with_none_payload():
    serializer = OutputSerializer()
    out = Output(type_name="events.done", payload=None)
    back = serializer.deserialize(serializer.serialize(out))
    assert back.payload is None


def test_serialize_rejects_non_json_payload():
    with pytest.raises(SerializationError, match="not JSON-serializable"):
        OutputSerializer().serialize(Output(type_name="t", payload={"obj": object()}))


def test_serialize_requires_output_instance():
    with pytest.raises(TypeError, match="Output"):
        OutputSerializer().serialize({"type_name": "t"})  # type: ignore[arg-type]


def test_deserialize_invalid_documents():
    serializer = OutputSerializer()
    with pytest.raises(SerializationError):
        serializer.deserialize("{nope")
    with pytest.raises(SerializationError, match="JSON object"):
        serializer.deserialize("[1, 2]")
    with pytest.raises(SerializationError, match="missing keys"):
        serializer.deserialize('{"created_at": "2026-01-01T00:00:00+00:00"}')
    with pytest.raises(SerializationError, match="created_at"):
        serializer.deserialize('{"type_name": "t", "created_at": "not-a-date"}')


def test_deserialize_accepts_bytes_and_missing_id():
    serializer = OutputSerializer()
    doc = serializer.serialize(Output(type_name="t", payload=1))
    back = serializer.deserialize(doc.encode("utf-8"))
    assert back.type_name == "t" and back.payload == 1
    fresh = serializer.deserialize('{"type_name": "t", "created_at": "2026-01-01T00:00:00+00:00"}')
    assert fresh.id
