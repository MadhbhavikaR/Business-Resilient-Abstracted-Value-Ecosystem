"""SDK namespace for workflow execution and inspection."""

from __future__ import annotations

from brave_tui_sdk.workflow_definition import WorkflowDefinition


class TuiSdkWorkflow:
    """Workflow helper methods available to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    async def run(
        self,
        definition: WorkflowDefinition,
        context: dict[str, object] | None = None,
    ) -> object:
        """Run a workflow definition inside the current runtime.

        Args:
            definition: Workflow graph with ordered steps.
            context: Optional initial workflow context values.

        Returns:
            object: Workflow engine result payload.

        """
        return await self._runtime.workflows.run_definition(
            definition=definition,
            context=context,
            capability_invoker=None,
            app=None,
        )
