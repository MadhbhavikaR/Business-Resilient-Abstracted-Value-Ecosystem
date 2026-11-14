"""Validated runtime request for snippet rendering."""

from __future__ import annotations

from pydantic import BaseModel, field_validator


class SnippetSelection(BaseModel):
    """Validated runtime request for snippet rendering."""

    snippet: str

    @field_validator("snippet")
    @classmethod
    def normalize(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("snippet must not be empty")
        return text
