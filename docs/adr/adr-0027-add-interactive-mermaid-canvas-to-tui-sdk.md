---
title: "ADR-0027: Add an interactive Mermaid canvas to the TUI SDK"
status: "Accepted"
date: "2026-11-18"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "sdk", "tui", "mermaid", "canvas"]
supersedes: ""
superseded_by: ""
---

# ADR-0027: Add an interactive Mermaid canvas to the TUI SDK

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

ADR-0026 exposes `sdk.canvas.render_mermaid`. That call returns plain text. The text cannot respond to keys. The full interactive viewer runs only as the `canvas:tui` command. An extension cannot start a second Textual `App` inside the running workspace. Extension authors need an interactive diagram inside their own screen.

## Decision

1. Add `TuiSdkCanvas.open_viewer(source, *, direction, ascii_only, theme, zoom)`. It opens the full interactive viewer as a pushed screen. The viewer closes with `q` or Escape.
2. Add `TuiSdkCanvas.attach_diagram(screen_id, element_id, source, *, direction, ascii_only, theme, zoom)`. It binds a Mermaid diagram to a `canvas-diagram` element on an open workspace screen.
3. The `canvas-diagram` BSML tag renders a `DiagramCanvasWidget`. Arrow keys and `h`, `j`, `k`, `l` move the selection. Tab and Shift+Tab cycle nodes. Enter activates a node.
4. The attached widget selects nodes only. The inspector stays in the full viewer.
5. The adapter turns a `CanvasError` into a `ValueError`. The message ends with a `fix:` line. The SDK does not expose canvas types.

## Consequences

- POS-001: Extensions show an interactive diagram without importing `brave_tui`.
- POS-002: The full viewer opens on demand from any extension screen.
- NEG-001: The SDK surface grows by two methods. The namespace list in [src/brave_tui_sdk/AGENTS.md](../../src/brave_tui_sdk/AGENTS.md) and [tui-sdk-reference.md](../architecture/tui-sdk-reference.md) change in the same change.
- NEG-002: `attach_diagram` runs only after the target screen is drawn. Call it after `open_workspace_screen` and a refresh. The call raises a `ValueError` if the element is missing.
- NEG-003: The renderer uses the `layered` layout for graph diagrams only. Sequence diagrams step by event: each message, note, or block is a selectable region with the id `event-<index>`. Zoom does not change them.

## Alternatives Considered

- ALT-001: Start a second Textual `App` from the extension. Rejected. The workspace app already owns the terminal.
- ALT-002: Show only a key that opens the viewer. Rejected. The diagram would not appear inline.
- ALT-003: Let the extension bind widgets directly. Rejected. It breaks rule 11.

## Implementation Notes

- The viewer splits into `CanvasViewerScreen` (pushed) and `CanvasViewerApp` (for `canvas:tui`).
- `CanvasInlineDiagram` binds a `CanvasViewerSession` to a `DiagramCanvasWidget` through `set_selection_handler`.
- The runtime sets `self.canvas` next to `self.artifacts` in `brave_tui_tui_runtime.py`.
- Tests cover the namespace delegation in `tests/brave_tui_sdk/`, the adapter and widget in `extensions/brave_tui/tests/`, and the workspace bind lookup in `extensions/brave_tui/tests/test_tui_app.py`.

## References

- [ADR-0026](./adr-0026-expose-mermaid-canvas-as-tui-sdk-namespace.md): the Mermaid canvas namespace that this ADR extends.
- [TUI SDK reference](../architecture/tui-sdk-reference.md): the public namespace list.
