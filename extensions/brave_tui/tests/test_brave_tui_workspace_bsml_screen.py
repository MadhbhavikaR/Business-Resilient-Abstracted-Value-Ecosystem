"""Tests for the BRAVE TUI host that renders generic BSML workspace screens."""

from __future__ import annotations

import asyncio

import pytest
from textual.widgets import Input

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_bsml_screen import (
    BraveTuiWorkspaceBsmlScreen,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_bsml_template import (
    BraveTuiWorkspaceBsmlTemplate,
)
from doubles.extensions.brave_tui.test_brave_tui_workspace_bsml_screen.host_app import _HostApp

_TEMPLATE = """
<screen id="sample-screen">
  <section id="sample-panel">
    <p id="sample-code">${code}</p>
    <button id="copy-code">Copy</button>
    <input id="sample-input" value="" />
  </section>
</screen>
"""


def test_template_fills_placeholders_with_escaped_values():
    markup = BraveTuiWorkspaceBsmlTemplate.render(
        _TEMPLATE, {"code": "<A & B>", "enabled": True, "missing": None}
    )

    assert "&lt;A &amp; B&gt;" in markup
    assert "${code}" not in markup


def test_template_renders_booleans_and_none_as_text():
    template = '<screen id="s"><p id="v">${flag}|${empty}</p></screen>'

    assert BraveTuiWorkspaceBsmlTemplate.render(template, {"flag": True, "empty": None}) == (
        '<p id="v">true|</p>'
    )


def test_template_rejects_non_screen_root():
    with pytest.raises(ValueError, match="<section>") as info:
        BraveTuiWorkspaceBsmlTemplate.render('<section id="s"></section>', {})

    assert "fix:" in str(info.value)


def test_template_rejects_placeholder_without_model_value():
    with pytest.raises(ValueError, match="code") as info:
        BraveTuiWorkspaceBsmlTemplate.render(_TEMPLATE, {})

    assert "fix:" in str(info.value)


def test_mapped_key_presses_button_and_reports_element_id():
    events: list[tuple[str, dict[str, object]]] = []
    panel = BraveTuiWorkspaceBsmlScreen(
        screen_id="sample",
        template=_TEMPLATE,
        model={"code": "ABCD-1234"},
        on_event=lambda element, payload: events.append((element, payload)),
        key_bindings={"f2": "copy-code"},
    )

    async def _scenario() -> None:
        app = _HostApp(panel)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("f2")
            await pilot.pause()

    asyncio.run(_scenario())

    assert any(element == "copy-code" for element, _ in events)


def test_printable_key_is_typed_into_focused_input_not_mapped():
    events: list[tuple[str, dict[str, object]]] = []
    panel = BraveTuiWorkspaceBsmlScreen(
        screen_id="sample",
        template=_TEMPLATE,
        model={"code": "ABCD-1234"},
        on_event=lambda element, payload: events.append((element, payload)),
        key_bindings={"c": "copy-code"},
    )

    async def _scenario() -> str:
        app = _HostApp(panel)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_focus(app.query_one(Input))
            await pilot.pause()
            await pilot.press("c")
            await pilot.pause()
            return app.query_one(Input).value

    typed = asyncio.run(_scenario())

    assert typed == "c"
    assert not any(element == "copy-code" for element, _ in events)


def test_closed_event_is_reported_once_on_unmount():
    events: list[tuple[str, dict[str, object]]] = []
    panel = BraveTuiWorkspaceBsmlScreen(
        screen_id="sample",
        template=_TEMPLATE,
        model={"code": "ABCD-1234"},
        on_event=lambda element, payload: events.append((element, payload)),
        key_bindings={},
    )

    async def _scenario() -> None:
        app = _HostApp(panel)
        async with app.run_test() as pilot:
            await pilot.pause()
            await panel.remove()
            await pilot.pause()

    asyncio.run(_scenario())

    closed = [item for item in events if item[1].get("event") == "closed"]
    assert closed == [("", {"event": "closed", "value": None})]


def test_update_keeps_text_typed_in_an_input():
    async def scenario() -> str:
        panel = BraveTuiWorkspaceBsmlScreen(
            screen_id="sample",
            template=_TEMPLATE,
            model={"code": "first"},
            on_event=lambda element, payload: None,
            key_bindings={},
        )
        app = _HostApp(panel)
        async with app.run_test() as pilot:
            await pilot.pause()
            typed = panel.query_one("#sample-input", Input)
            typed.value = "typed-by-user"
            panel.update_model({"code": "second"})
            await pilot.pause()
            await pilot.pause()
            return panel.query_one("#sample-input", Input).value

    assert asyncio.run(scenario()) == "typed-by-user"
