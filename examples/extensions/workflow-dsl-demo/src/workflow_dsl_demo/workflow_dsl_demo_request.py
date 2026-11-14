from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class WorkflowRequest(BaseModel):
    """Runtime wizard request submitted from input popup."""

    developer: str = Field(min_length=1, max_length=64)
    track: str

    @field_validator("developer")
    @classmethod
    def normalize_developer(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("developer is required")
        return text

    @field_validator("track")
    @classmethod
    def normalize_track(cls, value: str) -> str:
        track = value.strip().lower()
        if track not in {"full", "ui", "integration"}:
            raise ValueError("track must be one of: full, ui, integration")
        return track
