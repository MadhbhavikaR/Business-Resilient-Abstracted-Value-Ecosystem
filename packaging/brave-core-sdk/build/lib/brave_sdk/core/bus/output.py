"""Strongly typed result envelope transported on the BRAVE bus."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping


@dataclass(frozen=True)
class Output:
    """Immutable result produced by a component and carried by the bus."""

    type_name: str
    payload: Any = None
    producer: str = ""
    attributes: Mapping[str, str] | None = None
    created_at: datetime | None = None
    id: str | None = None

    def __post_init__(self) -> None:
        """Normalize optional fields and validate required attributes.

        Raises:
            ValueError: If ``type_name`` is empty.

        """
        if not isinstance(self.type_name, str) or not self.type_name.strip():
            raise ValueError("type_name must be a non-empty string")
        object.__setattr__(self, "attributes", dict(self.attributes or {}))
        object.__setattr__(self, "created_at", self.created_at or datetime.now(timezone.utc))
        object.__setattr__(self, "id", self.id or uuid.uuid4().hex)
