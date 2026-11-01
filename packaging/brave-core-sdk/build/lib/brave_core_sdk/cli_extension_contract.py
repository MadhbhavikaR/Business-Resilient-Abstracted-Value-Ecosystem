"""CLI-first contract metadata for BRAVE extensions."""

from __future__ import annotations

from typing import Literal

from brave_core_sdk.cli_invocation import CliInvocation
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CliExtensionContract(BaseModel):
    """Declare how BRAVE should expose an extension on the command line."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    extension_name: str = Field(min_length=1)
    strategy: Literal["cli-first", "interactive"]
    invocations: tuple[CliInvocation, ...]

    @field_validator("extension_name")
    @classmethod
    def _validate_extension_name(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("extension_name must be a non-empty string")
        return value

    @field_validator("invocations")
    @classmethod
    def _validate_invocations(cls, value: tuple[CliInvocation, ...]) -> tuple[CliInvocation, ...]:
        if not isinstance(value, tuple) or not value:
            raise ValueError("invocations must contain at least one invocation")
        return value
