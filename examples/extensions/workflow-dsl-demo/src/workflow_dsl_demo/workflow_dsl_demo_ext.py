"""Composite onboarding workflow extension powered by Serverless Workflow SDK."""

from __future__ import annotations

from collections.abc import Mapping

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from brave_core_sdk import (
    CliCommand,
    ExtensionContract,
    Output,
    ServerlessWorkflowCatalog,
    WorkflowInputError,
)
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from brave_examples.usecases.usecase_accordion_builder import UseCaseAccordionBuilder
from workflow_dsl_demo.services.workflow_input_service import WorkflowInputService
from workflow_dsl_demo.services.workflow_sdk_service import WorkflowSdkService
from workflow_dsl_demo.services.saved_workflow_inputs import SavedWorkflowInputs
from workflow_dsl_demo.workflow_dsl_demo_context import WorkflowContext
from workflow_dsl_demo.workflow_dsl_demo_execution import WorkflowExecution
from workflow_dsl_demo.workflow_dsl_demo_request import WorkflowRequest
from workflow_dsl_demo.workflow_dsl_demo_serverless_runner import ServerlessWorkflowRunner
from workflow_dsl_demo.workflow_dsl_demo_settings import WorkflowSettings
from workflow_dsl_demo.workflow_screen.workflow_cli import WorkflowCliCommands
from workflow_dsl_demo.workflow_screen.workflow_controller import WorkflowViewController
from workflow_dsl_demo.workflow_screen.workflow_usecase_catalog import WorkflowDemoUseCaseCatalog

# Extension folder comes from the engine context, not from this file's location.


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
        self._extension_root: Path | None = None
        self._commands_registered = False
        self._last_execution: WorkflowExecution | None = None
        self._step_keys: list[str] = []
        self._current_step_index = 0
        self._workflow_catalog: ServerlessWorkflowCatalog | None = None
        self._input_service: WorkflowInputService | None = None
        self._view_controller = WorkflowViewController()
        self._templates = BsmlTemplateEngine(self._view_controller.root_path())

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return WorkflowCliCommands(self._inputs()).commands()

    def provide_services(self, context: object) -> dict[str, object]:
        root = getattr(context, "root", None)
        if root is None:
            raise RuntimeError(
                "workflow-dsl-demo root is not set. "
                "fix: run the extension through the engine so the context provides its root"
            )
        self._workflow_catalog = self._load_workflow_catalog(root)
        store = WorkflowSdkService(getattr(context, "services", None)).get("secrets.store")
        saved = SavedWorkflowInputs(store) if store is not None else None
        self._input_service = WorkflowInputService(self._workflow_catalog, saved_inputs=saved)
        return {}

    def on_initialize(self, config: object | None = None) -> None:
        payload = dict(config or {})
        try:
            self._settings = WorkflowSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(f"invalid workflow-dsl-demo config: {error}") from error

    def run(self, context: object) -> list[Output]:
        self._extension_root = getattr(context, "root", None)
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
        self._sdk.commands.register(
            "/workflow-dsl-demo:usecases",
            description="Show the workflow component use case showcase",
            handler=lambda app, args: self._handle_usecases(app, args),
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

    def _handle_usecases(self, app: object, _args: list[str]) -> str:
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_layout_page(
                title="Workflow component use cases",
                layout=UseCaseAccordionBuilder().layout(WorkflowDemoUseCaseCatalog().usecases()),
                next_command="/workflow-dsl-demo:start",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Rendered workflow use case showcase")
        return "rendered workflow use case showcase"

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
        if args:
            workflow_id = str(args[0]).strip() or workflow_id
        supplied: dict[str, str] = {}
        for token in args[1:]:
            if "=" not in token:
                return f"invalid input '{token}': expected key=value"
            key, value = token.split("=", 1)
            supplied[key.strip()] = value.strip()
        try:
            values = self._inputs().resolve(workflow_id, supplied=supplied)
        except WorkflowInputError as error:
            only_missing = bool(error.missing) and len(error.problems) == 1
            if not only_missing:
                return f"dsl workflow failed: {'; '.join(error.problems)}"
            self._open_missing_inputs_popup(app, workflow_id, supplied, error.missing)
            return f"asked for missing inputs: {', '.join(error.missing)}"
        except (KeyError, ValueError) as error:
            return f"dsl workflow failed: {error.args[0] if error.args else error}"
        return self._execute_dsl(app, workflow_id, values)

    def _execute_dsl(self, app: object, workflow_id: str, values: dict[str, Any]) -> str:
        try:
            execution = self._run_workflow(
                app=app,
                workflow_id=workflow_id,
                runtime_inputs=values,
            )
        except (KeyError, ValueError, RuntimeError, TypeError) as error:
            return f"dsl workflow failed: {error}"
        self._save_execution(execution)
        self._render_step(app, execution, target_index=0)
        return f"executed dsl workflow: {workflow_id}"

    def _open_missing_inputs_popup(
        self,
        app: object,
        workflow_id: str,
        supplied: dict[str, str],
        missing: tuple[str, ...],
    ) -> None:
        if self._sdk is None:
            return
        properties = self._inputs().schema(workflow_id).get("properties", {})
        schema = {
            "title": f"{workflow_id} inputs",
            "message": "Enter the inputs this workflow needs.",
            "fields": [self._popup_field(name, properties[name]) for name in missing],
            "submit_label": "Run workflow",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda answers: self._on_missing_inputs_submit(app, workflow_id, supplied, answers),
        )

    @staticmethod
    def _popup_field(name: str, spec: dict[str, Any]) -> dict[str, Any]:
        field: dict[str, Any] = {
            "name": name,
            "label": spec.get("description", name),
            "required": True,
        }
        options = spec.get("enum")
        if options:
            field.update(
                kind="radio",
                options=[str(option) for option in options],
                value=str(spec.get("default", options[0])),
            )
        else:
            field.update(kind="text", value=str(spec.get("default", "")))
        return field

    def _on_missing_inputs_submit(
        self,
        app: object,
        workflow_id: str,
        supplied: dict[str, str],
        answers: dict[str, object] | None,
    ) -> None:
        if answers is None or self._sdk is None:
            return
        merged = {**supplied, **{key: str(value) for key, value in answers.items()}}
        try:
            values = self._inputs().resolve(workflow_id, supplied=merged)
        except (KeyError, ValueError) as error:
            self._sdk.notifications.push(
                severity="error",
                source=self.name,
                text=f"Workflow inputs invalid: {error}",
            )
            return
        message = self._execute_dsl(app, workflow_id, values)
        self._sdk.notifications.push(severity="info", source=self.name, text=message)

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
        definition = self._inputs().definition(workflow_id)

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

    def _load_workflow_catalog(self, root: Path) -> ServerlessWorkflowCatalog:
        workflows_dir = root / "workflows"
        return ServerlessWorkflowCatalog.load_from_directory(workflows_dir)

    def _inputs(self) -> WorkflowInputService:
        if self._input_service is None:
            raise RuntimeError(
                "workflow inputs are not loaded. "
                "fix: run the extension through the engine so provide_services loads its workflows"
            )
        return self._input_service

    def _load_help_page(self, filename: str) -> str:
        if self._extension_root is None:
            raise RuntimeError(
                "workflow-dsl-demo root is not set. "
                "fix: run the extension through the engine so the context provides its root."
            )
        return (self._extension_root / "resources" / "help" / filename).read_text(encoding="utf-8")

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)
