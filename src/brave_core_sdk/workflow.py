"""SDK-facing adapter to load and validate Serverless Workflow definitions."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from jsonschema import Draft7Validator
from jsonschema.validators import RefResolver
from serverlessworkflow.sdk.workflow import Workflow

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
        validator = cls._build_validator()
        definitions: dict[str, ServerlessWorkflowDefinition] = {}
        for path in paths:
            workflow = Workflow.from_source(path.read_text(encoding="utf-8"))
            validator.validate(json.loads(workflow.to_json()))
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
    def _build_validator(cls) -> Draft7Validator:
        """Build a validator from the vendored 0.8 schema bundle.

        The legacy Serverless Workflow SDK calls ``jsonschema.validate``, which
        re-validates the schema against Draft 7's meta-schema on every workflow.
        Its legacy resolver fails while resolving that meta-schema itself.
        The vendored schema bundle is trusted project data, so validate workflow
        instances directly and resolve external references from local schema files.
        """
        schema_dir = cls._SCHEMA_PATH.parent
        if not cls._SCHEMA_PATH.is_file():
            raise ValueError(f"missing local workflow schema: {cls._SCHEMA_PATH}")

        schema = json.loads(cls._SCHEMA_PATH.read_text(encoding="utf-8"))
        store: dict[str, dict[str, object]] = {}
        for schema_path in schema_dir.glob("*.json"):
            document = json.loads(schema_path.read_text(encoding="utf-8"))
            schema_id = document.get("$id")
            if isinstance(schema_id, str):
                store[schema_id] = document

        schema_id = schema.get("$id")
        if isinstance(schema_id, str):
            store[schema_id] = schema

        resolver = RefResolver.from_schema(schema, store=store)
        return Draft7Validator(schema, resolver=resolver)
