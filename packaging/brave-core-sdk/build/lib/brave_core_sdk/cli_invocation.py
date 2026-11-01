"""CLI invocation metadata for BRAVE extensions."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CliInvocation(BaseModel):
    """Describe one concrete command a user can run for an extension."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    command: str = Field(min_length=1)
    summary: str = Field(min_length=1)

    @field_validator("command", "summary")
    @classmethod
    def _validate_non_empty(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("value must be a non-empty string")
        return value
