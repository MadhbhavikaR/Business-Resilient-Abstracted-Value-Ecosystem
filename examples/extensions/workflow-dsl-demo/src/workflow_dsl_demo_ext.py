"""Composite onboarding workflow extension powered by Serverless Workflow SDK."""

from __future__ import annotations

import json
import re
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

from brave_core_sdk import (
    ExtensionContract,
    Output,
    ServerlessWorkflowCatalog,
    ServerlessWorkflowDefinition,
)
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from services.workflow_sdk_service import WorkflowSdkService
from workflow_screen.workflow_controller import WorkflowViewController


class WorkflowSettings(BaseModel):
    """Validated extension settings for onboarding flow."""

    default_track: str = Field(default="full")

    @field_validator("default_track")
    @classmethod
    def validate_track(cls, value: str) -> str:
        track = value.strip().lower()
        if track not in {"full", "ui", "integration"}:
            raise ValueError("default_track must be one of: full, ui, integration")
        return track


class WorkflowRequest(BaseModel):
    """Runtime wizard request submitted from input popup."""

    developer: str = Field(min_length=1, max_length=64)
    track: str

    @field_validator("developer")
    @classmethod
    def normalize_developer(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("developer is required")
        return text

    @field_validator("track")
    @classmethod
    def normalize_track(cls, value: str) -> str:
        track = value.strip().lower()
        if track not in {"full", "ui", "integration"}:
            raise ValueError("track must be one of: full, ui, integration")
        return track


@dataclass
class WorkflowExecution:
    """Captured runtime details for one workflow execution."""

    workflow_id: str
    developer: str
    track: str
    summary_markdown: str
    step_outputs: dict[str, Any]


class WorkflowContext:
    """Mutable runtime context for one workflow run."""

    def __init__(self, workflow_id: str, inputs: dict[str, Any]) -> None:
        self.workflow_id = workflow_id
        self.inputs = dict(inputs)
        self.steps: dict[str, Any] = {}

    def scope(self) -> dict[str, Any]:
        return {"workflow": {"id": self.workflow_id}, "inputs": self.inputs, "steps": self.steps}

    def assign_results(self, target_expr: str, value: Any, state_name: str) -> None:
        path = self._parse_path(target_expr)
        if path and path[0] == "steps" and len(path) >= 2:
            self.steps[path[1]] = value
            return
        self.steps[state_name] = value

    def _parse_path(self, target_expr: str) -> list[str]:
        text = target_expr.strip()
        if text.startswith("${") and text.endswith("}"):
            text = text[2:-1].strip()
        if text.startswith("."):
            text = text[1:].strip()
        return [part for part in text.split(".") if part]


class JsonInterpolator:
    """Resolves `${ .path.to.value }` expressions against workflow scope."""

    _TOKEN_PATTERN = re.compile(r"\$\{([^}]+)\}")

    def render(self, value: Any, scope: dict[str, Any]) -> Any:
        if isinstance(value, str):
            full_match = self._TOKEN_PATTERN.fullmatch(value)
            if full_match:
                return self._resolve_required(scope, full_match.group(1))
            return self._TOKEN_PATTERN.sub(
                lambda match: str(self._resolve_required(scope, match.group(1))),
                value,
            )
        if isinstance(value, dict):
            return {str(key): self.render(item, scope) for key, item in value.items()}
        if isinstance(value, list):
            return [self.render(item, scope) for item in value]
        return value

    def _resolve_required(self, scope: dict[str, Any], expr: str) -> Any:
        value = self._resolve(scope, expr)
        if value is None:
            raise KeyError(f"unknown variable '{expr.strip()}'")
        return value

    def _resolve(self, scope: dict[str, Any], expr: str) -> Any:
        key = expr.strip()
        if key.startswith("."):
            key = key[1:]
        parts = [part for part in key.split(".") if part]
        current: Any = scope
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
                continue
            return None
        return current


class WorkflowFunctionDispatcher:
    """Dispatches workflow function operations into BRAVE capabilities/commands."""

    def __init__(self, sdk: object, app: object) -> None:
        self._sdk = sdk
        self._app = app

    def execute(self, operation: str, arguments: dict[str, Any], state_name: str) -> dict[str, Any]:
        if operation.startswith("brave://capability/"):
            capability = operation.removeprefix("brave://capability/").strip()
            return self._invoke_capability(
                capability=capability, arguments=arguments, state_name=state_name
            )
        if operation == "brave://command":
            command_text = str(arguments.get("command", "")).strip()
            if not command_text:
                raise ValueError(
                    f"state '{state_name}' command operation requires 'command' argument"
                )
            return self._invoke_command(
                command_text=command_text, state_name=state_name, payload=arguments
            )
        raise ValueError(f"state '{state_name}' uses unsupported operation '{operation}'")

    def _invoke_capability(
        self,
        capability: str,
        arguments: dict[str, Any],
        state_name: str,
    ) -> dict[str, Any]:
        response = self._sdk.capabilities.invoke(capability, arguments)
        if not isinstance(response, dict):
            raise TypeError(
                f"state '{state_name}' capability '{capability}' returned non-object response"
            )
        return response

    def _invoke_command(
        self,
        command_text: str,
        state_name: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        registry = getattr(self._app, "command_registry", None)
        if registry is None:
            raise RuntimeError("command registry unavailable in current app")
        parts = shlex.split(command_text)
        if not parts:
            raise ValueError(f"state '{state_name}' command text is empty")
        command = parts[0]
        args = parts[1:]
        result = registry.execute(command=command, app=self._app, args=args, locked_mode=False)
        return {
            "command": command,
            "args": args,
            "message": str(result or ""),
            "pipe": payload.get("pipe"),
        }


class ServerlessWorkflowRunner:
    """Executes validated Serverless Workflow definitions for BRAVE demo flows."""

    def __init__(self, sdk: object, app: object) -> None:
        self._interpolator = JsonInterpolator()
        self._dispatcher = WorkflowFunctionDispatcher(sdk=sdk, app=app)

    def run(
        self,
        definition: ServerlessWorkflowDefinition,
        runtime_inputs: dict[str, Any] | None = None,
    ) -> WorkflowContext:
        inputs = dict(definition.default_inputs)
        if runtime_inputs:
            inputs.update(runtime_inputs)
        context = WorkflowContext(workflow_id=definition.workflow_id, inputs=inputs)
        functions = self._functions_by_name(definition)
        states = self._states_by_name(definition)

        current_state_name = str(definition.workflow.start or "").strip()
        if not current_state_name:
            raise ValueError(f"workflow '{definition.workflow_id}' has no start state")

        safety_counter = 0
        while current_state_name:
            safety_counter += 1
            if safety_counter > 100:
                raise RuntimeError(
                    f"workflow '{definition.workflow_id}' exceeded 100 state transitions"
                )
            state = states.get(current_state_name)
            if state is None:
                raise ValueError(
                    "workflow "
                    f"'{definition.workflow_id}' references unknown state '{current_state_name}'"
                )
            self._run_state(state=state, functions=functions, context=context)
            if bool(getattr(state, "end", False)):
                break
            current_state_name = str(getattr(state, "transition", "") or "").strip()
            if not current_state_name:
                break
        return context

    def _functions_by_name(
        self,
        definition: ServerlessWorkflowDefinition,
    ) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        for function in list(getattr(definition.workflow, "functions", []) or []):
            name = str(getattr(function, "name", "") or "").strip()
            if name:
                mapping[name] = function
        return mapping

    def _states_by_name(
        self,
        definition: ServerlessWorkflowDefinition,
    ) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        for state in list(getattr(definition.workflow, "states", []) or []):
            name = str(getattr(state, "name", "") or "").strip()
            if name:
                mapping[name] = state
        return mapping

    def _run_state(self, state: Any, functions: dict[str, Any], context: WorkflowContext) -> None:
        state_type = str(getattr(state, "type", "") or "").strip().lower()
        state_name = str(getattr(state, "name", "") or "unknown")
        if state_type != "operation":
            raise ValueError(f"state '{state_name}' has unsupported type '{state_type}'")
        actions = list(getattr(state, "actions", []) or [])
        if not actions:
            raise ValueError(f"state '{state_name}' has no actions")
        for action in actions:
            self._run_action(
                state_name=state_name, action=action, functions=functions, context=context
            )

    def _run_action(
        self,
        state_name: str,
        action: Any,
        functions: dict[str, Any],
        context: WorkflowContext,
    ) -> None:
        function_ref = getattr(action, "functionRef", None)
        if function_ref is None:
            raise ValueError(f"state '{state_name}' action has no functionRef")
        function_name = str(getattr(function_ref, "refName", "") or "").strip()
        function = functions.get(function_name)
        if function is None:
            raise ValueError(f"state '{state_name}' references unknown function '{function_name}'")
        operation = str(getattr(function, "operation", "") or "").strip()
        arguments = dict(getattr(function_ref, "arguments", {}) or {})
        rendered_args = self._interpolator.render(arguments, context.scope())
        if not isinstance(rendered_args, dict):
            raise TypeError(f"state '{state_name}' function arguments must resolve to object")
        result = self._dispatcher.execute(
            operation=operation,
            arguments=rendered_args,
            state_name=state_name,
        )
        target = self._results_target(action=action)
        context.assign_results(target_expr=target, value=result, state_name=state_name)

    def _results_target(self, action: Any) -> str:
        data_filter = getattr(action, "actionDataFilter", None)
        if data_filter is None:
            return "${ .steps.last }"
        target = str(getattr(data_filter, "results", "") or "").strip()
        if not target:
            return "${ .steps.last }"
        return target


class WorkflowDslDemoExtension(ExtensionContract):
    """Ties UI and inter-extension communication into one guided wizard."""

    _STATE_KEY = "workflow.last_execution"

    def __init__(self) -> None:
        super().__init__(
            name="workflow-dsl-demo",
            version="1.0.0",
            capabilities=("workflow.dsl.onboarding",),
            output_types=("workflow.dsl.summary",),
        )
        self._settings = WorkflowSettings()
        self._sdk = None
        self._commands_registered = False
        self._last_execution: WorkflowExecution | None = None
        self._step_keys: list[str] = []
        self._current_step_index = 0
        self._workflow_catalog = self._load_workflow_catalog()
        self._view_controller = WorkflowViewController()
        self._templates = BsmlTemplateEngine(self._view_controller.root_path())

    def on_initialize(self, config=None) -> None:
        payload = dict(config or {})
        try:
            self._settings = WorkflowSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(f"invalid workflow-dsl-demo config: {error}") from error

    def run(self, context):  # noqa: ANN001 - extension contract hook
        services = WorkflowSdkService(getattr(context, "services", None))
        self._sdk = services.get("tui.sdk")
        if self._sdk is not None:
            self._register_commands()
            self._set_ready_state()
            return []
        if self._last_execution is None:
            return []
        return [self._summary_output(self._last_execution)]

    def _register_commands(self) -> None:
        if self._commands_registered or self._sdk is None:
            return
        self._sdk.commands.register(
            "/workflow-dsl-demo:start",
            description="Start the composite onboarding wizard",
            handler=lambda app, args: self._handle_start(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("workflow.md"),
        )
        self._sdk.commands.register(
            "/workflow-dsl-demo:summary",
            description="Show the latest workflow summary",
            handler=lambda app, args: self._handle_summary(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("workflow.md"),
        )
        self._sdk.commands.register(
            "/workflow-dsl-demo:dsl",
            description="Run a workflow, '/workflow-dsl-demo:dsl <id> [key=value ...]'",
            handler=lambda app, args: self._handle_dsl(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("workflow.md"),
        )
        self._sdk.commands.register(
            "/workflow-dsl-demo:step-next",
            description="Show next workflow step output",
            handler=lambda app, args: self._handle_step_nav(app, args, step=1),
            allow_when_locked=True,
            man_page=self._load_help_page("workflow.md"),
        )
        self._sdk.commands.register(
            "/workflow-dsl-demo:step-prev",
            description="Show previous workflow step output",
            handler=lambda app, args: self._handle_step_nav(app, args, step=-1),
            allow_when_locked=True,
            man_page=self._load_help_page("workflow.md"),
        )
        self._commands_registered = True

    def _set_ready_state(self) -> None:
        if self._sdk is None:
            return
        self._sdk.status.set(self.name, "left", "Workflow wizard ready", priority=7)
        self._sdk.status.set_icon(
            self.name,
            icon_id="wizard",
            icon="🪄",
            value="Ready",
            tooltip="Composite onboarding wizard is available",
            active=True,
            priority=7,
        )

    def _handle_start(self, app: object, _args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        schema = {
            "title": "SDK Onboarding Wizard",
            "message": "Pick a track and developer label for this walkthrough.",
            "fields": [
                {
                    "name": "developer",
                    "kind": "text",
                    "label": "Developer",
                    "value": "Extension developer",
                    "required": True,
                },
                {
                    "name": "track",
                    "kind": "radio",
                    "label": "Track",
                    "value": self._settings.default_track,
                    "required": True,
                    "options": ["full", "ui", "integration"],
                },
            ],
            "submit_label": "Start wizard",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_wizard_submit(app, values),
        )
        return "opened onboarding wizard"

    def _on_wizard_submit(self, app: object, values: dict[str, object] | None) -> None:
        if values is None or self._sdk is None:
            return
        try:
            request = WorkflowRequest.model_validate(values)
            execution = self._run_workflow(
                app=app,
                workflow_id="sdk_onboarding",
                runtime_inputs={
                    "developer": request.developer,
                    "track": request.track,
                },
            )
        except (ValidationError, KeyError, ValueError, RuntimeError, TypeError) as error:
            self._sdk.notifications.push(
                severity="error",
                source=self.name,
                text=f"Workflow execution failed: {error}",
            )
            return
        self._save_execution(execution)
        self._render_step(
            app,
            execution,
            target_index=0,
        )

    def _handle_summary(self, app: object, _args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        execution = self._last_execution or self._execution_from_state()
        if execution is None:
            return "no workflow execution available"
        self._render_execution_summary(app, execution, next_command="/workflow-dsl-demo:step-next")
        return "opened workflow summary"

    def _handle_dsl(self, app: object, args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        workflow_id = "sdk_onboarding"
        runtime_inputs: dict[str, Any] = {}
        if args:
            workflow_id = str(args[0]).strip() or workflow_id
            for token in args[1:]:
                if "=" not in token:
                    continue
                key, value = token.split("=", 1)
                runtime_inputs[key.strip()] = value.strip()
        try:
            execution = self._run_workflow(
                app=app,
                workflow_id=workflow_id,
                runtime_inputs=runtime_inputs,
            )
        except (KeyError, ValueError, RuntimeError, TypeError) as error:
            return f"dsl workflow failed: {error}"
        self._save_execution(execution)
        self._render_step(app, execution, target_index=0)
        return f"executed dsl workflow: {workflow_id}"

    def _handle_step_nav(self, app: object, _args: list[str], step: int) -> str:
        execution = self._last_execution or self._execution_from_state()
        if execution is None:
            return "no workflow execution available"
        if not self._step_keys:
            self._step_keys = list(execution.step_outputs)
        if not self._step_keys:
            return "workflow has no step outputs"
        target = self._current_step_index + int(step)
        target = max(0, min(target, len(self._step_keys) - 1))
        self._render_step(app, execution, target_index=target)
        return f"opened step {target + 1}/{len(self._step_keys)}"

    def _run_workflow(
        self,
        app: object,
        workflow_id: str,
        runtime_inputs: dict[str, Any],
    ) -> WorkflowExecution:
        definition = self._workflow_catalog.get(workflow_id)
        if definition is None:
            available = ", ".join(self._workflow_catalog.ids())
            raise KeyError(f"unknown workflow '{workflow_id}'; available: {available}")

        runner = ServerlessWorkflowRunner(self._sdk, app)
        context = runner.run(definition=definition, runtime_inputs=runtime_inputs)
        summary_markdown = self._derive_summary_markdown(context)
        developer = str(context.inputs.get("developer", ""))
        track = str(context.inputs.get("track", self._settings.default_track))
        return WorkflowExecution(
            workflow_id=workflow_id,
            developer=developer,
            track=track,
            summary_markdown=summary_markdown,
            step_outputs=dict(context.steps),
        )

    def _derive_summary_markdown(self, context: WorkflowContext) -> str:
        pretty = json.dumps(context.steps, indent=2, sort_keys=True, ensure_ascii=True)
        return self._screen_template_text(
            relative_file="components/summary-template.bsml",
            values={
                "workflow_id": context.workflow_id,
                "developer": str(context.inputs.get("developer", "")),
                "track": str(context.inputs.get("track", "")),
                "step_outputs": pretty,
            },
        )

    def _save_execution(self, execution: WorkflowExecution) -> None:
        self._last_execution = execution
        self._step_keys = list(execution.step_outputs)
        self._current_step_index = 0
        if self._sdk is None:
            return
        self._sdk.state.set(self.name, self._STATE_KEY, self._execution_payload(execution))
        self._sdk.notifications.push(
            severity="success",
            source=self.name,
            text=f"Workflow '{execution.workflow_id}' completed for {execution.developer}",
            action_command="/workflow-dsl-demo:summary",
        )
        self._sdk.status.set(
            self.name,
            "left",
            f"Last run: {execution.workflow_id} ({execution.track})",
            priority=8,
        )
        self._sdk.status.set_icon(
            self.name,
            icon_id="wizard",
            icon="🪄",
            value=execution.track or "n/a",
            tooltip=f"Workflow {execution.workflow_id} completed",
            active=True,
            priority=8,
        )

    def _render_execution_summary(
        self,
        app: object,
        execution: WorkflowExecution,
        next_command: str,
    ) -> None:
        if self._sdk is None:
            return
        title_text = self._templates.render_component("components/summary-title.bsml").text
        intro_text = self._templates.render_component("components/summary-intro.bsml").text
        self._sdk.runtime.show_workspace_layout_page(
            title=self._screen_template_text("components/title-summary.bsml", {}),
            layout={
                "type": "container",
                "direction": "vertical",
                "children": [
                    {"type": "text", "value": title_text},
                    {"type": "text", "value": intro_text},
                    {"type": "markdown", "value": execution.summary_markdown},
                ],
            },
            next_command=next_command,
        )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Onboarding workflow completed")

    def _render_step(self, app: object, execution: WorkflowExecution, target_index: int) -> None:
        if self._sdk is None:
            return
        if not self._step_keys:
            self._step_keys = list(execution.step_outputs)
        if not self._step_keys:
            self._render_execution_summary(
                app,
                execution,
                next_command="/workflow-dsl-demo:summary",
            )
            return
        target_index = max(0, min(target_index, len(self._step_keys) - 1))
        self._current_step_index = target_index
        step_name = self._step_keys[target_index]
        step_payload = execution.step_outputs.get(step_name, {})
        step_json = json.dumps(step_payload, indent=2, sort_keys=True, ensure_ascii=True)
        markdown = self._screen_template_text(
            relative_file="components/step-template.bsml",
            values={
                "workflow_id": execution.workflow_id,
                "step_name": step_name,
                "position": f"{target_index + 1}/{len(self._step_keys)}",
                "step_json": step_json,
            },
        )
        previous_command = "/workflow-dsl-demo:step-prev" if target_index > 0 else ""
        next_command = (
            "/workflow-dsl-demo:step-next"
            if target_index < len(self._step_keys) - 1
            else "/workflow-dsl-demo:summary"
        )
        step_title = self._templates.render_component("components/step-title.bsml").text
        self._sdk.runtime.show_workspace_layout_page(
            title=self._screen_template_text("components/title-step.bsml", {}),
            layout={
                "type": "container",
                "direction": "vertical",
                "children": [
                    {"type": "text", "value": step_title},
                    {"type": "markdown", "value": markdown},
                ],
            },
            previous_command=previous_command,
            next_command=next_command,
        )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"workflow step {target_index + 1}/{len(self._step_keys)}")

    def _execution_from_state(self) -> WorkflowExecution | None:
        if self._sdk is None:
            return None
        payload = self._sdk.state.get(self.name, self._STATE_KEY, None)
        if not isinstance(payload, dict):
            return None
        return WorkflowExecution(
            workflow_id=str(payload.get("workflow_id", "")),
            developer=str(payload.get("developer", "")),
            track=str(payload.get("track", "")),
            summary_markdown=str(payload.get("summary_markdown", "")),
            step_outputs=dict(payload.get("step_outputs", {})),
        )

    def _execution_payload(self, execution: WorkflowExecution) -> dict[str, object]:
        return {
            "workflow_id": execution.workflow_id,
            "developer": execution.developer,
            "track": execution.track,
            "summary_markdown": execution.summary_markdown,
            "step_outputs": execution.step_outputs,
        }

    def _summary_output(self, execution: WorkflowExecution) -> Output:
        return Output(
            type_name="workflow.dsl.summary",
            producer=self.name,
            payload=self._execution_payload(execution),
        )

    def _load_workflow_catalog(self) -> ServerlessWorkflowCatalog:
        workflows_dir = Path(__file__).resolve().parent.parent / "workflows"
        return ServerlessWorkflowCatalog.load_from_directory(workflows_dir)

    def _load_help_page(self, filename: str) -> str:
        return (Path(__file__).resolve().parent.parent / "resources" / "help" / filename).read_text(
            encoding="utf-8"
        )

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)
