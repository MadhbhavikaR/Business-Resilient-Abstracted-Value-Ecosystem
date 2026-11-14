"""Example SDK demo extension tests."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

from doubles.extensions.commands import Commands
from doubles.extensions.context import Context
from doubles.extensions.fake_app import FakeApp
from doubles.extensions.playground_host import PlaygroundHost
from doubles.extensions.tui_sdk import TuiSdk


REPO = Path(__file__).resolve().parents[2]


def _load_extension_class(extension_dir: str, module_file: str, class_name: str):
    src_dir = REPO / "examples" / "extensions" / extension_dir / "src"
    module_path = src_dir / module_file
    module_name = extension_dir.replace("-", "_")
    spec = importlib.util.spec_from_file_location(f"{module_name}_module", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load extension module: {module_path}")
    module = importlib.util.module_from_spec(spec)
    inserted = False
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
        inserted = True
    try:
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
        if inserted:
            sys.path.remove(str(src_dir))
    return getattr(module, class_name)


def test_component_playground_cli_outputs_include_report_payload() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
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

    outputs = extension.run(Context())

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
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    commands = Commands()
    sdk = TuiSdk(commands)
    app = FakeApp()

    result = extension.run(Context({"tui.sdk": sdk}))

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
        "inter_extension_communication_demo/inter_extension_communication_demo_ext.py",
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
    commands = Commands()
    sdk = TuiSdk(commands)
    outputs = demo.run(Context({"tui.sdk": sdk}))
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
    message = screen_handler(FakeApp(), [])
    assert message == "rendered inter-extension demo screen"
    rendered = sdk.runtime.workspace_page_calls[-1]
    assert rendered["title"] == "Inter-Extension Demo Screen"
    layout = rendered["layout"]
    assert layout["type"] == "bsml"
    assert "<accordion" in layout["value"]
    assert "<tabs" in layout["value"]


def test_workflow_orchestrates_capabilities_and_persists_summary(tmp_path: Path) -> None:
    hello_world_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    writer_class = _load_extension_class(
        "inter-extension-communication-demo",
        "inter_extension_communication_demo/inter_extension_communication_demo_ext.py",
        "InterExtensionCommunicationDemoExtension",
    )
    workflow_class = _load_extension_class(
        "workflow-dsl-demo",
        "workflow_dsl_demo/workflow_dsl_demo_ext.py",
        "WorkflowDslDemoExtension",
    )

    commands = Commands()
    sdk = TuiSdk(commands)
    app = FakeApp()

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

    hello_world.run(Context({"tui.sdk": sdk}))
    writer.run(Context({"tui.sdk": sdk}))
    workflow.run(Context({"tui.sdk": sdk}))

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


def test_component_playground_pages_are_live_bsml_with_validation() -> None:
    from brave_tui_sdk.app.bsml_widget import BsmlWidget
    from textual.widgets import Collapsible, Input

    extension = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )()
    extension.on_initialize({})
    pages = extension._build_component_pages()
    assert pages
    for page in pages:
        markup = extension._layout_for_component_page(page)["value"]
        assert isinstance(markup, str)
        BsmlWidget(markup)

    pattern_page = next(page for page in pages if page.component_type == "input")
    pattern_markup = extension._layout_for_component_page(pattern_page)["value"]
    assert '<h1 id="component-playground-page-header" class="cp-h1">' in str(pattern_markup)
    assert 'class="cp-h4"' in str(pattern_markup)

    async def _scenario() -> None:
        app = PlaygroundHost(str(pattern_markup))
        async with app.run_test() as pilot:
            await pilot.pause()
            items = app.query(Collapsible)
            assert len(items) == len(pattern_page.usecases)
            pattern_input = app.query_one("#project-key", Input)
            pattern_input.value = "bad"
            await pilot.pause()
            feedback = app.query(".bsml-field-feedback-error")
            assert len(feedback) >= 1

    asyncio.run(_scenario())


def test_component_playground_page_scrolls_inside_workspace() -> None:
    from textual.containers import ScrollableContainer
    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    extension = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )()
    extension.on_initialize({})
    tall_page = next(page for page in extension._build_component_pages() if page.component_type == "textarea")
    layout = extension._layout_for_component_page(tall_page)

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test(size=(205, 70)) as pilot:
            await pilot.pause()
            app.query_one(WorkspaceWidget).show_layout_page("Component Playground", layout)
            await pilot.pause()
            await pilot.pause()
            scroll = app.query_one("#workspace-layout-scroll", ScrollableContainer)
            assert scroll.max_scroll_y > 0
            assert scroll.show_vertical_scrollbar

    asyncio.run(_scenario())


def test_workspace_wheel_scroll_is_animated() -> None:
    from textual import events
    from textual.containers import ScrollableContainer
    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    extension = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )()
    extension.on_initialize({})
    tall_page = next(page for page in extension._build_component_pages() if page.component_type == "textarea")
    layout = extension._layout_for_component_page(tall_page)

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test(size=(205, 70)) as pilot:
            await pilot.pause()
            app.query_one(WorkspaceWidget).show_layout_page("Component Playground", layout)
            await pilot.pause()
            await pilot.pause()
            scroll = app.query_one("#workspace-layout-scroll", ScrollableContainer)
            wheel = events.MouseScrollDown(scroll, 0, 0, 0, 1, 0, False, False, False)
            scroll._on_mouse_scroll_down(wheel)
            assert scroll.scroll_target_y > 0
            assert scroll.scroll_y == 0
            await pilot.pause(0.5)
            assert scroll.scroll_y == scroll.scroll_target_y
            for _ in range(200):
                scroll._on_mouse_scroll_down(wheel)
            await pilot.pause(1.0)
            assert scroll.scroll_y == scroll.max_scroll_y

    asyncio.run(_scenario())


def test_workspace_scroll_reaches_last_accordion_on_textarea_page() -> None:
    from textual.containers import ScrollableContainer
    from textual.widgets import Collapsible
    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    extension = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )()
    extension.on_initialize({})
    textarea_page = next(
        page for page in extension._build_component_pages() if page.component_type == "textarea"
    )
    layout = extension._layout_for_component_page(textarea_page)

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test(size=(205, 70)) as pilot:
            await pilot.pause()
            app.query_one(WorkspaceWidget).show_layout_page("Component Playground", layout)
            await pilot.pause()
            await pilot.pause()
            scroll = app.query_one("#workspace-layout-scroll", ScrollableContainer)
            accordions = list(scroll.query(Collapsible))
            accordions[0].collapsed = False
            await pilot.pause()
            await pilot.pause()
            scroll.scroll_to(y=scroll.max_scroll_y, animate=False)
            await pilot.pause()
            last = accordions[-1]
            assert last.region.bottom <= scroll.region.bottom

    asyncio.run(_scenario())


def test_workspace_command_rule_follows_command_center_visibility() -> None:
    from textual.widgets import Rule
    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test(size=(205, 70)) as pilot:
            await pilot.pause()
            workspace = app.query_one(WorkspaceWidget)
            rule = app.query_one("#workspace-command-rule", Rule)
            assert rule.display
            workspace.set_command_center_visible(False)
            assert not rule.display
            workspace.set_command_center_visible(True)
            assert rule.display

    asyncio.run(_scenario())
