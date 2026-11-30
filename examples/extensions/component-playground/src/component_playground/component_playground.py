"""SDK-first showcase extension for BRAVE example authors."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path

from pydantic import ValidationError

from brave_core_sdk import CliCommand, ExtensionContract, Output
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from component_playground.component_playground_cli import ComponentPlaygroundCliCommands
from component_playground.component_playground_usecase_accordion_builder import UseCaseAccordionBuilder
from component_playground.component_samples import (
    GENERIC_COMPONENT_SAMPLES,
    GENERIC_USECASE_OPTIONS,
    GENERIC_USECASE_VALUES,
    GENERIC_VARIANT_SAMPLES,
    VARIANT_DIFFERENCES,
)
from component_playground.sample_interactions import SampleInteractionHandler
from component_playground.playground_models.component_page_descriptor import ComponentPageDescriptor
from component_playground.playground_models.component_playground_settings import ComponentPlaygroundSettings
from component_playground.playground_models.playground_use_case_descriptor import UseCaseDescriptor
from component_playground.playground_models.snippet_selection import SnippetSelection
from component_playground.playground_screen.playground_controller import PlaygroundViewController
from component_playground.services.playground_sdk_service import PlaygroundSdkService
from component_playground.services.snippet_catalog import SnippetCatalog

# Components whose /demo field reads the progress row of GENERIC_USECASE_VALUES.
_DEMO_VALUE_SOURCE: dict[str, str] = {"spinner": "progress", "sparkline": "progress"}
_DIAGRAM_SCREEN_ID = "component-playground-diagram"
_DIAGRAM_ELEMENT_ID = "component-playground-diagram"
_DIAGRAM_OPEN_BUTTON_ID = "component-playground-open-viewer"
_DIAGRAM_KEY = "v"
_MERMAID_OPEN_EVENT = "mermaid.open"


class ComponentPlaygroundExtension(ExtensionContract):
    """Primary SDK component playground extension for extension developers."""

    def __init__(self) -> None:
        super().__init__(
            name="component-playground",
            version="3.1.0",
            capabilities=("component.playground.showcase", "component.playground.preview"),
            output_types=("component.playground.message", "component.playground.report"),
        )
        self._settings = ComponentPlaygroundSettings()
        self._commands_registered = False
        self._capability_registered = False
        self._root: Path | None = None
        self._sdk = None
        self._view_controller = PlaygroundViewController()
        self._templates = BsmlTemplateEngine(self._screen_root())
        self._catalog = SnippetCatalog(self._templates)
        self._component_pages: tuple[ComponentPageDescriptor, ...] = ()
        self._component_index: dict[str, int] = {}
        self._mermaid_viewers: dict[str, dict[str, object]] = {}
        self._set_component_pages(self._build_component_pages())
        self._current_component_page = 0

    def _set_component_pages(self, pages: tuple[ComponentPageDescriptor, ...]) -> None:
        self._component_pages = pages
        self._component_index = {page.component_type: index for index, page in enumerate(pages)}

    def on_initialize(self, config: object | None = None) -> None:
        payload = dict(config or {})
        try:
            self._settings = ComponentPlaygroundSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(f"invalid component-playground config: {error}") from error

    def run(self, context: object) -> list[Output]:
        self._root = getattr(context, "root", None)
        self._sdk = PlaygroundSdkService(getattr(context, "services", None)).get("tui.sdk")
        if self._sdk is not None:
            # Rebuild the pages now that the SDK can draw the Mermaid diagrams.
            self._set_component_pages(self._build_component_pages())
            self._register_capability()
            self._register_commands()
            self._set_tui_ready_state()
            return []
        return self._build_cli_outputs()

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return ComponentPlaygroundCliCommands(self._component_pages).commands()

    def _register_commands(self) -> None:
        if self._commands_registered or self._sdk is None:
            return
        self._sdk.commands.register(
            "/component-playground:overview",
            description="Open SDK showcase overview in workspace",
            handler=lambda app, args: self._handle_overview(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("overview.md"),
        )
        self._sdk.commands.register(
            "/component-playground:snippets",
            description="List curated snippet keys for extension authors",
            handler=lambda app, args: self._handle_snippet_list(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("snippets.md"),
        )
        self._sdk.commands.register(
            "/component-playground:snippet",
            description="Render one snippet with preview + source side-by-side",
            handler=lambda app, args: self._handle_snippet(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("snippets.md"),
        )
        self._sdk.commands.register(
            "/component-playground:components",
            description="Show BSML/TCSS component showcase for extension authors",
            handler=lambda app, args: self._handle_components(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._sdk.commands.register(
            "/component-playground:diagram",
            description="Open an interactive Mermaid canvas in a workspace screen",
            handler=lambda app, args: self._handle_diagram(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._sdk.commands.register(
            "/component-playground:playground",
            description="Open one-page-per-component showcase with split render/code panes",
            handler=lambda app, args: self._handle_playground(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._sdk.commands.register(
            "/component-playground:next",
            description="Open the next component page in the playground",
            handler=lambda app, args: self._handle_component_nav(app, args, step=1),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._sdk.commands.register(
            "/component-playground:prev",
            description="Open the previous component page in the playground",
            handler=lambda app, args: self._handle_component_nav(app, args, step=-1),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._sdk.commands.register(
            "/component-playground:demo",
            description=("Run one component usecase form: /component-playground:demo <component> <usecase>"),
            handler=lambda app, args: self._handle_demo_usecase(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("components.md"),
        )
        self._commands_registered = True

    def _register_capability(self) -> None:
        if self._capability_registered or self._sdk is None:
            return
        self._sdk.capabilities.register(
            self.name,
            "component.playground.preview",
            self._handle_snippet_capability,
        )
        self._capability_registered = True

    def _set_tui_ready_state(self) -> None:
        if self._sdk is None:
            return
        self._sdk.status.set(self.name, "left", "SDK showcase ready", priority=5)
        self._sdk.status.set_icon(
            self.name,
            icon_id="showcase-mode",
            icon="🧭",
            value="Demo",
            tooltip="Component playground commands are registered",
            active=True,
            priority=5,
        )

    def _handle_overview(self, app: object, _args: list[str]) -> str:
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_markdown_page(
                self._screen_template_text("components/title-overview.bsml", {}),
                self._catalog.overview_markdown(),
                next_command="/component-playground:snippet status-footer",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Opened component playground overview")
        return "opened component playground overview"

    def _handle_snippet_list(self, app: object, _args: list[str]) -> str:
        lines: list[str] = []
        for key in self._catalog.keys():
            descriptor = self._catalog.descriptor(key)
            lines.append(f"- `{key}` — {descriptor.title}")
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_markdown_page(
                self._screen_template_text("components/title-snippets.bsml", {}),
                self._screen_template_text(
                    relative_file="components/snippets-template.bsml",
                    values={"snippet_lines": "\n".join(lines)},
                ),
                next_command=f"/component-playground:snippet {self._settings.snippet}",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Opened snippet catalog")
        return "opened snippet catalog"

    def _handle_snippet(self, app: object, args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        if args:
            return self._render_snippet(app, args[0])

        schema = {
            "title": "Choose a snippet",
            "message": "Select one snippet to render with preview + code.",
            "fields": [
                {
                    "name": "snippet",
                    "kind": "dropdown",
                    "label": "Snippet",
                    "value": self._settings.snippet,
                    "required": True,
                    "options": self._catalog.keys(),
                }
            ],
            "submit_label": "Show snippet",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_snippet_pick(app, values),
        )
        return "opened snippet selector"

    def _handle_components(self, app: object, _args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        self._render_component_page(app, self._current_component_page)
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Opened BSML component showcase")
        return "opened bsml component showcase"

    def _handle_diagram(self, _app: object, _args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        screen_dir = Path(__file__).resolve().parent / "playground_screen"
        self._sdk.runtime.open_workspace_screen(
            screen_id=_DIAGRAM_SCREEN_ID,
            bsml_path=str(screen_dir / "components" / "diagram-canvas-demo.bsml"),
            tcss_path=str(screen_dir / "playground.tcss"),
            model={},
            on_event=self._on_diagram_event,
            key_bindings={_DIAGRAM_KEY: _DIAGRAM_OPEN_BUTTON_ID},
        )
        return "opened interactive mermaid diagram"

    def _on_diagram_event(self, element_id: str, payload: dict[str, object]) -> None:
        if self._sdk is None:
            return
        source = str(GENERIC_USECASE_VALUES["mermaid"]["baseline"])
        if payload.get("event") == "ready":
            self._sdk.canvas.attach_diagram(_DIAGRAM_SCREEN_ID, _DIAGRAM_ELEMENT_ID, source)
        elif payload.get("event") == "click" and element_id == _DIAGRAM_OPEN_BUTTON_ID:
            self._sdk.canvas.open_viewer(source)

    def _handle_playground(self, app: object, _args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        self._render_component_page(app, 0)
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Opened component playground")
        return "opened component playground"

    def _handle_component_nav(self, app: object, _args: list[str], step: int) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        if not self._component_pages:
            return "component pages unavailable"
        target = self._current_component_page + int(step)
        target = max(0, min(target, len(self._component_pages) - 1))
        self._render_component_page(app, target)
        return f"opened component page {target + 1}/{len(self._component_pages)}"

    def _handle_demo_usecase(self, app: object, args: list[str]) -> str:
        if self._sdk is None:
            return "tui sdk unavailable"
        if len(args) < 2:
            return "usage: /component-playground:demo <component> <usecase>"
        component = str(args[0]).strip().lower()
        usecase = str(args[1]).strip().lower()
        page_index = self._component_index.get(component)
        if page_index is None:
            available = ", ".join(self._component_index)
            return f"unknown component '{component}'. available: {available}"
        page = self._component_pages[page_index]
        selected = next((item for item in page.usecases if item.key == usecase), None)
        if selected is None:
            available = ", ".join(item.key for item in page.usecases)
            return f"unknown usecase '{usecase}' for {component}. available: {available}"
        self._sdk.runtime.open_input_form_popup(
            schema=selected.schema,
            validator=self._playground_validator,
            on_done=lambda values: self._on_usecase_done(app, page_index, selected, values),
        )
        return f"opened demo form for {component}:{usecase}"

    def _on_usecase_done(
        self,
        app: object,
        page_index: int,
        usecase: UseCaseDescriptor,
        values: dict[str, object] | None,
    ) -> None:
        if values is None or self._sdk is None:
            return
        payload_json = json.dumps(values, indent=2, sort_keys=True, ensure_ascii=True)
        rendered_markdown = "\n".join(
            [
                f"# component type: {self._component_pages[page_index].component_type}",
                "",
                f"## usecase result: {usecase.title}",
                "",
                "```json",
                payload_json,
                "```",
            ]
        )
        code_markdown = self._code_markdown_for_usecase(usecase)
        self._sdk.runtime.show_workspace_layout_page(
            title=self._screen_template_text(
                "components/title-usecase-result.bsml",
                {
                    "component_type": self._component_pages[page_index].component_type,
                    "usecase_key": usecase.key,
                },
            ),
            layout=self._layout_for_usecase_result(rendered_markdown, code_markdown),
            previous_command="/component-playground:prev",
            next_command="/component-playground:next",
        )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"Captured values for {usecase.key}")

    def _render_component_page(self, app: object, index: int) -> None:
        if self._sdk is None or not self._component_pages:
            return
        index = max(0, min(index, len(self._component_pages) - 1))
        self._current_component_page = index
        page = self._component_pages[index]
        previous_command = "/component-playground:prev" if index > 0 else ""
        next_command = "/component-playground:next" if index < len(self._component_pages) - 1 else ""
        self._sdk.runtime.show_workspace_layout_page(
            title=self._screen_template_text(
                "components/title-component-page.bsml",
                {"index": str(index + 1), "total": str(len(self._component_pages))},
            ),
            layout=self._layout_for_component_page(page, app),
            previous_command=previous_command,
            next_command=next_command,
        )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"component page: {page.component_type}")

    def _layout_for_usecase_result(
        self,
        rendered_markdown: str,
        code_markdown: str,
    ) -> dict[str, object]:
        return {
            "type": "container",
            "direction": "horizontal",
            "children": [
                {
                    "type": "scroll",
                    "classes": "workspace-pane workspace-pane--render",
                    "child": {"type": "markdown", "value": rendered_markdown},
                },
                {
                    "type": "scroll",
                    "classes": "workspace-pane workspace-pane--code",
                    "child": {"type": "markdown", "value": code_markdown},
                },
            ],
        }

    def _layout_for_component_page(
        self,
        page: ComponentPageDescriptor,
        app: object | None = None,
    ) -> dict[str, object]:
        header = self._screen_component_element("components/page-header.bsml")
        notes_heading = self._screen_component_element("components/page-notes.bsml")
        intro = (
            f"{header}"
            f"<h2>{escape(page.component_type)}</h2>"
            "<h3>How it works</h3>"
            f'<p class="component-playground-body">{escape(page.how_it_works)}</p>'
            f"{notes_heading}"
            f'<p class="component-playground-body">{escape(page.notes)}</p>'
        )
        accordion = UseCaseAccordionBuilder(
            accordion_id="component-playground-usecases",
            item_class="component-playground-usecase",
            split_class="component-playground-usecase-split",
            show_description=True,
        ).markup(page.usecases)
        markup = (
            '<vstack id="component-playground-page" class="component-playground-page">'
            f"{intro}{accordion}</vstack>"
        )
        layout: dict[str, object] = {"type": "bsml", "value": markup}
        handlers: dict[str, object] = {_MERMAID_OPEN_EVENT: self._on_mermaid_open}
        if app is not None:
            handlers.update(SampleInteractionHandler(app).handlers())
        layout["event_handlers"] = handlers
        return layout

    def _playground_intro_markdown(self) -> str:
        return "\n".join(
            [
                "# Component Playground Interactive Playground",
                "",
                "This command opens one schema form that covers the main component",
                "input contracts in a single interaction.",
                "",
                "Use this to quickly test:",
                "- text/password/textarea/number",
                "- radio/checkbox/dropdown/tabs",
                "- date/time/calendar-style values",
                "",
                "For explicit BSML event attributes (`onchange`, `onsubmit`, `oninvalid`),",
                "see each page's Python logic and event payload sections.",
            ]
        )

    def _playground_schema(self) -> dict[str, object]:
        return {
            "title": "Component Playground Components Playground",
            "message": "Fill values and submit to inspect normalized payloads.",
            "layout": "accordion",
            "submit_label": "Render Results",
            "cancel_label": "Cancel",
            "sections": [
                {
                    "id": "inputs",
                    "label": "Input Controls",
                    "fields": [
                        {
                            "name": "name",
                            "kind": "text",
                            "label": "Name",
                            "required": True,
                            "value": "Developer",
                        },
                        {
                            "name": "secret",
                            "kind": "password",
                            "label": "Password",
                            "value": "",
                        },
                        {
                            "name": "notes",
                            "kind": "textarea",
                            "label": "Notes",
                            "value": "Playground run",
                        },
                        {
                            "name": "count",
                            "kind": "number",
                            "label": "Count",
                            "required": True,
                            "value": 3,
                            "min": 1,
                            "max": 9,
                        },
                    ],
                },
                {
                    "id": "choices",
                    "label": "Selection Controls",
                    "fields": [
                        {
                            "name": "region",
                            "kind": "dropdown",
                            "label": "Region",
                            "required": True,
                            "value": "eu",
                            "options": ["eu", "us"],
                        },
                        {
                            "name": "mode",
                            "kind": "radio",
                            "label": "Mode",
                            "required": True,
                            "value": "all",
                            "options": ["all", "banner", "table"],
                        },
                        {
                            "name": "accepted",
                            "kind": "checkbox",
                            "label": "Accepted",
                            "value": True,
                        },
                        {
                            "name": "tags",
                            "kind": "multiselect",
                            "label": "Tags",
                            "options": ["reference", "demo", "docs"],
                            "value": ["reference"],
                        },
                        {
                            "name": "accent",
                            "kind": "combo",
                            "label": "Accent",
                            "options": ["cyan", "magenta", "green", "yellow"],
                            "value": "cyan",
                        },
                    ],
                },
                {
                    "id": "schedule",
                    "label": "Picker-Like Values",
                    "fields": [
                        {
                            "name": "start_date",
                            "kind": "date",
                            "label": "Start Date",
                            "placeholder": "YYYY-MM-DD",
                            "required": True,
                            "regex": r"\d{4}-\d{2}-\d{2}",
                            "value": "2026-10-26",
                        },
                        {
                            "name": "start_time",
                            "kind": "time",
                            "label": "Start Time",
                            "placeholder": "HH:MM",
                            "required": True,
                            "regex": r"\d{2}:\d{2}",
                            "value": "10:30",
                        },
                        {
                            "name": "billing_date",
                            "kind": "calendar",
                            "label": "Calendar Date",
                            "placeholder": "Select date",
                            "required": True,
                            "regex": r"\d{4}-\d{2}-\d{2}",
                            "value": "2026-10-15",
                        },
                    ],
                },
            ],
        }

    def _playground_validator(self, values: dict[str, object]) -> str:
        start_date = str(values.get("start_date", "")).strip()
        billing_date = str(values.get("billing_date", "")).strip()
        if start_date and billing_date and billing_date < start_date:
            return "Calendar Date must be on or after Start Date"
        return ""

    def _on_playground_done(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        payload_json = json.dumps(values, indent=2, sort_keys=True)
        markdown = self._screen_template_text(
            relative_file="components/playground-results-template.bsml",
            values={"payload_json": payload_json},
        )
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_markdown_page(
                title=self._screen_template_text("components/title-playground-results.bsml", {}),
                markdown=markdown,
                next_command="/component-playground:components",
            )
            self._sdk.status.set(self.name, "left", "Playground submitted", priority=6)
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Playground values captured")

    def _on_snippet_pick(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        selected = str(values.get("snippet", self._settings.snippet))
        self._render_snippet(app, selected)

    def _render_snippet(self, app: object, snippet_key: str) -> str:
        try:
            request = SnippetSelection(snippet=snippet_key)
            rendered_markdown = self._catalog.rendered_markdown_for(request.snippet)
            code_markdown = self._catalog.code_markdown_for(request.snippet)
        except (ValidationError, KeyError) as error:
            return f"snippet error: {error}"

        if self._sdk is not None:
            self._sdk.runtime.show_workspace_layout_page(
                title=self._screen_template_text(
                    "components/title-snippet.bsml",
                    {"snippet": request.snippet},
                ),
                layout=self._layout_for_usecase_result(rendered_markdown, code_markdown),
                next_command="/component-playground:snippets",
                previous_command="/component-playground:overview",
            )
            self._sdk.status.set(
                self.name,
                "left",
                f"Snippet rendered: {request.snippet}",
                priority=6,
            )
            self._sdk.status.set_icon(
                self.name,
                icon_id="snippet",
                icon="📄",
                value=request.snippet,
                tooltip=f"Last rendered snippet: {request.snippet}",
                active=True,
                priority=6,
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"Rendered snippet '{request.snippet}'")
        return f"rendered snippet '{request.snippet}'"

    def _handle_snippet_capability(self, payload: dict[str, object]) -> dict[str, object]:
        requested = str(payload.get("snippet", self._settings.snippet))
        try:
            descriptor = self._catalog.descriptor(requested)
        except KeyError:
            return {
                "ok": False,
                "error": f"unknown snippet '{requested}'",
                "available": self._catalog.keys(),
            }
        return {
            "ok": True,
            "snippet": descriptor.key,
            "title": descriptor.title,
            "markdown": self._catalog.markdown_for(descriptor.key),
        }

    def _build_component_pages(self) -> tuple[ComponentPageDescriptor, ...]:
        def input_schema(title: str, field: dict[str, object]) -> dict[str, object]:
            return {
                "title": title,
                "message": "Validate and submit this usecase.",
                "fields": [field],
                "submit_label": "Render result",
                "cancel_label": "Cancel",
            }

        pages: list[ComponentPageDescriptor] = []
        pages.append(
            ComponentPageDescriptor(
                component_type="input",
                how_it_works=self._screen_component_text("components/input-how-it-works.bsml"),
                notes=self._screen_component_text("components/input-notes.bsml"),
                usecases=(
                    UseCaseDescriptor(
                        key="basic",
                        title=self._screen_component_text("components/input-basic-title.bsml"),
                        description=self._screen_component_text("components/input-basic-description.bsml"),
                        bsml='<input id="dev-name" name="developer_name" required />',
                        tcss="#dev-name { width: 100%; }",
                        python_logic=self._screen_component_text("components/input-basic-python-logic.bsml"),
                        usage=self._screen_component_text("components/input-basic-event-payload.bsml"),
                        schema=input_schema(
                            self._screen_template_text(
                                "components/usecase-schema-title-template.bsml",
                                {"component": "Input", "usecase": "basic"},
                            ),
                            {
                                "name": "developer_name",
                                "kind": "text",
                                "label": "Developer name",
                                "required": True,
                                "value": "Ada",
                            },
                        ),
                    ),
                    UseCaseDescriptor(
                        key="pattern",
                        title=self._screen_component_text("components/input-pattern-title.bsml"),
                        description=self._screen_component_text("components/input-pattern-description.bsml"),
                        bsml=(
                            '<input id="project-key" name="project_key" '
                            'pattern="^[a-z]{3}-\\d{3}$" required />'
                        ),
                        tcss="#project-key { border: round $primary; }",
                        python_logic=self._screen_component_text(
                            "components/input-pattern-python-logic.bsml"
                        ),
                        usage=self._screen_component_text("components/input-pattern-event-payload.bsml"),
                        schema=input_schema(
                            self._screen_template_text(
                                "components/usecase-schema-title-template.bsml",
                                {"component": "Input", "usecase": "pattern"},
                            ),
                            {
                                "name": "project_key",
                                "kind": "text",
                                "label": "Project key",
                                "required": True,
                                "regex": r"^[a-z]{3}-\d{3}$",
                                "value": "abc-123",
                            },
                        ),
                    ),
                ),
            )
        )
        pages.append(
            ComponentPageDescriptor(
                component_type="date-picker",
                how_it_works=self._screen_component_text("components/date-picker-how-it-works.bsml"),
                notes=self._screen_component_text("components/date-picker-notes.bsml"),
                usecases=(
                    UseCaseDescriptor(
                        key="schedule",
                        title=self._screen_component_text("components/date-picker-schedule-title.bsml"),
                        description=self._screen_component_text(
                            "components/date-picker-schedule-description.bsml"
                        ),
                        bsml=(
                            '<date-picker id="start-date" name="start_date" '
                            'min="2026-01-01" max="2026-12-31" required />'
                        ),
                        tcss="#start-date { width: 100%; }",
                        python_logic=self._screen_component_text(
                            "components/date-picker-schedule-python-logic.bsml"
                        ),
                        usage=self._screen_component_text(
                            "components/date-picker-schedule-event-payload.bsml"
                        ),
                        schema=input_schema(
                            self._screen_template_text(
                                "components/usecase-schema-title-template.bsml",
                                {"component": "Date picker", "usecase": "schedule"},
                            ),
                            {
                                "name": "start_date",
                                "kind": "date",
                                "label": "Start date (YYYY-MM-DD)",
                                "required": True,
                                "regex": r"\d{4}-\d{2}-\d{2}",
                                "value": "2026-10-27",
                            },
                        ),
                    ),
                ),
            )
        )
        for component, sample in GENERIC_COMPONENT_SAMPLES.items():
            pages.append(
                ComponentPageDescriptor(
                    component_type=component,
                    how_it_works=self._screen_template_text(
                        "components/generic-how-it-works-template.bsml",
                        {"component": component},
                    ),
                    notes=self._screen_component_text("components/generic-notes.bsml"),
                    usecases=(
                        UseCaseDescriptor(
                            key="baseline",
                            title=f"Baseline: {component}",
                            description=self._screen_template_text(
                                "components/generic-baseline-description-template.bsml",
                                {"component": component},
                            ),
                            bsml=sample,
                            tcss=f"#{component}-sample {{ margin: 0 0 1 0; }}",
                            python_logic=self._sample_python_logic(component, "baseline"),
                            usage=self._sample_usage_json(component, "baseline"),
                            schema=self._generic_usecase_schema(
                                component=component,
                                usecase_key="baseline",
                                title=self._screen_template_text(
                                    "components/usecase-schema-title-template.bsml",
                                    {"component": component, "usecase": "baseline"},
                                ),
                            ),
                        ),
                        UseCaseDescriptor(
                            key="variant",
                            title=f"Variant: {component}",
                            description=f"What differs: {VARIANT_DIFFERENCES[component]}",
                            bsml=GENERIC_VARIANT_SAMPLES[component],
                            tcss=f"#{component}-variant {{ border: round $accent; }}",
                            python_logic=self._sample_python_logic(component, "variant"),
                            usage=self._sample_usage_json(component, "variant"),
                            schema=self._generic_usecase_schema(
                                component=component,
                                usecase_key="variant",
                                title=self._screen_template_text(
                                    "components/usecase-schema-title-template.bsml",
                                    {"component": component, "usecase": "variant"},
                                ),
                            ),
                        ),
                    ),
                )
            )
        pages.append(
            ComponentPageDescriptor(
                component_type="mermaid",
                how_it_works=self._screen_component_text("components/mermaid-how-it-works.bsml"),
                notes=self._screen_component_text("components/mermaid-notes.bsml"),
                usecases=(
                    self._mermaid_usecase(
                        key="baseline",
                        title="Baseline: flowchart LR",
                        description="Render the source with its own direction and Unicode glyphs.",
                        render_options={"direction": "source", "ascii_only": False},
                    ),
                    self._mermaid_usecase(
                        key="variant",
                        title="Variant: ASCII top-down",
                        description=(
                            "What differs: the header direction is replaced by TB and the glyphs are ASCII."
                        ),
                        render_options={"direction": "TB", "ascii_only": True},
                    ),
                    self._mermaid_usecase(
                        key="sized",
                        title="Sized: compact zoom in 40 cells",
                        description=(
                            "Set zoom, width, and height. Compact zoom drops the boxes so the diagram fits. "
                            "Open the interactive view to move through it within the same limits."
                        ),
                        render_options={
                            "direction": "source",
                            "ascii_only": False,
                            "zoom": "compact",
                            "width": 40,
                            "height": 12,
                        },
                    ),
                    self._mermaid_usecase(
                        key="state",
                        title="State diagram: stateDiagram-v2",
                        description=(
                            "Render states and labeled transitions. Start and end states show as markers."
                        ),
                        render_options={"direction": "source", "ascii_only": False},
                    ),
                    self._mermaid_usecase(
                        key="er",
                        title="ER diagram: erDiagram",
                        description="Render entities, attributes, and cardinality labels on relations.",
                        render_options={"direction": "source", "ascii_only": False},
                    ),
                    self._mermaid_usecase(
                        key="class",
                        title="Class diagram: classDiagram",
                        description="Render class members inside each box and relations between classes.",
                        render_options={"direction": "source", "ascii_only": False},
                    ),
                    self._mermaid_usecase(
                        key="sequence",
                        title="Sequence diagram: sequenceDiagram",
                        description=(
                            "Render participant lanes, messages, and notes. Zoom and direction do not apply."
                        ),
                        render_options={"ascii_only": False},
                    ),
                ),
            )
        )
        return tuple(pages)

    def _mermaid_usecase(
        self,
        *,
        key: str,
        title: str,
        description: str,
        render_options: dict[str, object],
    ) -> UseCaseDescriptor:
        source = str(GENERIC_USECASE_VALUES["mermaid"][key])
        rendered = self._mermaid_render(source, **render_options)
        self._mermaid_viewers[key] = {"source": source, "options": dict(render_options)}
        options_text = "".join(f", {name}={value!r}" for name, value in render_options.items())
        open_button = (
            f'<button id="mermaid-{key}-open" class="component-playground-sample-button"'
            f' onclick="{_MERMAID_OPEN_EVENT}">Open interactive view</button>'
        )
        return UseCaseDescriptor(
            key=key,
            title=title,
            description=description,
            bsml=f'<pre id="mermaid-{key}">{escape(rendered)}</pre>{open_button}',
            tcss=f"#mermaid-{key} {{ color: $text; }}",
            python_logic=f"diagram = sdk.canvas.render_mermaid(source{options_text})",
            usage=json.dumps({"source": source, **render_options}, indent=2),
            schema={
                "title": self._screen_template_text(
                    "components/usecase-schema-title-template.bsml",
                    {"component": "Mermaid", "usecase": key},
                ),
                "message": "Validate and submit this usecase.",
                "fields": [
                    {
                        "name": f"mermaid_{key}",
                        "kind": "text",
                        "label": "Mermaid source",
                        "required": True,
                        "value": source,
                    }
                ],
                "submit_label": "Render result",
                "cancel_label": "Cancel",
            },
        )

    def _mermaid_render(self, source: str, **render_options: object) -> str:
        """Draw the diagram through the SDK. Without the TUI, show a placeholder instead."""
        if self._sdk is None:
            return "Rendered in the TUI only. Start the TUI to draw this diagram."
        return self._sdk.canvas.render_mermaid(source, **render_options)

    def _on_mermaid_open(self, event: UIEvent) -> None:
        """Open the interactive viewer with the same source and limits as the usecase."""
        if self._sdk is None:
            return
        key = (event.element_id or "").removeprefix("mermaid-").removesuffix("-open")
        request = self._mermaid_viewers.get(key)
        if request is None:
            return
        self._sdk.canvas.open_viewer(str(request["source"]), **request["options"])

    def _sample_python_logic(self, component: str, usecase_key: str) -> str:
        return "\n".join(
            [
                f'sample = self.query_one("#{component}-{usecase_key}")',
                "# Read or update the sample from an event handler.",
            ]
        )

    def _sample_usage_json(self, component: str, usecase_key: str) -> str:
        """Return the form result payload that the demo form sends for this usecase."""
        schema = self._generic_usecase_schema(component=component, usecase_key=usecase_key, title="")
        payload = {str(field["name"]): field["value"] for field in schema["fields"]}
        return json.dumps(payload, indent=2)

    def _generic_usecase_schema(
        self,
        component: str,
        usecase_key: str,
        title: str,
    ) -> dict[str, object]:
        component_key = component.replace("-", "_")
        field = self._demo_field(component=component, usecase_key=usecase_key)
        field["name"] = f"{component_key}_{usecase_key}"
        return {
            "title": title,
            "message": "Validate and submit this usecase.",
            "fields": [field],
            "submit_label": "Render result",
            "cancel_label": "Cancel",
        }

    def _demo_field(self, component: str, usecase_key: str) -> dict[str, object]:
        """Build the /demo field from the same values the page sample uses."""
        source = _DEMO_VALUE_SOURCE.get(component, component)
        if source not in GENERIC_USECASE_VALUES:
            return {
                "kind": "text",
                "label": "Scenario name",
                "required": True,
                "regex": r"^[a-z][a-z0-9_-]{2,30}$",
                "value": f"{component.replace('-', '_')}_{usecase_key}",
                "suggestion": "Use lowercase snake/kebab style for portability.",
            }
        values = GENERIC_USECASE_VALUES[source]
        field: dict[str, object] = {
            "label": values["label"],
            "required": True,
            "value": values[usecase_key],
        }
        if component == "time-picker":
            field |= {
                "kind": "time",
                "regex": r"^(?:[01]\d|2[0-3]):[0-5]\d$",
                "tooltip": "Use 24-hour HH:MM format.",
            }
        elif component == "calendar-picker":
            field |= {
                "kind": "calendar",
                "regex": r"^\d{4}-\d{2}-\d{2}$",
                "tooltip": "Use ISO date format YYYY-MM-DD.",
            }
        elif component in {"dropdown", "radio-group"}:
            field |= {
                "kind": "radio" if component == "radio-group" else "dropdown",
                "options": [
                    {"value": value, "label": label} for value, label in GENERIC_USECASE_OPTIONS[component]
                ],
                "suggestion": "Pick the option that matches your rollout depth.",
            }
        elif component in {"checkbox", "switch"}:
            field |= {"kind": component, "required": False}
        elif component == "textarea":
            field |= {
                "kind": "textarea",
                "regex": r"^.{10,}$",
                "suggestion": "Provide at least 10 characters of context.",
            }
        elif component == "button":
            field |= {
                "kind": "text",
                "regex": r"^.{3,20}$",
                "tooltip": "Keep labels short and action-oriented.",
            }
        else:
            field |= {
                "kind": "number",
                "min": 0,
                "max": 100,
                "warning": "Values above 90 may indicate a long-running finalization step.",
            }
        return field

    def _code_markdown_for_usecase(self, usecase: UseCaseDescriptor) -> str:
        return "\n".join(
            [
                f"# usecase: {usecase.key} — {usecase.title}",
                "",
                "## BSML markup",
                "```xml",
                usecase.bsml,
                "```",
                "",
                "## TCSS rules",
                "```css",
                usecase.tcss,
                "```",
                "",
                "## Python logic",
                "```python",
                usecase.python_logic,
                "```",
                "",
                "## Event payload example",
                "```json",
                usecase.usage,
                "```",
            ]
        )

    def _build_cli_outputs(self) -> list[Output]:
        outputs: list[Output] = []
        for _ in range(self._settings.times):
            outputs.append(
                Output(
                    type_name="component.playground.message",
                    producer=self.name,
                    payload={
                        "message": self._settings.greeting.format(name=self._settings.name),
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                    },
                )
            )
        outputs.append(
            Output(
                type_name="component.playground.report",
                producer=self.name,
                payload={
                    "name": self._settings.name,
                    "times": self._settings.times,
                    "default_snippet": self._settings.snippet,
                    "snippets": self._catalog.keys(),
                },
            )
        )
        return outputs

    def _load_help_page(self, filename: str) -> str:
        if self._root is None:
            raise ValueError(
                f"component-playground has no extension root for help page '{filename}'. "
                "fix: load the extension through the engine or the TUI install path"
            )
        help_file = self._root / "resources" / "help" / filename
        return help_file.read_text(encoding="utf-8")

    def _screen_root(self) -> Path:
        return self._view_controller.root_path()

    def _screen_component_text(self, relative_file: str) -> str:
        return self._templates.render_component(relative_file).text

    def _screen_component_element(self, relative_file: str) -> str:
        """Return the component as a BSML element that keeps its tag, id, and classes."""
        rendered = self._templates.render_component(relative_file)
        attrs = "".join(
            f' {name}="{escape(value)}"' for name, value in rendered.attrs.items() if name in ("id", "class")
        )
        return f"<{rendered.tag}{attrs}>{escape(rendered.text)}</{rendered.tag}>"

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)
