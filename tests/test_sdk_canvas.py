"""Tests for the public TUI canvas SDK namespace."""

from __future__ import annotations

from types import SimpleNamespace

from brave_tui_sdk.sdk_canvas import TuiSdkCanvas
from doubles.extensions.canvas import Canvas


def test_canvas_sdk_forwards_non_default_arrowhead_styles() -> None:
    canvas = Canvas()
    sdk = TuiSdkCanvas(SimpleNamespace(canvas=canvas))

    rendered = sdk.render_mermaid("flowchart LR\nA --> B\n", arrow_style="open")
    sdk.open_viewer("flowchart LR\nA --> B\n", arrow_style="chevron")
    sdk.attach_diagram("screen", "diagram", "flowchart LR\nA --> B\n", arrow_style="open")

    assert rendered.startswith("[diagram source]")
    assert canvas.calls[-1]["arrow_style"] == "open"
    assert canvas.viewer_calls[-1]["arrow_style"] == "chevron"
    assert canvas.attach_calls[-1]["arrow_style"] == "open"


def test_canvas_sdk_preserves_default_arrowhead_compatibility() -> None:
    canvas = Canvas()
    sdk = TuiSdkCanvas(SimpleNamespace(canvas=canvas))

    sdk.render_mermaid("flowchart LR\nA --> B\n")
    sdk.open_viewer("flowchart LR\nA --> B\n")
    sdk.attach_diagram("screen", "diagram", "flowchart LR\nA --> B\n")

    assert canvas.calls[-1]["arrow_style"] == "filled"
    assert canvas.viewer_calls[-1]["arrow_style"] == "filled"
    assert canvas.attach_calls[-1]["arrow_style"] == "filled"
