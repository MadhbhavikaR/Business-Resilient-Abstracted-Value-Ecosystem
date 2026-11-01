"""JSON serialization of bus outputs."""

from __future__ import annotations

import json
from datetime import datetime

from brave.core.bus.output import Output
from brave.core.exceptions.serialization_error import SerializationError


class OutputSerializer:
    """Serialize outputs to JSON and restore them losslessly.

    Payloads must be natively JSON-serializable (dict, list, string, number,
    boolean, None). Extensions that need richer payloads should wrap them in
    a JSON-safe structure before publishing.
    """

    def serialize(self, output: Output) -> str:
        """Encode an output as a JSON document string."""
        if not isinstance(output, Output):
            raise TypeError(f"expected Output, got {type(output).__name__}")
        envelope = {
            "id": output.id,
            "type_name": output.type_name,
            "producer": output.producer,
            "attributes": dict(output.attributes),
            "created_at": output.created_at.isoformat(),
            "payload": output.payload,
        }
        try:
            return json.dumps(envelope)
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                f"output of type '{output.type_name}' is not JSON-serializable: {exc}"
            ) from exc

    def deserialize(self, data: str | bytes) -> Output:
        """Decode a document produced by :meth:`serialize` back into an Output.

        Raises :class:`SerializationError` for any malformed document.
        Documents without an ``id`` receive a freshly generated one.
        """
        try:
            envelope = json.loads(data)
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
            raise SerializationError(f"invalid output document: {exc}") from exc
        if not isinstance(envelope, dict):
            raise SerializationError("output document must be a JSON object")
        missing = [key for key in ("type_name", "created_at") if key not in envelope]
        if missing:
            raise SerializationError(f"output document is missing keys: {', '.join(missing)}")
        try:
            created_at = datetime.fromisoformat(envelope["created_at"])
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                f"invalid created_at value: {envelope['created_at']!r}"
            ) from exc
        try:
            return Output(
                type_name=envelope["type_name"],
                payload=envelope.get("payload"),
                producer=envelope.get("producer", ""),
                attributes=envelope.get("attributes") or {},
                created_at=created_at,
                id=envelope.get("id"),
            )
        except ValueError as exc:
            raise SerializationError(f"invalid output document: {exc}") from exc
