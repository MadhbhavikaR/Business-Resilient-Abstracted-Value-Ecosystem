"""Model contract for log-viewer component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LogViewerComponentModel:
    """Typed log-viewer contract values passed across controller/service."""

    region: str = "log-viewer-region"
