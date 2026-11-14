"""Reader report model for the inter-extension communication demo."""

from __future__ import annotations

from pydantic import BaseModel


class ReaderReport(BaseModel):
    """Structured metadata + preview used for read capability/commands."""

    path: str
    bytes: int
    sha256: str
    message: str
    generated_at: str
    preview: str
