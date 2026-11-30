"""Example SDK demo extension tests."""

from __future__ import annotations

import asyncio
from pathlib import Path

from doubles.extensions.commands import Commands
from doubles.extensions.context import Context
from doubles.extensions.example_extension_loader import load_example_extension_class as _load_extension_class
from doubles.extensions.fake_app import FakeApp
from doubles.extensions.playground_host import PlaygroundHost
from doubles.extensions.tui_sdk import TuiSdk
from brave_tui_sdk.events.ui_event import UIEvent

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]


def _engine_context(services: dict | None = None) -> Context:
    context = Context(services)
    context.root = _EXTENSION_ROOT
    return context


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

    outputs = extension.run(_engine_context())

    assert [output.type_name for output in outputs] == [
        "component.playground.message",
        "component.playground.message",
        "component.playground.report",
    ]
    assert outputs[0].payload["message"] == "Hi, Ada!"
    assert outputs[-1].payload["default_snippet"] == "workspace-page"


def test_component_playground_mermaid_page_renders_diagrams_through_sdk_canvas() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    sdk = TuiSdk(Commands())

    extension.run(_engine_context({"tui.sdk": sdk}))

    mermaid = extension._component_pages[extension._component_index["mermaid"]]
    variant = next(case for case in mermaid.usecases if case.key == "variant")
    assert '<pre id="mermaid-variant">[diagram TB] flowchart LR</pre>' in variant.bsml
    assert any(
        call["direction"] == "TB" and call["ascii_only"] is True and "Ingest --> Validate" in call["source"]
        for call in sdk.canvas.calls
    )


def test_component_playground_mermaid_sized_example_passes_zoom_and_limits() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    sdk = TuiSdk(Commands())

    extension.run(_engine_context({"tui.sdk": sdk}))

    mermaid = extension._component_pages[extension._component_index["mermaid"]]
    sized = next(case for case in mermaid.usecases if case.key == "sized")
    assert '<pre id="mermaid-sized">[diagram source] flowchart TD</pre>' in sized.bsml
    sized_call = next(call for call in sdk.canvas.calls if "Promote to all regions" in call["source"])
    assert sized_call["zoom"] == "compact"
    assert sized_call["width"] == 40
    assert sized_call["height"] == 12


def test_component_playground_mermaid_open_button_opens_viewer_with_usecase_limits() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    sdk = TuiSdk(Commands())
    extension.run(_engine_context({"tui.sdk": sdk}))

    mermaid = extension._component_pages[extension._component_index["mermaid"]]
    sized = next(case for case in mermaid.usecases if case.key == "sized")
    assert 'id="mermaid-sized-open"' in sized.bsml
    assert 'onclick="mermaid.open"' in sized.bsml

    extension._on_mermaid_open(UIEvent(name="mermaid.open", element_id="mermaid-sized-open"))

    viewer = sdk.canvas.viewer_calls[-1]
    assert "Promote to all regions" in viewer["source"]
    assert viewer["zoom"] == "compact"
    assert viewer["width"] == 40
    assert viewer["height"] == 12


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

    result = extension.run(_engine_context({"tui.sdk": sdk}))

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


def test_component_playground_diagram_command_attaches_and_opens_viewer() -> None:
    extension_class = _load_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    extension = extension_class()
    extension.on_initialize({})
    commands = Commands()
    sdk = TuiSdk(commands)
    extension.run(_engine_context({"tui.sdk": sdk}))

    handler = commands.registered["/component-playground:diagram"]["handler"]
    handler(FakeApp(), [])
    screen = sdk.runtime.workspace_screen_calls[-1]
    assert screen["key_bindings"] == {"v": "component-playground-open-viewer"}

    screen["on_event"]("", {"event": "ready", "value": None})
    assert sdk.canvas.attach_calls[-1]["element_id"] == "component-playground-diagram"
    assert "A[Plan] --> B[Build]" in sdk.canvas.attach_calls[-1]["source"]

    screen["on_event"]("component-playground-open-viewer", {"event": "click", "value": None})
    assert "A[Plan] --> B[Build]" in sdk.canvas.viewer_calls[-1]["source"]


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
