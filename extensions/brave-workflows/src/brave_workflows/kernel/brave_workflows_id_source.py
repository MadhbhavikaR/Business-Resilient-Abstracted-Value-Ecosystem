"""Identifier port used to create run and message identifiers."""

from __future__ import annotations

from abc import ABC, abstractmethod


class IdSource(ABC):
    """Source of unique identifiers."""

    @abstractmethod
    def new_id(self, prefix: str) -> str:
        """Return a new identifier that starts with the given prefix.

        Args:
            prefix: Short label that names the identifier kind.

        Returns:
            A unique identifier string.
        """
