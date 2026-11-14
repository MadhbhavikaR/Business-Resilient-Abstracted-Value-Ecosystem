"""Internal file record for the inter-extension communication demo."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileRecord:
    """Internal record used by writer and its shared service."""

    path: Path
    content: dict[str, object]
    sha256: str
