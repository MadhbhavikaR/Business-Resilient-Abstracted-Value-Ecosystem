"""Headless CLI commands for the workflow demo extension."""

from __future__ import annotations

import re
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, TypeVar

from brave_core_sdk import (
    CliCommand,
    CliParameter,
    CliResult,
    WorkflowInputError,
)
from workflow_dsl_demo.services.workflow_input_service import WorkflowInputService

_T = TypeVar("_T")
_DEFAULT_WORKFLOW_ID = "sdk_onboarding"
_EXIT_FAILED = 1
_EXIT_USAGE = 2
# Start of the SDK problem text for missing inputs. The command replaces that text.
_MISSING_PREFIX = "missing required input"

_WORKFLOW_PARAMETER = CliParameter(
    name="workflow_id",
    description="Workflow id to use",
    default=_DEFAULT_WORKFLOW_ID,
    positional=True,
)
_INPUT_JSON_PARAMETER = CliParameter(
    name="input_json",
    description="JSON object of input values, as inline JSON or the path of a JSON file",
)
_INPUT_PARAMETERS = (_WORKFLOW_PARAMETER, _INPUT_JSON_PARAMETER)
_NON_INPUT_KEYS = frozenset({"workflow_id", "input_json"})
# Names that would clash with flags the CLI already defines. Such inputs use input_json only.
_RESERVED_FLAG_NAMES = frozenset({"workflow_id", "input_json", "json", "help"})
_FLAG_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_BOOLEAN_CHOICES = ("true", "false")


class WorkflowCliCommands:
    """Build the workflow demo CLI commands. Handlers shape output; services do the work."""

    def __init__(self, inputs: WorkflowInputService) -> None:
        self._inputs = inputs

    def commands(self) -> tuple[CliCommand, ...]:
        return (*self._shared_commands(), *self._workflow_commands())

    def _workflow_commands(self) -> tuple[CliCommand, ...]:
        """Return a resolve and a save command per workflow. Each input is a flag."""
        commands: list[CliCommand] = []
        for workflow_id in self._inputs.ids():
            parameters = (*self._input_flags(workflow_id), _INPUT_JSON_PARAMETER)
            commands.append(
                CliCommand(
                    name=f"workflow-dsl-demo:{workflow_id}:inputs",
                    summary=f"Resolve the inputs of workflow '{workflow_id}' without running it",
                    parameters=parameters,
                    handler=partial(self._resolve_inputs, workflow_id=workflow_id),
                )
            )
            commands.append(
                CliCommand(
                    name=f"workflow-dsl-demo:{workflow_id}:inputs:save",
                    summary=f"Save the given input values for workflow '{workflow_id}', encrypted",
                    parameters=parameters,
                    handler=partial(self._save_inputs, workflow_id=workflow_id),
                )
            )
        return tuple(commands)

    def _input_flags(self, workflow_id: str) -> tuple[CliParameter, ...]:
        """Build one optional flag per workflow input that can be a flag name."""
        properties: dict[str, Any] = self._inputs.schema(workflow_id).get("properties", {})
        flags: list[CliParameter] = []
        for name, spec in properties.items():
            if name in _RESERVED_FLAG_NAMES or not _FLAG_NAME.match(name):
                continue
            flags.append(
                CliParameter(
                    name=name,
                    description=str(spec.get("description") or f"{spec.get('type', 'string')} input"),
                    choices=self._choices(spec),
                )
            )
        return tuple(flags)

    @staticmethod
    def _choices(spec: dict[str, Any]) -> tuple[str, ...] | None:
        if "enum" in spec:
            return tuple(str(value) for value in spec["enum"])
        if spec.get("type") == "boolean":
            return _BOOLEAN_CHOICES
        return None

    def _shared_commands(self) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="workflow-dsl-demo:workflows",
                summary="List the workflows and the inputs each one declares",
                handler=self._list_workflows,
            ),
            CliCommand(
                name="workflow-dsl-demo:inputs",
                summary="Resolve and print a workflow's inputs without running it",
                parameters=_INPUT_PARAMETERS,
                handler=self._resolve_inputs,
            ),
            CliCommand(
                name="workflow-dsl-demo:inputs:save",
                summary="Save the explicit input values encrypted, for later reuse",
                parameters=_INPUT_PARAMETERS,
                handler=self._save_inputs,
            ),
            CliCommand(
                name="workflow-dsl-demo:inputs:clear",
                summary="Delete the saved input values for a workflow",
                parameters=(_WORKFLOW_PARAMETER,),
                handler=self._clear_inputs,
            ),
            CliCommand(
                name="workflow-dsl-demo:inputs:saved",
                summary="List the names of saved input values, never their values",
                parameters=(_WORKFLOW_PARAMETER,),
                handler=self._list_saved_inputs,
            ),
        )

    def _list_workflows(self, _args: dict[str, str]) -> CliResult:
        workflows = [self._inputs.describe(workflow_id) for workflow_id in self._inputs.ids()]
        lines = []
        for workflow in workflows:
            lines.append(workflow["id"])
            for item in workflow["inputs"]:
                marker = "required" if item["required"] else f"default={item['default']}"
                lines.append(f"  {item['name']} ({item['type']}, {marker})")
        return CliResult(text="\n".join(lines), data={"workflows": workflows})

    def _resolve_inputs(self, args: dict[str, str], *, workflow_id: str | None = None) -> CliResult:
        workflow_id = workflow_id or args["workflow_id"]
        supplied = self._supplied(args)
        return self._guarded(
            workflow_id,
            lambda: self._inputs.resolve(
                workflow_id,
                supplied=supplied,
                stdin_text=self._read_json_argument(args.get("input_json")),
            ),
            lambda values: CliResult(
                text="\n".join(f"{name}={value}" for name, value in values.items()),
                data={"workflow_id": workflow_id, "inputs": values},
            ),
        )

    def _save_inputs(self, args: dict[str, str], *, workflow_id: str | None = None) -> CliResult:
        workflow_id = workflow_id or args["workflow_id"]
        supplied = self._supplied(args)
        return self._guarded(
            workflow_id,
            lambda: self._inputs.save(
                workflow_id,
                supplied=supplied,
                stdin_text=self._read_json_argument(args.get("input_json")),
            ),
            lambda _values: self._saved_result(workflow_id),
        )

    def _clear_inputs(self, args: dict[str, str]) -> CliResult:
        workflow_id = args["workflow_id"]
        return self._guarded(
            workflow_id,
            lambda: self._inputs.clear(workflow_id),
            lambda removed: CliResult(
                text=(
                    f"cleared saved inputs for {workflow_id}"
                    if removed
                    else f"no saved inputs for {workflow_id}"
                ),
                data={"workflow_id": workflow_id, "cleared": removed},
            ),
        )

    def _list_saved_inputs(self, args: dict[str, str]) -> CliResult:
        workflow_id = args["workflow_id"]
        return self._guarded(
            workflow_id,
            lambda: self._inputs.saved_names(workflow_id),
            lambda names: CliResult(
                text="\n".join(names) if names else f"no saved inputs for {workflow_id}",
                data={"workflow_id": workflow_id, "saved_names": names},
            ),
        )

    def _saved_result(self, workflow_id: str) -> CliResult:
        names = self._inputs.saved_names(workflow_id)
        return CliResult(
            text=f"saved inputs for {workflow_id}: {', '.join(names)}",
            data={"workflow_id": workflow_id, "saved_names": names},
        )

    @staticmethod
    def _guarded(
        workflow_id: str,
        action: Callable[[], _T],
        on_success: Callable[[_T], CliResult],
    ) -> CliResult:
        try:
            return on_success(action())
        except KeyError as error:
            message = str(error.args[0])
            return CliResult(
                text=message,
                data={"workflow_id": workflow_id, "errors": [message]},
                exit_code=_EXIT_USAGE,
            )
        except WorkflowInputError as error:
            if error.missing:
                return WorkflowCliCommands._missing_result(workflow_id, error)
            problems = list(error.problems)
            return CliResult(
                text="\n".join(problems),
                data={"workflow_id": workflow_id, "errors": problems},
                exit_code=_EXIT_USAGE,
            )
        except ValueError as error:
            message = str(error)
            return CliResult(
                text=message,
                data={"workflow_id": workflow_id, "errors": [message]},
                exit_code=_EXIT_FAILED,
            )
        except OSError as error:
            message = f"cannot read input file: {error}"
            return CliResult(
                text=message,
                data={"workflow_id": workflow_id, "errors": [message]},
                exit_code=_EXIT_FAILED,
            )

    @staticmethod
    def _missing_result(workflow_id: str, error: WorkflowInputError) -> CliResult:
        """Name the missing inputs and how to supply them. A missing input exits with 1."""
        missing = ", ".join(error.missing)
        other = [problem for problem in error.problems if not problem.startswith(_MISSING_PREFIX)]
        problems = [
            f"{_MISSING_PREFIX}(s): {missing}. "
            "fix: pass each one as --NAME VALUE, or give them in --input-json",
            *other,
        ]
        return CliResult(
            text="\n".join(problems),
            data={"workflow_id": workflow_id, "errors": problems, "missing": list(error.missing)},
            exit_code=_EXIT_FAILED,
        )

    @staticmethod
    def _supplied(args: dict[str, Any]) -> dict[str, str]:
        """Return the flags the user gave. Flags that were not given are left out."""
        return {
            key: str(value) for key, value in args.items() if key not in _NON_INPUT_KEYS and value is not None
        }

    @staticmethod
    def _read_json_argument(raw: str | None) -> str | None:
        """Return the JSON text. A value that names an existing file is read from that file."""
        if raw is None or raw.lstrip().startswith("{"):
            return raw
        path = Path(raw)
        if path.is_file():
            return path.read_text(encoding="utf-8")
        raise WorkflowInputError(
            [
                f"--input-json '{raw}' is neither inline JSON nor an existing file. "
                'fix: pass a JSON object such as \'{"track": "ui"}\', or the path of a JSON file'
            ]
        )
