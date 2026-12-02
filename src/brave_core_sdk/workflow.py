"""SDK-backed catalog for Serverless Workflow Specification 1.0 definitions."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from serverlessworkflow.sdk.workflow import Workflow

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition


class ServerlessWorkflowCatalog:
    """Loads and indexes Serverless Workflow 1.0 definitions from a directory."""

    def __init__(self, definitions: dict[str, ServerlessWorkflowDefinition]) -> None:
        """Index parsed definitions by their document name."""
        self._definitions = dict(definitions)

    @classmethod
    def load_from_directory(cls, directory: Path) -> "ServerlessWorkflowCatalog":
        """Load all YAML workflow files in a directory."""
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"workflow directory does not exist: {directory}")
        paths = sorted([*directory.glob("*.yaml"), *directory.glob("*.yml")])
        if not paths:
            raise ValueError(f"workflow directory contains no YAML files: {directory}")
        return cls.load_from_files(paths)

    @classmethod
    def load_from_files(cls, paths: Iterable[Path]) -> "ServerlessWorkflowCatalog":
        """Parse and perform BRAVE runtime-contract checks on workflow files.

        The v2 SDK parses the Specification 1.0 document into typed workflow/task
        objects. BRAVE additionally requires a document name, at least one task,
        unique task names, and BRAVE operation calls for the current runtime.
        Unsupported task kinds fail closed instead of being silently ignored.
        """
        definitions: dict[str, ServerlessWorkflowDefinition] = {}
        for path in paths:
            try:
                workflow = Workflow.from_yaml(path.read_text(encoding="utf-8"))
            except (TypeError, ValueError) as error:
                raise ValueError(f"invalid Serverless Workflow 1.0 file '{path.name}': {error}") from error

            document = getattr(workflow, "document", None)
            dsl = str(getattr(document, "dsl", "") or "").strip()
            namespace = str(getattr(document, "namespace", "") or "").strip()
            document_version = str(getattr(document, "version", "") or "").strip()
            if dsl != "1.0.0":
                raise ValueError(f"workflow file '{path.name}' must use document.dsl '1.0.0'")
            if not namespace or not document_version:
                raise ValueError(
                    f"workflow file '{path.name}' must set document.namespace and document.version"
                )
            workflow_id = str(getattr(document, "name", "") or "").strip()
            if not workflow_id:
                raise ValueError(f"workflow file '{path.name}' has no document.name")
            if workflow_id in definitions:
                raise ValueError(f"duplicate workflow id '{workflow_id}' in '{path.name}'")

            tasks = list(getattr(workflow, "do", []) or [])
            if not tasks:
                raise ValueError(f"workflow '{workflow_id}' has no tasks in document.do")
            task_names: set[str] = set()
            for item in tasks:
                task_name = str(getattr(item, "name", "") or "").strip()
                if not task_name:
                    raise ValueError(f"workflow '{workflow_id}' contains an unnamed task")
                if task_name in task_names:
                    raise ValueError(f"workflow '{workflow_id}' has duplicate task name '{task_name}'")
                task_names.add(task_name)
                task = getattr(item, "task", None)
                operation = str(getattr(task, "call", "") or "").strip()
                if not operation.startswith("brave://"):
                    raise ValueError(
                        f"workflow '{workflow_id}' task '{task_name}' must call a brave:// operation"
                    )
                arguments = getattr(task, "with_", None) or {}
                if not isinstance(arguments, dict):
                    raise ValueError(f"workflow '{workflow_id}' task '{task_name}' with must be an object")
                then = str(getattr(task, "then", "") or "").strip()
                if then not in {"", "continue", "end"}:
                    raise ValueError(
                        f"workflow '{workflow_id}' task '{task_name}' has unsupported then directive '{then}'"
                    )

            definitions[workflow_id] = ServerlessWorkflowDefinition(
                workflow_id=workflow_id,
                workflow=workflow,
                source_path=path,
            )
        return cls(definitions=definitions)

    def get(self, workflow_id: str) -> ServerlessWorkflowDefinition | None:
        """Return the definition for a workflow id, or None when unknown."""
        return self._definitions.get(workflow_id)

    def ids(self) -> tuple[str, ...]:
        """Return all workflow ids in sorted order."""
        return tuple(sorted(self._definitions))
