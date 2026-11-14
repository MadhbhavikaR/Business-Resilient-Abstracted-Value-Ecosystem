from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class WorkflowSettings(BaseModel):
    """Validated extension settings for onboarding flow."""

    default_track: str = Field(default="full")

    @field_validator("default_track")
    @classmethod
    def validate_track(cls, value: str) -> str:
        track = value.strip().lower()
        if track not in {"full", "ui", "integration"}:
            raise ValueError("default_track must be one of: full, ui, integration")
        return track
