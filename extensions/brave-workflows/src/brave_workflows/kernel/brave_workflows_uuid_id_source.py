"""Identifier source backed by random UUID values."""

from __future__ import annotations

from uuid import uuid4

from brave_workflows.kernel.brave_workflows_id_source import IdSource


class UuidIdSource(IdSource):
    """Creates identifiers of the form ``<prefix>-<uuid4 hex>``."""

    def new_id(self, prefix: str) -> str:
        """Return a new identifier that starts with the given prefix."""
        return f"{prefix}-{uuid4().hex}"
