# Mermaid Rendering Migration: Analysis and Handover

**Status:** Analysis complete; implementation not started  
**Target:** [fasouto/termaid](https://github.com/fasouto/termaid)  
**Scope:** `extensions/brave_tui` and the public TUI SDK canvas namespace

## 1. Goal

Replace BRAVE's custom Mermaid layout and drawing implementation with `termaid`. Preserve the existing TUI experience and add hierarchical drill-down.

Required interaction:
1. Show a high-level system diagram.
2. Select and activate a node by mouse or keyboard.
3. Open a child diagram for that node (for example, a server node opens its deployments).
4. Activate a deployment to inspect its configuration or open a further detail view.
5. Navigate back through the hierarchy and restore the parent selection and viewport.

Drill-down is an application interaction and data-resolution feature. Do not assume it is supplied by the renderer.

## 2. Existing implementation

### 2.1 Rendering pipeline

The current implementation is owned by the `brave_tui` extension. The SDK provides a public boundary so extensions do not import `brave_tui` internals.

```mermaid
flowchart TD
    A[Mermaid source] --> B[CanvasSdkAdapter]
    B --> C[CanvasService]
    C --> D[CanvasParser]
    D --> E{Diagram kind}
    E -->|Graph / state / ER / class| F[CanvasDiagram]
    E -->|Sequence| G[CanvasSequenceDiagram]
    F --> H[CanvasLayoutEngine]
    H --> I[CanvasScene]
    I --> J[CanvasRenderer]
    G --> K[CanvasSequenceRenderer]
    J --> L[Rich Text rows]
    K --> L
    L --> M[DiagramCanvasWidget]
    M --> N[Viewer screen or inline diagram]
```

| File / area | Current responsibility |
|---|---|
| `brave_tui/tui_canvas/brave_tui_canvas_service.py` | Orchestrates validation, parsing, layout, rendering, zoom levels, and width/height checks. |
| `brave_tui/tui_canvas/brave_tui_canvas_parser.py` and parser modules | Parse Mermaid into BRAVE-owned semantic models. |
| `brave_tui/tui_canvas/brave_tui_canvas_diagram.py` | Stores graph nodes, edges, subgraphs, class definitions, warnings, and source. |
| `brave_tui/tui_canvas/brave_tui_canvas_sequence_diagram.py` | Stores sequence participants and ordered events. |
| `brave_tui/tui_canvas/brave_tui_canvas_layout_engine.py` and layout modules | Calculate node/subgraph boxes, edge routes, and labels. |
| `brave_tui/tui_canvas/brave_tui_canvas_scene.py` | Caches a layout and redraws it with a selected node. |
| `brave_tui/tui_canvas/brave_tui_canvas_renderer.py` | Draws graph scenes into Rich `Text` rows. |
| `brave_tui/tui_canvas/brave_tui_canvas_sequence_renderer.py` | Renders sequence diagrams and records event row spans. |
| `brave_tui/tui_canvas/brave_tui_canvas_render_options.py` | Defines direction, layout, theme, zoom, wrapping, and output limits. |

The graph path uses a BRAVE-owned parser and layered layout engine. The sequence path has a separate event model and renderer. Graph scenes are cached by detail level. Automatic zoom tries normal, compact, then overview.

The current documented diagram types are flowchart/graph, state, ER, class, and sequence. The only documented layout is `layered`.

### 2.2 Selection and viewer

| File / area | Current responsibility |
|---|---|
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_session.py` | Owns selection, search, zoom, hit regions, and inspection state. |
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_screen.py` | Provides full-screen viewing, inspector, search, and keyboard actions. |
| `brave_tui/tui_canvas/brave_tui_canvas_inline_diagram.py` | Connects a viewer session to an inline diagram widget. |
| `src/brave_tui_sdk/screen_components/diagram_canvas/diagram_canvas_widget.py` | Generic Textual widget for text rows, clickable regions, keyboard navigation, zoom, and pan. |
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_app.py` | Hosts the viewer as a stand-alone app for `canvas:tui`. |

The widget receives rendered rows and a map of region IDs to rectangles. It does not parse Mermaid. A click selects a region; a double-click activates it. Enter activates the selected region. Arrow keys and `h`/`j`/`k`/`l` move selection. Tab and Shift+Tab cycle through regions.

The full viewer inspector displays node ID, label, shape, classes, subgraph, incoming edges, and outgoing edges. Sequence selection identifies an event and its participants.

**Current interaction limit:** activation opens the inspector only. There is no parent/child diagram model, detail-provider contract, breadcrumb stack, or deployment/configuration resolver. The inline adapter currently ignores the activation flag and only updates selection.

### 2.3 SDK and command entry points

- `src/brave_tui_sdk/sdk_canvas.py` exposes `TuiSdkCanvas`.
- `brave_tui_canvas_sdk_adapter.py` owns the service boundary and converts `CanvasError` into `ValueError` messages with a `fix:` instruction.
- Public SDK methods are `render_mermaid`, `open_viewer`, and `attach_diagram`.
- The runtime injects the adapter into the SDK. Extensions must not import `brave_tui` internals.
- CLI commands are `canvas:render`, `canvas:validate`, and `canvas:tui`.
- The component playground uses `sdk.canvas.render_mermaid` for Mermaid examples and the SDK widget/viewer methods for interactive examples.

Read these contracts before editing:
- `docs/adr/adr-0026-expose-mermaid-canvas-as-tui-sdk-namespace.md`
- `docs/adr/adr-0027-add-interactive-mermaid-canvas-to-tui-sdk.md`
- `docs/architecture/tui-sdk-reference.md`
- `extensions/brave_tui/docs/api.md`
- `extensions/brave_tui/AGENTS.md`
- `src/brave_tui_sdk/AGENTS.md`

### 2.4 Dependencies and tests

`extensions/brave_tui/pyproject.toml` currently declares `lark==1.3.1` and `networkx==3.6.1`. They support the current parser/layout path. Remove them only after a repository-wide usage audit confirms that no other `brave_tui` module uses them.

Relevant tests include:
- `extensions/brave_tui/tests/test_tui_canvas_sdk_adapter.py`
- `extensions/brave_tui/tests/test_tui_canvas_viewer.py`
- Canvas parser, service, CLI, renderer, layout, and widget tests under `extensions/brave_tui/tests/` and `tests/brave_tui_sdk/`.

Extension verification:
```bash
uv run --system-certs pytest -q extensions/brave_tui/tests
brave-core-sdk extension validate extensions/brave_tui
```

The root contract also requires Ruff lint/format checks and the full test suite before reporting completion. Run the extension build target when extension code or metadata changes.

## 3. termaid assessment

Upstream: https://github.com/fasouto/termaid

The upstream README documents:
- A pure-Python core with no runtime dependencies.
- 18 diagram types, including flowcharts, sequence, class, ER, state, block, architecture, mindmap, timeline, and others.
- `render(source) -> str` for plain-text rendering.
- `render_styled(source) -> dict` for line/chunk output with style-role metadata.
- `render_rich(source, theme=...)` with the optional Rich extra.
- A Textual `MermaidWidget` with the optional `textual` extra.
- `partial=True` for incomplete/streaming source.
- Approximate grid/barycenter layout and A*-based edge routing. Dense diagrams can have crossings or large gaps.

| Requirement | Upstream evidence | Implication |
|---|---|---|
| Replace custom drawing/layout | Public `render`, `render_styled`, and `render_rich` APIs | Use the Python API directly; do not shell out to the CLI in the runtime. |
| Rich/Textual presentation | Optional Rich output and Textual widget | Verify the widget lifecycle before adopting it. It is not known to implement BRAVE selection. |
| Clickable node selection | No documented hit-test or node-region API | BRAVE must supply node identity and hit-region mapping. |
| Keyboard selection/activation | No documented BRAVE-style navigation API | Keep navigation in the BRAVE SDK widget/session layer. |
| Hierarchical drill-down | No documented detail-provider API | Add a BRAVE-owned detail model/provider and navigation stack. |
| Broad Mermaid support | 18 diagram types documented | Expand supported-type tests and define interaction per type. |
| Stable semantic node mapping | `render_styled` documents flowchart style keys such as `nodestyle:<id>` | Prototype whether style chunks expose enough geometry to map IDs to clickable rectangles. Do not assume support across all types. |

### 3.1 Critical integration risk

`termaid` is a renderer, not a graph interaction or drill-down framework. Its documented public API returns text or styled chunks. It does not document a public layout object with node rectangles or a node-activation callback.

For flowcharts, `render_styled` documents style roles such as `nodestyle:<id>`. Prototype these chunks to determine whether BRAVE can derive reliable hit regions for node IDs. Verify borders, labels, multiline labels, styles, wrapping, Unicode cell widths, and repeated style runs. Do not build hit testing from guessed string matching.

If styled output cannot provide stable node rectangles, stop and choose a supported design before deleting the semantic parser/layout. Evaluate:
1. Keep a minimal BRAVE semantic parser for node IDs and relationships while termaid owns layout/rendering. Derive hit regions only from a documented and tested output contract.
2. Add an explicit node-to-rendered-region mapping contract upstream or in a BRAVE-owned adapter.
3. Use a different interaction surface for types without stable hit regions, and document the limitation.

Do not silently fall back to the old renderer. The root repository contract prohibits silent fallback and unnecessary compatibility wrappers.

## 4. Proposed drill-down model

Keep drill-down data separate from Mermaid source. Mermaid describes visible topology; a BRAVE-owned detail model resolves an activated node to the next view or a detail panel.

Example hierarchy:

```mermaid
flowchart TD
    A[Environment] --> B[Server]
    B --> C[Deployment A]
    B --> D[Deployment B]
    C --> E[Deployment configuration]
    D --> F[Deployment configuration]
```

Expected interaction:
- Activate `Server`: open a child diagram containing its deployments.
- Activate `Deployment A`: open deployment-specific detail or configuration.
- Press Escape/Backspace: return to the parent and restore selection and viewport.
- Use breadcrumbs to jump to an ancestor.
- Keep Enter and mouse activation equivalent.
- Keep arrow-key movement, Tab navigation, search, pan, and zoom available at each level.

The detail contract must define:
- Stable diagram/context ID and node ID.
- Child diagram source or structured detail payload.
- Display title and optional summary.
- Whether activation opens a child diagram, inspector, or external BRAVE view.
- Parent reference for back navigation.
- Behaviour for unresolved nodes and invalid child sources.

Do not infer configuration from a node label. Resolve details from an explicit provider or structured data source. Keep secrets and sensitive configuration values out of labels and inspector output.

## 5. Migration TODOs

### Phase 0 — Baseline and contract
- [ ] Read root, extension, SDK, and component-playground agent contracts before code changes.
- [ ] Record baseline test and lint results on the target branch.
- [ ] Inventory imports of `brave_tui.tui_canvas`, `lark`, and `networkx` across the repository.
- [ ] Confirm public SDK methods and all extension/demo call sites.
- [ ] Create a migration ADR that supersedes or updates ADR-0026/0027 where responsibilities change.

### Phase 1 — termaid compatibility spike
- [ ] Select and pin a reviewed termaid release in the extension dependency declaration.
- [ ] Verify Python compatibility with BRAVE's Python 3.11 floor.
- [ ] Prototype `render`, `render_styled`, and, if useful, `render_rich` against every currently supported diagram type.
- [ ] Prototype flowchart chunks and verify whether `nodestyle:<id>` maps to complete node rectangles.
- [ ] Verify node ID preservation with punctuation, spaces, Markdown, Unicode, and repeated labels.
- [ ] Verify multiline labels, subgraphs, edge labels, class styles, and all four flow directions.
- [ ] Verify terminal cell widths and existing width/height constraints.
- [ ] Measure render time/output size on small, medium, large, and dense diagrams.
- [ ] Decide and document the hit-region strategy before removing current layout code.
- [ ] Verify whether termaid's Textual widget fits BRAVE. Otherwise keep the generic BRAVE widget.

### Phase 2 — Rendering replacement
- [ ] Implement termaid-backed rendering behind the existing SDK adapter boundary.
- [ ] Use the Python API, not a subprocess invocation of the CLI.
- [ ] Convert termaid output into Rich `Text` rows consumed by `DiagramCanvasWidget`.
- [ ] Preserve theme, ASCII, direction, wrapping, zoom/size limits, warnings, and actionable errors where supported.
- [ ] Define explicit behaviour for unsupported options/types. Do not ignore options silently.
- [ ] Replace the custom parser/layout/drawing path only after the semantic mapping spike passes.
- [ ] Retain only BRAVE-owned code required for selection, hit testing, navigation, and drill-down.
- [ ] Remove obsolete parser/layout modules and dependencies after repository-wide usage checks.
- [ ] Update CLI help, extension docs, SDK reference, component playground, and affected ADRs in the same change.

### Phase 3 — Node activation and drill-down
- [ ] Define a typed, extension-safe detail-provider contract. Keep BRAVE internals behind the SDK boundary.
- [ ] Define stable context IDs and node IDs for detail lookup.
- [ ] Add a navigation stack containing each diagram source, selected node, viewport, and parent context.
- [ ] Make mouse activation, double-click, and Enter invoke the same activation path.
- [ ] Open a child diagram when the provider returns one.
- [ ] Show structured details when the provider returns a detail payload instead.
- [ ] Add breadcrumbs and back navigation. Restore parent selection and viewport on return.
- [ ] Define behaviour for nodes without registered details.
- [ ] Add an example: server → deployments → deployment configuration.
- [ ] Ensure inline diagrams can activate nodes or document that inline mode is selection-only.

### Phase 4 — Regression and expanded coverage
- [ ] Add golden-output tests for current diagrams before replacing the renderer.
- [ ] Add tests for all 18 termaid diagram types and document which types BRAVE exposes interactively.
- [ ] Test node-region mapping after wrapping, resizing, zooming, and scrolling.
- [ ] Test mouse click, double-click, Enter, arrow keys, Tab, search, zoom, pan, and back navigation.
- [ ] Test nested drill-down at least three levels deep.
- [ ] Test missing providers, missing node IDs, malformed child diagrams, and empty detail results.
- [ ] Test restoration of parent selection and viewport.
- [ ] Test large and dense diagrams for latency and readability.
- [ ] Run extension tests, SDK tests, Ruff lint/format, full pytest, extension validation, and the required build target.
- [ ] Update this file with completed items, decisions, ADR, and test links.

## 6. Acceptance criteria

- BRAVE uses termaid for Mermaid rendering; the old layout/drawing implementation is removed when no longer needed.
- Existing SDK entry points remain coherent and documented. Public API changes have an ADR and updated SDK reference.
- Existing diagrams retain documented behaviour or have an explicit tested migration note.
- Every selectable rendered node maps to a stable Mermaid node ID. No label-based guessing.
- Mouse and keyboard activation open the same detail path.
- Server → deployments → deployment configuration works as nested navigation.
- Back navigation restores parent context, selected node, and viewport.
- Unsupported interaction types fail clearly. No silent fallback to the legacy renderer.
- Tests cover integration, hit testing, navigation, drill-down, errors, and performance boundaries.

## 7. Handover notes

1. Start with the Phase 1 compatibility spike. Do not begin by deleting the existing parser or layout engine.
2. Read root `AGENTS.md`, `extensions/brave_tui/AGENTS.md`, and `src/brave_tui_sdk/AGENTS.md` again before editing.
3. Preserve the SDK boundary. Extensions must not import `brave_tui` internals.
4. The existing widget already supports rectangular hit regions and activation. Reuse it unless the termaid Textual widget proves a better fit and preserves BRAVE's interaction contract.
5. The full viewer has an inspector but no hierarchy. The inline diagram ignores activation. Treat both as explicit migration work.
6. termaid's public documentation does not promise click handling, node hitboxes, or drill-down. Prove the mapping strategy with tests before committing to it.
7. Do not commit unless the user asks.

## 8. References

- termaid upstream: https://github.com/fasouto/termaid
- termaid styled-output documentation: https://github.com/fasouto/termaid#editor-and-tool-integration
- ADR-0026: `docs/adr/adr-0026-expose-mermaid-canvas-as-tui-sdk-namespace.md`
- ADR-0027: `docs/adr/adr-0027-add-interactive-mermaid-canvas-to-tui-sdk.md`
- SDK canvas: `src/brave_tui_sdk/sdk_canvas.py`
- Canvas adapter: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_sdk_adapter.py`
- Canvas service: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_service.py`
- Viewer session: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_viewer_session.py`
- Viewer screen: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_viewer_screen.py`
- Interactive widget: `src/brave_tui_sdk/screen_components/diagram_canvas/diagram_canvas_widget.py`
