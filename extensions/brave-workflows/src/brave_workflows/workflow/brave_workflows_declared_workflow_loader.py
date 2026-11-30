"""Loads the workflow files that extensions declare in their manifests."""

from __future__ import annotations

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition
from brave_core_sdk.workflow import ServerlessWorkflowCatalog


class WorkflowsDeclaredWorkflowLoader:
    """Maps every declared workflow to ``<extension>:<workflow-id>``."""

    def load(self, registry: object) -> dict[str, ServerlessWorkflowDefinition]:
        """Return the declared definitions keyed by their qualified id.

        Args:
            registry: The engine extension registry. It exposes ``names`` and ``get(name)``.
                Each manifest exposes ``workflow_files()``.

        Raises:
            ValueError: If a declared workflow file is invalid or ids collide inside one extension.

        """
        declared: dict[str, ServerlessWorkflowDefinition] = {}
        for owner in registry.names:
            files = registry.get(owner).workflow_files()
            if not files:
                continue
            catalog = ServerlessWorkflowCatalog.load_from_files(files)
            for local_id in catalog.ids():
                definition = catalog.get(local_id)
                if ":" in local_id:
                    raise ValueError(
                        f"workflow id '{local_id}' in '{owner}' must not contain ':'. fix: rename the id"
                    )
                qualified_id = f"{owner}:{local_id}"
                declared[qualified_id] = ServerlessWorkflowDefinition(
                    workflow_id=qualified_id,
                    workflow=definition.workflow,
                    source_path=definition.source_path,
                )
        return declared
