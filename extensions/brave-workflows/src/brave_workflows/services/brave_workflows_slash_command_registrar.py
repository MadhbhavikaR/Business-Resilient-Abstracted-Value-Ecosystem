"""Registers declared workflows as TUI slash commands through ``tui.sdk``."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from brave_workflows.services.brave_workflows_slash_command_arguments import WorkflowsSlashCommandArguments
from brave_workflows.services.brave_workflows_workflow_service import WorkflowService

_TUI_SDK_SERVICE_NAME = "tui.sdk"


class WorkflowsSlashCommandRegistrar:
    """Binds each declared workflow id to a ``/<extension>:<id>`` slash command."""

    def __init__(self, sdk: Any, service: WorkflowService) -> None:
        self._sdk = sdk
        self._service = service

    @classmethod
    def from_services(cls, services: Any, service: WorkflowService) -> WorkflowsSlashCommandRegistrar | None:
        """Build a registrar when the TUI SDK is in the service registry, else ``None``."""
        if services is None or not hasattr(services, "__contains__") or _TUI_SDK_SERVICE_NAME not in services:
            return None
        return cls(services.get(_TUI_SDK_SERVICE_NAME), service)

    def register(self, workflow_ids: Iterable[str]) -> None:
        """Register one slash command per qualified workflow id."""
        for workflow_id in workflow_ids:
            self._sdk.commands.register(
                f"/{workflow_id}",
                description=f"Run the {workflow_id} workflow",
                handler=self._handler(workflow_id),
            )

    def _handler(self, workflow_id: str) -> Callable[[object, list[str]], str]:
        def handle(_app: object, args: list[str]) -> str:
            try:
                inputs = WorkflowsSlashCommandArguments.parse(args)
                result = self._service.run(workflow_id, inputs)
            except ValueError as error:
                return f"{workflow_id}: {error}"
            lines = [
                f"run {result.run_id}: {result.status.value}",
                f"run directory: {self._service.run_directory(result.run_id)}",
            ]
            if result.error_message:
                lines.append(f"error: {result.error_message}")
            return "\n".join(lines)

        return handle
