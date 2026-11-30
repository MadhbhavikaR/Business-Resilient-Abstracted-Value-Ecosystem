"""Headless CLI commands for the workflows extension."""

from __future__ import annotations

import json
from typing import Any

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.services.brave_workflows_workflow_service import WorkflowService
from brave_workflows.workflow.brave_workflows_workflow_run_result import WorkflowRunResult

_EXIT_OK = 0
_EXIT_RUN_FAILED = 1
_EXIT_USAGE = 2


class WorkflowCliCommands:
    """Builds the workflow:list, workflow:run, and workflow:resume commands."""

    def __init__(self, service: WorkflowService) -> None:
        self._service = service

    def commands(self) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="workflow:list",
                summary="List Serverless agentic workflows",
                handler=self._list,
            ),
            CliCommand(
                name="workflow:run",
                summary="Run a Serverless agentic workflow",
                parameters=(
                    CliParameter(
                        name="workflow_id",
                        description="Workflow id from workflow:list",
                        required=True,
                        positional=True,
                    ),
                    CliParameter(
                        name="inputs",
                        description="Workflow inputs as a JSON object",
                    ),
                ),
                handler=self._run,
            ),
            CliCommand(
                name="workflow:resume",
                summary="Continue a stopped workflow run from its last checkpoint",
                parameters=(
                    CliParameter(
                        name="run_id",
                        description="Run id printed by workflow:run",
                        required=True,
                        positional=True,
                    ),
                ),
                handler=self._resume,
            ),
        )

    def _list(self, args: dict[str, str]) -> CliResult:
        workflows = self._service.list_workflows()
        lines = [workflow["id"] for workflow in workflows] or ["(no workflows)"]
        return CliResult(text="\n".join(lines), data={"workflows": workflows})

    def _run(self, args: dict[str, str]) -> CliResult:
        try:
            inputs = _parse_inputs(args.get("inputs", ""))
            result = self._service.run(args["workflow_id"], inputs)
        except ValueError as error:
            return CliResult(text=str(error), exit_code=_EXIT_USAGE)
        return self._result(result)

    def _resume(self, args: dict[str, str]) -> CliResult:
        try:
            result = self._service.resume(args["run_id"])
        except ValueError as error:
            return CliResult(text=str(error), exit_code=_EXIT_USAGE)
        return self._result(result)

    def _result(self, result: WorkflowRunResult) -> CliResult:
        exit_code = _EXIT_OK if result.status is RunStatus.SUCCEEDED else _EXIT_RUN_FAILED
        text = (
            f"run {result.run_id}: {result.status.value}"
            f"\nrun directory: {self._service.run_directory(result.run_id)}"
        )
        if result.error_message:
            text += f"\nerror: {result.error_message}"
        for warning in result.warnings:
            text += f"\nwarning: {warning}"
        if result.git_changes:
            text += "\ngit changes:\n  " + "\n  ".join(result.git_changes)
        return CliResult(
            text=text,
            data={
                "run_id": result.run_id,
                "workflow_id": result.workflow_id,
                "status": result.status.value,
                "steps": result.steps,
                "error_message": result.error_message,
                "git_changes": list(result.git_changes),
                "warnings": list(result.warnings),
                "run_directory": str(self._service.run_directory(result.run_id)),
            },
            exit_code=exit_code,
        )


def _parse_inputs(raw: str) -> dict[str, Any]:
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError(f"inputs must be valid JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise ValueError("inputs must be a JSON object")
    return parsed
