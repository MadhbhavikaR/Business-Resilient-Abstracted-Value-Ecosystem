---
title: "ADR-0026: Expose Mermaid canvas rendering as the TUI SDK canvas namespace"
status: "Accepted"
date: "2026-11-18"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "sdk", "tui", "mermaid"]
supersedes: ""
superseded_by: ""
---

# ADR-0026: Expose Mermaid canvas rendering as the TUI SDK canvas namespace

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

The `brave_tui` extension renders Mermaid flowcharts as terminal text. The renderer is `CanvasService`. The component playground must show a rendered diagram. Extensions cannot import `brave_tui` internals (rule 11). The TUI SDK offers no way to render a diagram. The SDK contains only the `diagram_canvas` widget, which draws regions and does not parse Mermaid.

## Decision

1. Add the namespace `canvas` to `TuiExtensionSdk`. It is an instance of the public class `TuiSdkCanvas` in `brave_tui_sdk.sdk_canvas`.
2. `TuiSdkCanvas.render_mermaid(source, *, direction, ascii_only, theme, zoom, width, height)` returns the rendered diagram as a `str`.
3. The runtime attribute `canvas` is a `CanvasSdkAdapter`. It builds the render options and returns plain text.
4. The adapter turns a `CanvasError` into a `ValueError`. The message names the failure and ends with a `fix:` line. The SDK does not expose canvas types.

## Consequences

- POS-001: Extensions render Mermaid flowcharts without importing `brave_tui`.
- POS-002: The SDK type set stays small. Callers receive plain text and plain exceptions.
- NEG-001: The SDK surface grows by one namespace. The namespace list in [src/brave_tui_sdk/AGENTS.md](../../src/brave_tui_sdk/AGENTS.md) changes.
- NEG-002: The renderer supports flowchart, state, ER, class, and sequence diagrams. Flowchart, state, ER, and class diagrams use the `layered` layout only. Sequence diagrams ignore `zoom` and reject `direction` other than `source`. Other Mermaid diagram types raise a `ValueError`.
- NEG-003: `render_mermaid` returns text. Colors and warnings are not returned.

## Alternatives Considered

- ALT-001: Let the extension import `brave_tui.tui_canvas`. Rejected. It breaks rule 11.
- ALT-002: Return `CanvasRenderResult` through the SDK. Rejected. It forces the SDK to expose a `brave_tui` type.
- ALT-003: Render the diagram in the extension with a copy of the parser. Rejected. It duplicates the renderer.

## Implementation Notes

- The runtime sets `self.canvas` next to `self.artifacts` in `brave_tui_tui_runtime.py`.
- Update [tui-sdk-reference.md](../architecture/tui-sdk-reference.md) in the same change.
- Tests cover the namespace delegation in `tests/brave_tui_sdk/` and the adapter in `extensions/brave_tui/tests/`.

## References

- [ADR-0025](./adr-0025-expose-cli-catalog-as-core-service.md): the previous ADR in this series.
- [TUI SDK reference](../architecture/tui-sdk-reference.md): the public namespace list.
