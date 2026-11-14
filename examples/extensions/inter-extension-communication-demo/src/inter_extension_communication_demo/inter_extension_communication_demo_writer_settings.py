"""Writer settings for the inter-extension communication demo."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class WriterSettings(BaseModel):
    """Validated configuration for file writer behavior."""

    message: str = Field(default="Hello from writer")
    file_name: str = Field(default="hello-shared.json")
    relative_output_dir: str = Field(default=".brave/examples/sdk-demo")

    @field_validator("message", "file_name", "relative_output_dir")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("value must not be empty")
        return text
