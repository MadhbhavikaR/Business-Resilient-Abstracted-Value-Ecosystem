"""Writer record model for the inter-extension communication demo."""

from __future__ import annotations

from pydantic import BaseModel


class WriterRecord(BaseModel):
    """Structured metadata describing the written file."""

    path: str
    bytes: int
    sha256: str
    message: str
    generated_at: str
