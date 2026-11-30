"""SDK-facing adapter to load and validate Serverless Workflow definitions."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from serverlessworkflow.sdk.workflow import Workflow
from serverlessworkflow.sdk.workflow_validator import WorkflowValidator

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition


class ServerlessWorkflowCatalog:
    """Loads and indexes Serverless Workflow definitions from a directory."""

    _SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "serverless-workflow-0.8.json"

    def __init__(self, definitions: dict[str, ServerlessWorkflowDefinition]) -> None:
        """Index validated definitions by workflow id.

        Args:
            definitions: Mapping from workflow id to its validated definition.

        """
        self._definitions = dict(definitions)

    @classmethod
    def load_from_directory(cls, directory: Path) -> "ServerlessWorkflowCatalog":
        """Load and validate every YAML workflow in a directory.

        Args:
            directory: Directory that contains ``*.yml`` or ``*.yaml`` workflow files.

        Returns:
            A catalog indexed by workflow id.

        Raises:
            ValueError: If the directory is missing, empty, a workflow has no id, or ids collide.

        """
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"workflow directory does not exist: {directory}")
        paths = sorted(directory.glob("*.y*ml"))
        if not paths:
            raise ValueError(f"workflow directory contains no YAML files: {directory}")
        return cls.load_from_files(paths)

    @classmethod
    def load_from_files(cls, paths: Iterable[Path]) -> "ServerlessWorkflowCatalog":
        """Load and validate the given YAML workflow files.

        Args:
            paths: Workflow files, in the order that they load.

        Returns:
            A catalog indexed by workflow id.

        Raises:
            ValueError: If a file is invalid, a workflow has no id, or ids collide.

        """
        cls._prepare_validator_schema()
        definitions: dict[str, ServerlessWorkflowDefinition] = {}
        for path in paths:
            workflow = Workflow.from_source(path.read_text(encoding="utf-8"))
            WorkflowValidator(workflow).validate()
            workflow_id = str(workflow.id or "").strip()
            if not workflow_id:
                raise ValueError(f"workflow file '{path.name}' has no id")
            if workflow_id in definitions:
                raise ValueError(f"duplicate workflow id '{workflow_id}' in '{path.name}'")
            definitions[workflow_id] = ServerlessWorkflowDefinition(
                workflow_id=workflow_id,
                workflow=workflow,
                source_path=path,
            )
        return cls(definitions=definitions)

    def get(self, workflow_id: str) -> ServerlessWorkflowDefinition | None:
        """Return the definition for a workflow id, or ``None`` when unknown."""
        return self._definitions.get(workflow_id)

    def ids(self) -> tuple[str, ...]:
        """Return all workflow ids in sorted order."""
        return tuple(sorted(self._definitions))

    @classmethod
    def _prepare_validator_schema(cls) -> None:
        if WorkflowValidator.json_schema_content:
            return
        if not cls._SCHEMA_PATH.exists():
            raise ValueError(f"missing local workflow schema: {cls._SCHEMA_PATH}")
        schema = json.loads(cls._SCHEMA_PATH.read_text(encoding="utf-8"))
        if isinstance(schema, dict):
            schema["$id"] = cls._SCHEMA_PATH.resolve().as_uri()
        WorkflowValidator.json_schema_content = schema
