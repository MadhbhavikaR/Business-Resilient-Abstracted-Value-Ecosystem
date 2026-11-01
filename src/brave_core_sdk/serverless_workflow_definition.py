"""Definition model for validated serverless workflow descriptors."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from serverlessworkflow.sdk.workflow import Workflow


@dataclass(frozen=True)
class ServerlessWorkflowDefinition:
    """Validated workflow definition backed by SDK objects."""

    workflow_id: str
    workflow: Workflow
    source_path: Path

    @property
    def default_inputs(self) -> dict[str, Any]:
        metadata = self.workflow.metadata if isinstance(self.workflow.metadata, dict) else {}
        encoded = metadata.get("brave.inputs")
        if not isinstance(encoded, str) or not encoded.strip():
            return {}
        try:
            parsed = json.loads(encoded)
        except json.JSONDecodeError:
            return {}
        if not isinstance(parsed, dict):
            return {}
        return {str(key): value for key, value in parsed.items()}
