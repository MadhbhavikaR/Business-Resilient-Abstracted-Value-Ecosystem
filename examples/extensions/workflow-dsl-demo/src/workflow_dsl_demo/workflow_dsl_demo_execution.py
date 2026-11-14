from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class WorkflowExecution:
    """Captured runtime details for one workflow execution."""

    workflow_id: str
    developer: str
    track: str
    summary_markdown: str
    step_outputs: dict[str, Any]
