"""Validated configuration contract for the component playground."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ComponentPlaygroundSettings(BaseModel):
    """Validated configuration contract for the showcase extension."""

    greeting: str = Field(default="Hello, {name}!")
    name: str = Field(default="world")
    times: int = Field(default=1, ge=1, le=5)
    snippet: str = Field(default="status-footer")

    @field_validator("greeting")
    @classmethod
    def validate_greeting(cls, value: str) -> str:
        text = value.strip()
        if "{name}" not in text:
            raise ValueError("greeting must include {name}")
        return text

    @field_validator("name", "snippet")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("value must not be empty")
        return text
