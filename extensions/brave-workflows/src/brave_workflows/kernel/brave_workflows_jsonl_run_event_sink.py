"""Run event sink that appends events to a JSONL file."""

from __future__ import annotations

import json
from pathlib import Path

from brave_workflows.kernel.brave_workflows_run_event import RunEvent
from brave_workflows.kernel.brave_workflows_run_event_sink import RunEventSink


class JsonlRunEventSink(RunEventSink):
    """Appends each event as one JSON line. The file is never rewritten.

    Args:
        path: File that receives the events. The parent directory must exist.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def accept(self, event: RunEvent) -> None:
        """Append one event as a JSON line."""
        line = json.dumps(event.to_dict(), sort_keys=True, separators=(",", ":"))
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
