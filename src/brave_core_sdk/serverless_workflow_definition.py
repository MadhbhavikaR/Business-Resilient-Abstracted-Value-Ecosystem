"""Definition model for parsed Serverless Workflow 1.0 descriptors."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from serverlessworkflow.sdk.workflow import Workflow


@dataclass(frozen=True)
class ServerlessWorkflowDefinition:
    """Parsed workflow definition backed by SDK v2 objects."""

    workflow_id: str
    workflow: Workflow
    source_path: Path
    raw_document: dict[str, Any] | None = None

    def _metadata(self) -> dict[str, Any]:
        """Return BRAVE metadata attached to the workflow document."""
        document = getattr(self.workflow, "document", None)
        metadata = getattr(document, "metadata", None)
        return metadata if isinstance(metadata, dict) else {}

    @property
    def default_inputs(self) -> dict[str, Any]:
        """Return default workflow inputs from the ``brave.inputs`` metadata JSON."""
        encoded = self._metadata().get("brave.inputs")
        if encoded is None:
            return {}
        if not isinstance(encoded, str) or not encoded.strip():
            raise ValueError(f"workflow '{self.workflow_id}': brave.inputs must be a non-empty JSON text")
        try:
            parsed = json.loads(encoded)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"workflow '{self.workflow_id}': brave.inputs is not valid JSON: {error}"
            ) from error
        if not isinstance(parsed, dict):
            raise ValueError(f"workflow '{self.workflow_id}': brave.inputs must be an object")
        return {str(key): value for key, value in parsed.items()}

    @property
    def input_schema(self) -> dict[str, Any]:
        """Return the input schema from the ``brave.inputSchema`` metadata JSON."""
        encoded = self._metadata().get("brave.inputSchema")
        if encoded is None:
            return {}
        if not isinstance(encoded, str) or not encoded.strip():
            raise ValueError(
                f"workflow '{self.workflow_id}': brave.inputSchema must be a non-empty JSON text"
            )
        try:
            parsed = json.loads(encoded)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"workflow '{self.workflow_id}': brave.inputSchema is not valid JSON: {error}"
            ) from error
        if not isinstance(parsed, dict):
            raise ValueError(f"workflow '{self.workflow_id}': brave.inputSchema must be an object")
        return parsed
