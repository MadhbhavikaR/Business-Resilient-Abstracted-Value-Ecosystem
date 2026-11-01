"""SDK-first showcase extension for BRAVE example authors."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError, field_validator

from brave_core_sdk import ExtensionContract, Output
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from playground_screen.playground_controller import PlaygroundViewController
from services.playground_sdk_service import PlaygroundSdkService


class ComponentPlaygroundSettings(BaseModel):
    """Validated configuration contract for the showcase extension."""

    greeting: str = Field(default="Hello, {name}!")
    name: str = Field(default="world")
    times: int = Field(default=1, ge=1, le=5)
    snippet: str = Field(default="status-footer")

    @field_validator("greeting")
    @classmethod
    def validate_greeting(cls, value: str) -> str:
        text = value.strip()
        if "{name}" not in text:
            raise ValueError("greeting must include {name}")
        return text

    @field_validator("name", "snippet")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("value must not be empty")
        return text


class SnippetSelection(BaseModel):
    """Validated runtime request for snippet rendering."""

    snippet: str

    @field_validator("snippet")
    @classmethod
    def normalize(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("snippet must not be empty")
        return text


@dataclass(frozen=True)
class SnippetDescriptor:
    """One curated snippet showcased in the TUI demo."""

    key: str
    title: str
    rendered_preview: str
    source_code: str


@dataclass(frozen=True)
class UseCaseDescriptor:
    """One component use case shown in split-pane playground views."""

    key: str
    title: str
    description: str
    bsml: str
    tcss: str
    python_logic: str
    event_payload: str
    schema: dict[str, object] | None = None


@dataclass(frozen=True)
class ComponentPageDescriptor:
    """One component page in the playground navigation flow."""

    component_type: str
    how_it_works: str
    notes: str
    usecases: tuple[UseCaseDescriptor, ...]


class SnippetCatalog:
    """Curated snippets rendered as extension-authoring references."""

    def __init__(self, templates: BsmlTemplateEngine) -> None:
        self._templates = templates
        self._snippets: dict[str, SnippetDescriptor] = {}
        self._register_defaults()

    def keys(self) -> list[str]:
        return sorted(self._snippets)

    def descriptor(self, key: str) -> SnippetDescriptor:
        normalized = key.strip()
        if normalized not in self._snippets:
            raise KeyError(f"unknown snippet '{key}'")
        return self._snippets[normalized]

    def rendered_markdown_for(self, key: str) -> str:
        descriptor = self.descriptor(key)
        return "\n".join(
            [
                f"# {descriptor.title}",
                "",
                "## Rendered Preview",
                descriptor.rendered_preview,
            ]
        )

    def code_markdown_for(self, key: str) -> str:
        descriptor = self.descriptor(key)
        return "\n".join(
            [
                f"# {descriptor.title}",
                "",
                "",
                "## SDK Source Reference",
                "```python",
                descriptor.source_code,
                "```",
            ]
        )

    def markdown_for(self, key: str) -> str:
        return "\n\n".join([self.rendered_markdown_for(key), self.code_markdown_for(key)])

    def overview_markdown(self) -> str:
        lines: list[str] = []
        for key in self.keys():
            descriptor = self.descriptor(key)
            lines.append(f"- `{key}`: {descriptor.title}")
        return self._screen_template_text(
            relative_file="components/overview-template.bsml",
            values={"snippet_lines": "\n".join(lines)},
        )

    def _register_defaults(self) -> None:
        self._add(
            SnippetDescriptor(
                key="status-footer",
                title=self._screen_component_text("components/snippet-status-footer-title.bsml"),
                rendered_preview=self._screen_component_text(
                    "components/snippet-status-footer-preview.bsml"
                ),
                source_code=self._screen_component_text(
                    "components/snippet-status-footer-source.bsml"
                ),
            )
        )
        self._add(
            SnippetDescriptor(
                key="workspace-page",
                title=self._screen_component_text("components/snippet-workspace-page-title.bsml"),
                rendered_preview=self._screen_component_text(
                    "components/snippet-workspace-page-preview.bsml"
                ),
                source_code=self._screen_component_text(
                    "components/snippet-workspace-page-source.bsml"
                ),
            )
        )
        self._add(
            SnippetDescriptor(
                key="capability-provider",
                title=self._screen_component_text("components/snippet-capability-title.bsml"),
                rendered_preview=self._screen_component_text(
                    "components/snippet-capability-preview.bsml"
                ),
                source_code=self._screen_component_text(
                    "components/snippet-capability-source.bsml"
                ),
            )
        )

    def _add(self, descriptor: SnippetDescriptor) -> None:
        self._snippets[descriptor.key] = descriptor

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)

    def _screen_component_text(self, relative_file: str) -> str:
        return self._templates.render_component(relative_file).text


class ComponentPlaygroundExtension(ExtensionContract):
    """Primary SDK component playground extension for extension developers."""

    def __init__(self) -> None:
        super().__init__(
            name="component-playground",
            version="3.0.0",
            capabilities=("component.playground.showcase", "component.playground.preview"),
            output_types=("component.playground.message", "component.playground.report"),
        )
        self._settings = ComponentPlaygroundSettings()
        self._commands_registered = False
        self._capability_registered = False
        self._sdk = None
        self._view_controller = PlaygroundViewController()
        self._templates = BsmlTemplateEngine(self._screen_root())
        self._catalog = SnippetCatalog(self._templates)
        self._component_pages = self._build_component_pages()
        self._component_index = {
            page.component_type: index for index, page in enumerate(self._component_pages)
        }
        self._current_component_page = 0

    def on_initialize(self, config=None) -> None:
        payload = dict(config or {})
        try:
            self._settings = ComponentPlaygroundSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(f"invalid component-playground config: {error}") from error

    def run(self, context):  # noqa: ANN001 - extension contract hook
        self._sdk = PlaygroundSdkService(getattr(context, "services", None)).get("tui.sdk")
        if self._sdk is not None:
            self._register_capability()
            self._register_commands()
            self._set_tui_ready_state()
            return []
        return self._build_cli_outputs()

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
            description=(
                "Run one component usecase form: "
                "/component-playground:demo <component> <usecase>"
            ),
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
                    "kind": "select",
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
        code_markdown = self._code_markdown_for_page(page)
        previous_command = "/component-playground:prev" if index > 0 else ""
        next_command = (
            "/component-playground:next" if index < len(self._component_pages) - 1 else ""
        )
        self._sdk.runtime.show_workspace_layout_page(
            title=self._screen_template_text(
                "components/title-component-page.bsml",
                {"index": str(index + 1), "total": str(len(self._component_pages))},
            ),
            layout=self._layout_for_component_page(page, code_markdown),
            previous_command=previous_command,
            next_command=next_command,
        )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"component page: {page.component_type}")

    def _usecase_payloads(self, page: ComponentPageDescriptor) -> list[dict[str, object]]:
        payloads: list[dict[str, object]] = []
        for usecase in page.usecases:
            preview_field: dict[str, object] | None = None
            if isinstance(usecase.schema, dict):
                fields = usecase.schema.get("fields")
                if isinstance(fields, list) and fields:
                    first = fields[0]
                    if isinstance(first, dict):
                        preview_field = dict(first)
            if preview_field is None:
                preview_field = self._default_preview_field(page.component_type, usecase)
            payloads.append(
                {
                    "key": usecase.key,
                    "title": usecase.title,
                    "description": usecase.description,
                    "preview_field": preview_field,
                    "action_label": "Run this usecase",
                    "action_command": (
                        f"/component-playground:demo {page.component_type} {usecase.key}"
                    ),
                }
            )
        return payloads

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
        code_markdown: str,
    ) -> dict[str, object]:
        header_prefix = self._screen_component_text(
            "components/page-header.bsml",
        )
        notes_prefix = self._screen_component_text(
            "components/page-notes.bsml",
        )
        left_children: list[dict[str, object]] = [
            {
                "type": "text",
                "value": (
                    f"{header_prefix}\n\n"
                    f"component type: {page.component_type}\n\n"
                    f"How it works\n{page.how_it_works}"
                ),
                "classes": "workspace-section-header",
            },
            {
                "type": "text",
                "value": f"{notes_prefix}\n{page.notes}",
                "classes": "workspace-section-notes",
            },
        ]
        for section in self._usecase_payloads(page):
            left_children.append(
                {
                    "type": "collapsible",
                    "title": str(section.get("title", "section")),
                    "collapsed": True,
                    "children": [
                        {"type": "text", "value": str(section.get("description", ""))},
                        {"type": "preview", "field": section.get("preview_field")},
                        {
                            "type": "button",
                            "label": str(section.get("action_label", "Run section action")),
                            "command": str(
                                section.get("action_command", section.get("run_command", ""))
                            ),
                            "variant": "primary",
                        },
                    ],
                }
            )
        return {
            "type": "container",
            "direction": "horizontal",
            "children": [
                {
                    "type": "scroll",
                    "classes": "workspace-pane workspace-pane--render",
                    "child": {
                        "type": "container",
                        "direction": "vertical",
                        "children": left_children,
                    },
                },
                {
                    "type": "scroll",
                    "classes": "workspace-pane workspace-pane--code",
                    "child": {"type": "markdown", "value": code_markdown},
                },
            ],
        }

    def _default_preview_field(
        self,
        component_type: str,
        usecase: UseCaseDescriptor,
    ) -> dict[str, object]:
        is_variant = usecase.key == "variant"
        builder = self._preview_builders().get(component_type)
        if builder is None:
            return {"kind": "text", "label": usecase.title, "value": "preview"}
        return builder(usecase.title, is_variant)

    def _preview_builders(self):
        return {
            "checkbox": lambda title, is_variant: self._build_toggle_preview(
                "checkbox", title, is_variant
            ),
            "switch": lambda title, is_variant: self._build_toggle_preview(
                "switch", title, is_variant
            ),
            "select": lambda title, is_variant: self._build_select_preview(
                "select", title, is_variant
            ),
            "combo": lambda title, is_variant: self._build_select_preview(
                "combo", title, is_variant
            ),
            "radio-group": self._build_radio_preview,
            "multiselect": self._build_multiselect_preview,
            "textarea": self._build_textarea_preview,
            "button": self._build_button_preview,
            "table": self._build_table_preview,
            "data-grid": self._build_data_grid_preview,
            "tabs": self._build_tabs_preview,
            "tree-view": self._build_tree_preview,
            "list": self._build_list_preview,
            "accordion": self._build_accordion_preview,
            "command-palette": self._build_command_palette_preview,
            "progress": self._build_progress_preview,
            "log-viewer": self._build_log_viewer_preview,
            "sparkline": self._build_sparkline_preview,
            "dialog": self._build_dialog_preview,
            "modal": self._build_modal_preview,
            "spinner": self._build_spinner_preview,
            "badge": self._build_badge_preview,
            "status": self._build_status_preview,
            "alert": self._build_alert_preview,
            "toast": self._build_toast_preview,
            "notification": self._build_notification_preview,
        }

    def _build_toggle_preview(
        self, component_type: str, title: str, is_variant: bool
    ) -> dict[str, object]:
        return {"kind": component_type, "label": title, "value": not is_variant}

    def _build_select_preview(
        self, component_type: str, title: str, is_variant: bool
    ) -> dict[str, object]:
        return {
            "kind": component_type,
            "label": title,
            "options": ["alpha", "beta", "gamma", "delta"],
            "value": "gamma" if is_variant else "alpha",
        }

    def _build_radio_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "radio",
            "label": title,
            "options": ["alpha", "beta", "gamma"],
            "value": "beta" if is_variant else "alpha",
        }

    def _build_multiselect_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "multiselect",
            "label": title,
            "options": ["alpha", "beta", "gamma"],
            "value": ["alpha", "gamma"] if is_variant else ["alpha"],
        }

    def _build_textarea_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        text = (
            "Variant preview with richer narrative."
            if is_variant
            else "Baseline preview text."
        )
        return {
            "kind": "textarea",
            "label": title,
            "value": text,
        }

    def _build_button_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "button",
            "label": title,
            "value": "Confirm" if is_variant else "Run action",
        }

    def _build_table_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "table",
            "label": title,
            "columns": (
                ["name", "owner", "state", "updated"]
                if is_variant
                else ["name", "owner", "state"]
            ),
            "rows": (
                [["alpha", "ops", "ready", "10:30"], ["beta", "core", "draft", "11:05"]]
                if is_variant
                else [["alpha", "ops", "ready"], ["beta", "core", "draft"]]
            ),
        }

    def _build_data_grid_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "data-grid",
            "label": title,
            "columns": ["id", "service", "latency_ms", "owner"],
            "rows": (
                [["1", "auth", "18", "core"], ["2", "payments", "41", "finance"]]
                if is_variant
                else [["1", "auth", "32", "core"], ["2", "payments", "48", "finance"]]
            ),
        }

    def _build_tabs_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "tabs",
            "label": title,
            "tabs": (
                [
                    ["Overview", "System health and ownership summary."],
                    ["Details", "Rendered detail panel for this tab."],
                    ["Audit", "Variant includes an audit tab with extra context."],
                ]
                if is_variant
                else [
                    ["Overview", "System health and ownership summary."],
                    ["Details", "Rendered detail panel for this tab."],
                ]
            ),
        }

    def _build_tree_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "tree-view",
            "label": title,
            "tree_root": "platform",
            "tree": (
                {"services": ["auth", "billing", "catalog"], "jobs": ["nightly", "hourly"]}
                if is_variant
                else {"services": ["auth", "billing", "catalog"]}
            ),
        }

    def _build_list_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "list",
            "label": title,
            "items": (
                ["build", "test", "security-scan", "deploy"]
                if is_variant
                else ["build", "test", "deploy"]
            ),
        }

    def _build_accordion_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        del is_variant
        return {
            "kind": "accordion",
            "label": title,
            "value": "Accordion sections are collapsed by default.",
        }

    def _build_command_palette_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "command-palette",
            "label": title,
            "options": (
                [
                    "/component-playground:next",
                    "/component-playground:demo input basic",
                    "/workflow-dsl-demo:start",
                ]
                if is_variant
                else ["/component-playground:next", "/component-playground:demo input basic"]
            ),
        }

    def _build_progress_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "progress",
            "label": title,
            "value": 91 if is_variant else 68,
            "size": 30 if is_variant else 20,
        }

    def _build_log_viewer_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "log-viewer",
            "label": title,
            "lines": (
                [
                    "INFO pipeline initialized",
                    "WARN retrying cache warmup",
                    "INFO pipeline ready",
                    "INFO variant mode emits trace checkpoint",
                ]
                if is_variant
                else [
                    "INFO pipeline initialized",
                    "WARN retrying cache warmup",
                    "INFO pipeline ready",
                ]
            ),
        }

    def _build_sparkline_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "sparkline",
            "label": title,
            "data": [3, 5, 4, 6, 8, 7] if is_variant else [1, 3, 2, 5, 4, 6],
        }

    def _build_dialog_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "dialog",
            "label": title,
            "title": "Deploy confirmation",
            "body": "Confirm rollout to target environment.",
            "actions": ["Cancel", "Deploy now"] if is_variant else ["Close", "Continue"],
        }

    def _build_modal_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "modal",
            "label": title,
            "title": "Workflow interruption",
            "body": "Variant modal shows richer context with two actions."
            if is_variant
            else "Modal preview body.",
            "actions": ["Discard", "Resume"] if is_variant else ["OK"],
        }

    def _build_spinner_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "spinner",
            "label": title,
            "frame": "/" if is_variant else "|",
            "text": "Publishing artifacts..." if is_variant else "Loading resources...",
        }

    def _build_badge_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "badge",
            "label": title,
            "value": "PROD" if is_variant else "BETA",
        }

    def _build_status_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "status",
            "label": title,
            "value": "degraded" if is_variant else "healthy",
        }

    def _build_alert_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "alert",
            "label": title,
            "value": "Disk pressure warning" if is_variant else "No active alerts",
        }

    def _build_toast_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "toast",
            "label": title,
            "value": "Export queued" if is_variant else "Saved",
        }

    def _build_notification_preview(self, title: str, is_variant: bool) -> dict[str, object]:
        return {
            "kind": "notification",
            "label": title,
            "value": "Runbook update available" if is_variant else "Notifications synced",
        }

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
                "- select/radio/checkbox/multiselect/combo",
                "- date/time/calendar-style values",
                "",
                "For explicit BSML event attributes (`onchange`, `onsubmit`, `oninvalid`),",
                "see the extension-owned file `src/playground_screen/playground.bsml`.",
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
                            "kind": "select",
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
                            "kind": "text",
                            "label": "Start Date",
                            "placeholder": "YYYY-MM-DD",
                            "required": True,
                            "regex": r"\d{4}-\d{2}-\d{2}",
                            "value": "2026-10-26",
                        },
                        {
                            "name": "start_time",
                            "kind": "text",
                            "label": "Start Time",
                            "placeholder": "HH:MM",
                            "required": True,
                            "regex": r"\d{2}:\d{2}",
                            "value": "10:30",
                        },
                        {
                            "name": "billing_date",
                            "kind": "text",
                            "label": "Calendar Date",
                            "placeholder": "YYYY-MM-DD",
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
                        description=self._screen_component_text(
                            "components/input-basic-description.bsml"
                        ),
                        bsml='<input id="dev-name" name="developer_name" required />',
                        tcss="#dev-name { width: 100%; }",
                        python_logic=self._screen_component_text(
                            "components/input-basic-python-logic.bsml"
                        ),
                        event_payload=self._screen_component_text(
                            "components/input-basic-event-payload.bsml"
                        ),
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
                        description=self._screen_component_text(
                            "components/input-pattern-description.bsml"
                        ),
                        bsml=(
                            '<input id="project-key" name="project_key" '
                            'regex="^[a-z]{3}-\\d{3}$" required />'
                        ),
                        tcss="#project-key { border: round $primary; }",
                        python_logic=self._screen_component_text(
                            "components/input-pattern-python-logic.bsml"
                        ),
                        event_payload=self._screen_component_text(
                            "components/input-pattern-event-payload.bsml"
                        ),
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
                how_it_works=self._screen_component_text(
                    "components/date-picker-how-it-works.bsml"
                ),
                notes=self._screen_component_text("components/date-picker-notes.bsml"),
                usecases=(
                    UseCaseDescriptor(
                        key="schedule",
                        title=self._screen_component_text(
                            "components/date-picker-schedule-title.bsml"
                        ),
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
                        event_payload=self._screen_component_text(
                            "components/date-picker-schedule-event-payload.bsml"
                        ),
                        schema=input_schema(
                            self._screen_template_text(
                                "components/usecase-schema-title-template.bsml",
                                {"component": "Date picker", "usecase": "schedule"},
                            ),
                            {
                                "name": "start_date",
                                "kind": "text",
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
        generic_components = [
            "textarea",
            "checkbox",
            "switch",
            "radio-group",
            "select",
            "multiselect",
            "combo",
            "time-picker",
            "calendar-picker",
            "table",
            "data-grid",
            "tabs",
            "tree-view",
            "list",
            "accordion",
            "dialog",
            "modal",
            "command-palette",
            "progress",
            "spinner",
            "badge",
            "status",
            "alert",
            "toast",
            "notification",
            "log-viewer",
            "sparkline",
            "button",
        ]
        for component in generic_components:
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
                            title=self._screen_component_text(
                                "components/generic-baseline-title.bsml"
                            ),
                            description=self._screen_template_text(
                                "components/generic-baseline-description-template.bsml",
                                {"component": component},
                            ),
                            bsml=f'<{component} id="{component}-sample" />',
                            tcss=f"#{component}-sample {{ margin: 0 0 1 0; }}",
                            python_logic=self._screen_component_text(
                                "components/generic-baseline-python-logic.bsml"
                            ),
                            event_payload=self._screen_component_text(
                                "components/generic-baseline-event-payload.bsml"
                            ),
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
                            title=self._screen_component_text(
                                "components/generic-variant-title.bsml"
                            ),
                            description=self._screen_template_text(
                                "components/generic-variant-description-template.bsml",
                                {"component": component},
                            ),
                            bsml=(
                                f'<{component} id="{component}-variant" '
                                'onchange="demo.change" />'
                            ),
                            tcss=f"#{component}-variant {{ border: round $accent; }}",
                            python_logic=self._screen_component_text(
                                "components/generic-variant-python-logic.bsml"
                            ),
                            event_payload=self._screen_component_text(
                                "components/generic-variant-event-payload.bsml"
                            ),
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
        return tuple(pages)

    def _generic_usecase_schema(
        self,
        component: str,
        usecase_key: str,
        title: str,
    ) -> dict[str, object]:
        component_key = component.replace("-", "_")
        is_variant = usecase_key == "variant"

        if component == "combo":
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "combo",
                "label": "Environment",
                "required": True,
                "options": ["dev", "qa", "prod", "sandbox"],
                "value": "prod" if is_variant else "dev",
                "warning": "Use prod only for verified release testing.",
                "suggestion": "Type to filter options, then press Tab to accept.",
            }
        elif component == "time-picker":
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "text",
                "label": "Start time (HH:MM)",
                "required": True,
                "regex": r"^(?:[01]\d|2[0-3]):[0-5]\d$",
                "value": "20:45" if is_variant else "10:30",
                "tooltip": "Use 24-hour HH:MM format.",
            }
        elif component in {"calendar-picker", "date-picker"}:
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "text",
                "label": "Scheduled date",
                "required": True,
                "regex": r"^\d{4}-\d{2}-\d{2}$",
                "value": "2026-12-31" if is_variant else "2026-10-27",
                "tooltip": "Use ISO date format YYYY-MM-DD.",
            }
        elif component in {"select", "radio-group", "multiselect"}:
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "radio" if component == "radio-group" else component,
                "label": "Track",
                "required": True,
                "options": ["full", "fast", "guided"],
                "value": "guided" if is_variant else "full",
                "suggestion": "Pick the workflow track that matches your rollout depth.",
            }
        elif component in {"checkbox", "switch"}:
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": component,
                "label": "Enable strict mode",
                "required": True,
                "value": not is_variant,
                "warning": "Disable only for local experimentation.",
            }
        elif component == "textarea":
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "textarea",
                "label": "Notes",
                "required": True,
                "regex": r"^.{10,}$",
                "value": (
                    "Variant flow: approve staged rollout in phases."
                    if is_variant
                    else "Baseline flow: execute standard rollout."
                ),
                "suggestion": "Provide at least 10 characters of context.",
            }
        elif component == "button":
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "text",
                "label": "Button label",
                "required": True,
                "regex": r"^.{3,20}$",
                "value": "Confirm rollout" if is_variant else "Run action",
                "tooltip": "Keep labels short and action-oriented.",
            }
        elif component in {"progress", "spinner", "sparkline"}:
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "number",
                "label": "Progress value",
                "required": True,
                "min": 0,
                "max": 100,
                "value": 92 if is_variant else 68,
                "warning": "Values above 90 may indicate a long-running finalization step.",
            }
        else:
            field = {
                "name": f"{component_key}_{usecase_key}",
                "kind": "text",
                "label": "Scenario name",
                "required": True,
                "regex": r"^[a-z][a-z0-9_-]{2,30}$",
                "value": f"{component_key}_{usecase_key}",
                "suggestion": "Use lowercase snake/kebab style for portability.",
            }

        return {
            "title": title,
            "message": "Validate and submit this usecase.",
            "fields": [field],
            "submit_label": "Render result",
            "cancel_label": "Cancel",
        }

    def _rendered_markdown_for_page(self, page: ComponentPageDescriptor, index: int) -> str:
        usecase_details: list[str] = []
        for usecase in page.usecases:
            usecase_details.append(
                "\n".join(
                    [
                        "<details><summary>"
                        f"description of the use case : {usecase.description}"
                        "</summary>",
                        "",
                        f"Usecase key: `{usecase.key}`",
                        "",
                        "Run interactive demo: "
                        f"`/component-playground:demo {page.component_type} {usecase.key}`",
                        "",
                        "</details>",
                    ]
                )
            )
        return self._screen_template_text(
            relative_file="components/component-page-template.bsml",
            values={
                "component_type": page.component_type,
                "how_it_works": page.how_it_works,
                "usecases": "\n\n".join(usecase_details),
                "notes": page.notes,
                "page": str(index + 1),
                "total": str(len(self._component_pages)),
            },
        )

    def _code_markdown_for_page(self, page: ComponentPageDescriptor) -> str:
        sections: list[str] = []
        for usecase in page.usecases:
            sections.append(
                self._screen_template_text(
                    relative_file="components/usecase-code-template.bsml",
                    values={
                        "usecase_key": usecase.key,
                        "usecase_title": usecase.title,
                        "usecase_bsml": usecase.bsml,
                        "usecase_tcss": usecase.tcss,
                        "usecase_python": usecase.python_logic,
                        "usecase_event": usecase.event_payload,
                    },
                )
            )
        return self._screen_template_text(
            relative_file="components/component-code-page-template.bsml",
            values={"component_type": page.component_type, "sections": "\n\n".join(sections)},
        )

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
                usecase.event_payload,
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
        help_file = self._resource_root() / "resources" / "help" / filename
        return help_file.read_text(encoding="utf-8")

    def _load_screen_asset(self, filename: str) -> str:
        screen_file = self._screen_root() / filename
        return screen_file.read_text(encoding="utf-8").strip()

    def _screen_root(self) -> Path:
        return self._view_controller.root_path()

    def _screen_component_text(self, relative_file: str) -> str:
        return self._templates.render_component(relative_file).text

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)

    def _resource_root(self):
        return Path(__file__).resolve().parent.parent
