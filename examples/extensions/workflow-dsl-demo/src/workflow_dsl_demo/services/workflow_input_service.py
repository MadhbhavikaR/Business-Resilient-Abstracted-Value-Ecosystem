"""Workflow lookup and input resolution shared by the TUI and CLI adapters."""

from __future__ import annotations

import json
from typing import Any

from brave_core_sdk import (
    ServerlessWorkflowCatalog,
    ServerlessWorkflowDefinition,
    WorkflowInputResolver,
)
from workflow_dsl_demo.services.saved_workflow_inputs import SavedWorkflowInputs

_SAVED_UNAVAILABLE = (
    "no secret store is registered, so workflow inputs cannot be saved. "
    "fix: start the platform with a secret store (BRAVE_MASTER_KEY_MODE=env or prompt)"
)


class WorkflowInputService:
    """Look up workflows and resolve their inputs. Adapters call this and do not parse schemas."""

    def __init__(
        self,
        catalog: ServerlessWorkflowCatalog,
        saved_inputs: SavedWorkflowInputs | None = None,
    ) -> None:
        self._catalog = catalog
        self._resolver = WorkflowInputResolver()
        self._saved_inputs = saved_inputs

    def ids(self) -> tuple[str, ...]:
        return self._catalog.ids()

    def definition(self, workflow_id: str) -> ServerlessWorkflowDefinition:
        definition = self._catalog.get(workflow_id)
        if definition is None:
            available = ", ".join(self._catalog.ids())
            raise KeyError(f"unknown workflow '{workflow_id}'; available: {available}")
        return definition

    def schema(self, workflow_id: str) -> dict[str, Any]:
        return self.definition(workflow_id).input_schema

    def resolve(
        self,
        workflow_id: str,
        supplied: dict[str, str] | None = None,
        stdin_text: str | None = None,
    ) -> dict[str, Any]:
        """Resolve inputs. Order: supplied, JSON text, saved, then default.

        Without a registered secret store there are no saved values to reuse.
        """
        return self._resolver.resolve(
            self.schema(workflow_id),
            supplied=supplied,
            stdin_text=stdin_text,
            saved=self._saved_values(workflow_id),
        )

    def save(
        self,
        workflow_id: str,
        supplied: dict[str, str] | None = None,
        stdin_text: str | None = None,
    ) -> dict[str, Any]:
        """Validate the inputs, then save the values that were given explicitly.

        Only explicit values are saved. Defaults are not frozen into the store.
        Nothing is saved when the inputs do not resolve.
        """
        values = self.resolve(workflow_id, supplied=supplied, stdin_text=stdin_text)
        explicit = set(supplied or {}) | self._stdin_keys(stdin_text)
        to_save = {name: values[name] for name in explicit if name in values}
        self._require_saved_inputs().save(workflow_id, to_save)
        return values

    def clear(self, workflow_id: str) -> bool:
        """Delete saved values for a workflow. Return ``False`` when none existed."""
        return self._require_saved_inputs().clear(workflow_id)

    def saved_names(self, workflow_id: str) -> list[str]:
        """Return the names of saved inputs, never their values."""
        return self._require_saved_inputs().names(workflow_id)

    def _saved_values(self, workflow_id: str) -> dict[str, Any] | None:
        if self._saved_inputs is None:
            return None
        return self._saved_inputs.load(workflow_id)

    def _require_saved_inputs(self) -> SavedWorkflowInputs:
        if self._saved_inputs is None:
            raise ValueError(_SAVED_UNAVAILABLE)
        return self._saved_inputs

    @staticmethod
    def _stdin_keys(stdin_text: str | None) -> set[str]:
        if not stdin_text or not stdin_text.strip():
            return set()
        parsed = json.loads(stdin_text)
        return set(parsed) if isinstance(parsed, dict) else set()

    def describe(self, workflow_id: str) -> dict[str, Any]:
        """Return the workflow id and its declared inputs as plain data."""
        schema = self.schema(workflow_id)
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))
        inputs = [
            {
                "name": name,
                "type": spec.get("type", "string"),
                "required": name in required,
                "default": spec.get("default"),
                "description": spec.get("description", ""),
            }
            for name, spec in properties.items()
        ]
        return {"id": workflow_id, "inputs": inputs}
