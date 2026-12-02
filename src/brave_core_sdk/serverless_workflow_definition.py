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
        """Return default workflow inputs from the ``brave.inputs`` metadata JSON.

        Returns:
            The parsed input mapping, or an empty dict when the metadata is absent.

        Raises:
            ValueError: When the metadata is present but is not a JSON object.

        """
        document = getattr(self.workflow, "document", None)\n        raw_metadata = getattr(document, "metadata", None)\n        metadata = raw_metadata if isinstance(raw_metadata, dict) else {}
        encoded = metadata.get("brave.inputs")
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
        """Return the input schema from the ``brave.inputSchema`` metadata JSON.

        Invalid metadata is an error, the same as ``default_inputs``, because a bad
        schema would silently change which inputs are required.

        Returns:
            The parsed schema object, or an empty dict when the metadata is absent.

        Raises:
            ValueError: When the metadata is not a JSON object.

        """
        document = getattr(self.workflow, "document", None)
        raw_metadata = getattr(document, "metadata", None)
        metadata = raw_metadata if isinstance(raw_metadata, dict) else {}
        encoded = metadata.get("brave.inputSchema")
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
