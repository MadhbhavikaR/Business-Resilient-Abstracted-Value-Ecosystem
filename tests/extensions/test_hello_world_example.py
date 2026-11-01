"""Example SDK demo extension tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]


def _load_extension_class(extension_dir: str, module_file: str, class_name: str):
    module_path = REPO / "examples" / "extensions" / extension_dir / "src" / module_file
    module_dir = str(module_path.parent)
    module_name = extension_dir.replace("-", "_")
    spec = importlib.util.spec_from_file_location(f"{module_name}_module", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load extension module: {module_path}")
    module = importlib.util.module_from_spec(spec)
    inserted = False
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)
        inserted = True
    try:
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
        if inserted:
            sys.path.remove(module_dir)
    return getattr(module, class_name)


class _Context:
    def __init__(self, services: object | None = None) -> None:
        self.services = services


class _Commands:
    def __init__(self) -> None:
        self.registered: dict[str, dict[str, object]] = {}

    def register(
        self,
        command: str,
        description: str = "",
        handler=None,
        allow_when_locked: bool = False,
        man_page: str = "",
    ) -> None:
        self.registered[command] = {
            "description": description,
            "handler": handler,
            "allow_when_locked": allow_when_locked,
            "man_page": man_page,
        }


class _Runtime:
    def __init__(self) -> None:
        self.popup_calls: list[dict[str, object]] = []
        self.workspace_page_calls: list[dict[str, str]] = []

    def open_input_form_popup(self, **kwargs) -> None:
        self.popup_calls.append(dict(kwargs))

    def show_workspace_markdown_page(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self.workspace_page_calls.append(
            {
                "title": title,
                "markdown": markdown,
                "next_command": next_command,
                "previous_command": previous_command,
            }
        )

    def show_workspace_layout_page(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        markdown_blocks: list[str] = []

        def collect(node: object) -> None:
            if not isinstance(node, dict):
                return
            node_type = str(node.get("type", "")).strip().lower()
            if node_type in {"markdown", "text", "code"}:
                markdown_blocks.append(str(node.get("value", "")))
            child = node.get("child")
            if isinstance(child, dict):
                collect(child)
            children = node.get("children")
            if isinstance(children, list):
                for item in children:
                    collect(item)

        collect(layout)
        self.workspace_page_calls.append(
            {
                "title": title,
                "markdown": "\n\n".join(markdown_blocks),
                "layout": layout,
                "next_command": next_command,
                "previous_command": previous_command,
            }
        )


class _Status:
    def __init__(self) -> None:
        self.lines: list[tuple[str, str, str]] = []
        self.icons: list[tuple[str, str, str, str]] = []

    def set(
        self,
        extension_id: str,
        slot: str,
        text: str,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        del priority, context
        self.lines.append((extension_id, slot, text))

    def set_icon(
        self,
        extension_id: str,
        icon_id: str,
        icon: str,
        value: str,
        tooltip: str,
        active: bool = True,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        del active, priority, context
        self.icons.append((extension_id, icon_id, f"{icon} {value}", tooltip))


class _Notifications:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, str | None]] = []

    def push(self, severity: str, source: str, text: str, action_command: str | None = None) -> str:
        self.calls.append((severity, source, text, action_command))
        return f"n-{len(self.calls)}"


class _State:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], object] = {}

    def set(self, extension_id: str, key: str, value: object) -> None:
        self._data[(extension_id, key)] = value

    def get(self, extension_id: str, key: str, default: object | None = None) -> object | None:
        return self._data.get((extension_id, key), default)


class _Capabilities:
    def __init__(self) -> None:
        self._handlers: dict[str, object] = {}

    def register(self, extension_id: str, capability: str, handler) -> None:  # noqa: ANN001
        del extension_id
        self._handlers[capability] = handler

    def invoke(self, capability: str, payload: dict[str, object]) -> dict[str, object]:
        handler = self._handlers[capability]
        return handler(payload)


class _TuiSdk:
    def __init__(self, commands: _Commands) -> None:
        self.commands = commands
        self.runtime = _Runtime()
        self.status = _Status()
        self.notifications = _Notifications()
        self.state = _State()
        self.capabilities = _Capabilities()


class _FakeApp:
    def __init__(self) -> None:
        self.footer_messages: list[str] = []

    def set_footer_message(self, text: str) -> None:
        self.footer_messages.append(text)


def test_component_playground_cli_outputs_include_report_payload() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize(
        {
            "greeting": "Hi, {name}!",
            "name": "Ada",
            "times": 2,
            "snippet": "workspace-page",
        }
    )

    outputs = extension.run(_Context())

    assert [output.type_name for output in outputs] == [
        "component.playground.message",
        "component.playground.message",
        "component.playground.report",
    ]
    assert outputs[0].payload["message"] == "Hi, Ada!"
    assert outputs[-1].payload["default_snippet"] == "workspace-page"


def test_component_playground_tui_registers_commands_and_renders_snippet() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    commands = _Commands()
    sdk = _TuiSdk(commands)
    app = _FakeApp()

    result = extension.run(_Context({"tui.sdk": sdk}))

    assert result == []
    assert "/component-playground:overview" in commands.registered
    assert "/component-playground:snippets" in commands.registered
    assert "/component-playground:snippet" in commands.registered

    handler = commands.registered["/component-playground:snippet"]["handler"]
    message = handler(app, ["status-footer"])
    assert message == "rendered snippet 'status-footer'"
    rendered = sdk.runtime.workspace_page_calls[-1]
    assert rendered["title"] == "Snippet: status-footer"
    assert "Rendered Preview" in rendered["markdown"]
    assert "## SDK Source Reference" in rendered["markdown"]
    assert "```python" in rendered["markdown"]
    assert "| Rendered Preview | SDK Source Reference |" not in rendered["markdown"]

    capability = sdk.capabilities.invoke(
        "component.playground.preview",
        {"snippet": "workspace-page"},
    )
    assert capability["ok"] is True
    assert capability["snippet"] == "workspace-page"


def test_inter_extension_demo_exposes_path_and_read_capabilities(tmp_path: Path) -> None:
    demo_class = _load_extension_class(
        "inter-extension-communication-demo",
        "inter_extension_communication_demo_ext.py",
        "InterExtensionCommunicationDemoExtension",
    )
    demo = demo_class()
    demo.on_initialize(
        {
            "message": "Hello from writer",
            "file_name": "shared.json",
            "relative_output_dir": str(tmp_path),
        }
    )
    commands = _Commands()
    sdk = _TuiSdk(commands)
    outputs = demo.run(_Context({"tui.sdk": sdk}))
    assert outputs == []
    assert "/inter-extension-demo:screen" in commands.registered
    path_payload = sdk.capabilities.invoke("inter.demo.path", {})
    read_payload = sdk.capabilities.invoke("inter.demo.read", {})
    assert path_payload["message"] == "Hello from writer"
    assert str(tmp_path) in path_payload["path"]
    assert read_payload["message"] == "Hello from writer"
    assert "generated_at" in read_payload
    assert "preview" in read_payload

    screen_handler = commands.registered["/inter-extension-demo:screen"]["handler"]
    message = screen_handler(_FakeApp(), [])
    assert message == "rendered inter-extension demo screen"
    rendered = sdk.runtime.workspace_page_calls[-1]
    assert rendered["title"] == "Inter-Extension Demo Screen"
    assert "Shared File Metadata" in rendered["markdown"]


def test_workflow_orchestrates_capabilities_and_persists_summary(tmp_path: Path) -> None:
    hello_world_class = _load_extension_class(
        "component-playground",
        "component_playground.py",
        "ComponentPlaygroundExtension",
    )
    writer_class = _load_extension_class(
        "inter-extension-communication-demo",
        "inter_extension_communication_demo_ext.py",
        "InterExtensionCommunicationDemoExtension",
    )
    workflow_class = _load_extension_class(
        "workflow-dsl-demo",
        "workflow_dsl_demo_ext.py",
        "WorkflowDslDemoExtension",
    )

    commands = _Commands()
    sdk = _TuiSdk(commands)
    app = _FakeApp()

    hello_world = hello_world_class()
    writer = writer_class()
    workflow = workflow_class()

    hello_world.on_initialize({})
    writer.on_initialize(
        {
            "message": "Workflow hello payload",
            "file_name": "workflow-shared.json",
            "relative_output_dir": str(tmp_path),
        }
    )
    workflow.on_initialize({"default_track": "full"})

    hello_world.run(_Context({"tui.sdk": sdk}))
    writer.run(_Context({"tui.sdk": sdk}))
    workflow.run(_Context({"tui.sdk": sdk}))

    start = commands.registered["/workflow-dsl-demo:start"]["handler"]
    opened = start(app, [])
    assert opened == "opened onboarding wizard"
    popup = sdk.runtime.popup_calls[-1]
    submit = popup["on_done"]
    submit({"developer": "Grace", "track": "integration"})

    summary_page = sdk.runtime.workspace_page_calls[-1]
    assert summary_page["title"] == "Workflow Step-by-Step"
    assert "sdk_onboarding" in summary_page["markdown"]
    persisted = sdk.state.get("workflow-dsl-demo", "workflow.last_execution")
    assert isinstance(persisted, dict)
    assert persisted["track"] == "integration"

    summary = commands.registered["/workflow-dsl-demo:summary"]["handler"]
    assert summary(app, []) == "opened workflow summary"
