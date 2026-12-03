# Mermaid Rendering Migration: Analysis and Handover

**Status:** Implementation started; first text-layout improvements added  
**Target renderer:** [fasouto/termaid](https://github.com/fasouto/termaid)  
**Observed upstream version:** `0.14.1` on `main` at the time of review  
**Scope:** `extensions/brave_tui` and the public TUI SDK canvas namespace

## 1. Goal

Improve BRAVE's existing Mermaid implementation with selected rendering and text-layout ideas from `termaid`. Do not add `termaid` as a runtime or development dependency. Keep BRAVE's parser, layout engine, renderer, SDK boundary, and TUI interaction model. Add hierarchical drill-down as a separate BRAVE-owned feature.

Required interaction:
1. Show a high-level system diagram.
2. Select and activate a node by mouse or keyboard.
3. Open a child diagram for that node (for example, a server opens its deployments).
4. Activate a deployment to inspect its configuration or open a further detail view.
5. Navigate back through the hierarchy and restore the parent selection and viewport.

Drill-down is an application interaction and data-resolution feature. Do not assume it is supplied by the renderer.

## 2. Comparative architecture

### 2.1 BRAVE today

The current implementation is owned by the `brave_tui` extension. The SDK provides a public boundary so extensions do not import `brave_tui` internals.

```mermaid
flowchart TD
    A[Mermaid source] --> B[CanvasSdkAdapter]
    B --> C[CanvasService]
    C --> D[CanvasParser]
    D --> E{Diagram kind}
    E -->|Flowchart / state / ER / class| F[CanvasDiagram]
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

The current documented types are flowchart/graph, state, ER, class, and sequence. The only documented layout is `layered`.

### 2.2 BRAVE interaction model today

| File / area | Current responsibility |
|---|---|
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_session.py` | Owns selection, search, zoom, hit regions, and inspection state. |
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_screen.py` | Provides full-screen viewing, inspector, search, and keyboard actions. |
| `brave_tui/tui_canvas/brave_tui_canvas_inline_diagram.py` | Connects a viewer session to an inline diagram widget. |
| `src/brave_tui_sdk/screen_components/diagram_canvas/diagram_canvas_widget.py` | Generic Textual widget for text rows, clickable regions, keyboard navigation, zoom, and pan. |
| `brave_tui/tui_canvas/brave_tui_canvas_viewer_app.py` | Hosts the viewer as a stand-alone app for `canvas:tui`. |

The widget receives rendered rows and a map of region IDs to rectangles. It does not parse Mermaid. A click selects a region; a double-click activates it. Enter activates the selected region. Arrow keys and `h`/`j`/`k`/`l` move selection. Tab and Shift+Tab cycle through regions.

The full viewer inspector displays node ID, label, shape, classes, subgraph, incoming edges, and outgoing edges. Sequence selection identifies an event and its participants.

**Current interaction gaps:**
- Activation opens the inspector only. There is no parent/child diagram model, detail-provider contract, breadcrumb stack, or deployment/configuration resolver.
- The inline adapter ignores the activation flag and only updates selection.
- Clickable geometry is produced by BRAVE's own layout model. Replacing that model without a new geometry contract breaks hit testing.

### 2.3 SDK and command boundary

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

### 2.4 Current dependencies and tests

`extensions/brave_tui/pyproject.toml` declares `lark==1.3.1` and `networkx==3.6.1`. They support the current parser/layout path. Remove them only after a repository-wide usage audit confirms that no other `brave_tui` module uses them.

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

## 3. Inspiration review: useful upstream techniques

Upstream: https://github.com/fasouto/termaid  
Reviewed source: `main`, package metadata reports version `0.14.1`. Pin a release or commit during implementation; do not depend on a moving branch.

The README documents 18 diagram types: flowchart, sequence, class, ER, state, block, git, gantt, architecture, pie, treemap, mindmap, timeline, kanban, quadrant, XY chart, user journey, and packet.

Upstream package metadata and APIs were reviewed for design ideas. BRAVE does not install, import, vendor, or invoke termaid. The repository keeps its current dependency set.

### 3.1 Upstream techniques reviewed

| Technique | Output / purpose | BRAVE use |
|---|---|---|
| Plain text rendering | Unicode/ASCII output with explicit spacing and wrapping controls. | Improve BRAVE's own text layout and ASCII rendering. |
| `termaid.render_styled(source, ...)` | Versioned dictionary: `{"version": 1, "lines": [[{"text": ..., "style": ...}]]}`. Joining chunks reproduces the corresponding plain render. | Preferred integration candidate because BRAVE can map style roles into Rich styles without using termaid's theme palette. |
| Named themes | A small set of readable theme palettes. | Extend BRAVE's own theme definitions and preserve selection contrast. |
| Textual widget | Renderer-owned display component. | Retain BRAVE's generic widget. Its selection and navigation contract already fits BRAVE. |
| Semantic parse model | Structured node and edge data. | Keep BRAVE's own parser and semantic model. |
| Explicit type diagnostics | Clear unsupported-type reporting. | Keep BRAVE's structured `CanvasError` contract and add missing diagnostics as needed. |

Important API details from upstream:
- `render_styled` returns line chunks with style-role strings; it does **not** document node rectangles or an explicit hit-test map.
- Documented style roles include `default`, `node`, `label`, `bold_label`, `italic_label`, `edge`, `arrow`, `edge_label`, `subgraph`, `subgraph_label`, chart `section:N` roles, `class:<name>`, `nodestyle:<id>`, and `linkstyle:<index>`.
- `nodestyle:<id>` and `class:<name>` identify custom style runs for flowchart nodes. They do not prove that every cell inside a node has the node ID. The label role can remain generic when no node-level style is set.
- `render_rich` can preserve termaid's style mapping. BRAVE must test if selection highlighting can be layered on without discarding those styles.

### 3.2 Features to implement in BRAVE

These are design ideas from the upstream review. Implement them with BRAVE-owned algorithms and tests. Do not import upstream modules or add a termaid dependency.

| termaid feature | Why it is valuable | Migration requirement |
|---|---|---|
| Adaptive width fitting | It first tightens spacing, then wraps labels to fit the available terminal width. | Add a deterministic fit policy that reduces inter-node gap/padding before label wrapping. Expose the chosen settings in diagnostics. |
| Cell-aware text measurement | It accounts for East Asian wide/fullwidth glyphs, emoji presentation, and combining marks. | Use terminal-cell width, not Python string length, for boxes, hit regions, and viewport bounds. Test CJK, emoji, combining marks, and mixed scripts. |
| Identifier-aware wrapping | It prefers whitespace and punctuation, then identifier boundaries such as camelCase and member access, before hard splitting. | Reuse or adapt this algorithm for long deployment names, resource IDs, config keys, and code-like labels. Preserve explicit newlines and never split a wide grapheme/cell. |
| Multiple visual themes | Upstream supports a theme set and theme-independent styled output. | Keep BRAVE theme tokens independent from termaid theme names. Map style roles to BRAVE palette roles. Add high-contrast and monochrome snapshots. |
| ASCII and arrow styles | Makes diagrams readable on limited terminals and allows different arrowhead conventions. | Preserve ASCII mode and add an explicit arrow style option if it fits the existing CLI/SDK contract. |
| Broad diagram family support | 18 renderers cover topology, sequence, planning, data, and status diagrams. | Expand the render-only type matrix. Do not assume all types expose selectable nodes. |
| Partial/streaming rendering | `partial=True` repairs an unfinished trailing line and omits incomplete terminal edges/messages until targets arrive. | Consider for live workflow/progress output. Keep partial parsing opt-in and never treat a partial diagram as a validated final artifact. |
| Lazy imports | Upstream defers renderer, Rich, and Textual imports until the relevant API is called. | Keep optional imports lazy so the TUI startup path does not pay for diagram rendering when no diagram is shown. |
| Markdown block extraction / CLI piping | Upstream can draw Mermaid blocks from Markdown and read stdin. | Consider a later BRAVE CLI feature for render-preview of docs/PR descriptions. Keep it out of the core renderer migration unless a current use case needs it. |
| Safe source normalization | Upstream strips control characters and normalizes line endings before drawing. | Validate untrusted diagram labels before terminal output. Do not allow C0/C1 controls or escape sequences into Rich/Textual content. |
| Explicit type diagnostics | Upstream exposes a type check and CLI diagnostic codes. | Translate unsupported diagram types and empty renders into structured BRAVE errors with a concrete fix. Never interpret an empty render as success. |

### 3.3 Important difference: render-only types vs graph interaction

The phrase “18 diagram types” refers to a broad collection of visualizations, not 18 diagram types with individually selectable nodes.

Many types represent data or ordered content rather than a graph of independently selectable objects: pie, XY chart, gantt, timeline, journey, and packet are examples. Define two distinct capability sets:
1. **Renderable types:** source types termaid can draw.
2. **Interactive types:** types for which BRAVE can identify a stable selectable semantic item, map it to terminal cells, and activate it.

Start with flowcharts, because the current BRAVE interaction contract is node-centric. Add sequence events as a separate selectable-item kind. Add class/ER/state/architecture/block only after a type-specific identity and hit-region model passes tests. For chart/timeline types, selection can target a series, row, section, or event only when termaid supplies a stable semantic identity and BRAVE can map it to exact cells.

Do not mark a diagram type “interactive” based only on successful text rendering.

### 3.4 Existing BRAVE gaps and implementation opportunities

| Dimension | Current BRAVE implementation | termaid | Consequence |
|---|---|---|---|
| Flowchart parsing | BRAVE-owned parser modules and graph model | Own recursive-descent parser and graph model | Do not keep two complete parsers without a defined owner. Use termaid as rendering owner and only retain the minimal semantic data BRAVE needs. |
| Graph layout | Layered layout engine with node/subgraph boxes and routed edge geometry | Grid/barycenter layout and A*-based edge routing, with adaptive spacing/width fitting | Compare output on representative BRAVE diagrams. Keep golden tests for layout changes. |
| Diagram breadth | Flowchart, state, ER, class, sequence documented | 18 diagram types documented | Adopt the broader renderer coverage in stages. |
| Node hit regions | Explicit boxes from BRAVE's layout model | No documented public node rectangle/hit-test API | This is the main migration blocker for clickable flowchart nodes. |
| Text rendering | Rich `Text` with BRAVE theme and custom glyphs | Plain text, styled chunks, or optional Rich `Text` | Prefer `render_styled` and map to BRAVE theme tokens. |
| Width management | Detail-level zoom, fixed output limits, optional wrapping | Adaptive gap/padding reductions followed by label wrapping | Add fit-to-width before relying only on zoom-out levels. |
| Zoom | Changes node label detail level (overview/compact/normal/detailed) | Rendering knobs and width fitting; no equivalent semantic detail levels documented | Keep BRAVE semantic detail-level zoom as a separate interaction feature if it remains useful; do not conflate it with terminal fit. |
| Themes | BRAVE themes and glyph options | termaid themes and theme-neutral style roles | Retain a BRAVE palette mapping so the renderer does not own application colours. |
| Partial source | Not documented as a current BRAVE CanvasService capability | `partial=True` repairs unfinished source lines | Add as a separate opt-in enhancement after static rendering and validation are stable. |
| Textual interaction | BRAVE's widget owns selection, navigation, pan, and zoom | Optional `MermaidWidget` | Keep BRAVE's widget unless equivalent behaviour is demonstrated. |

### 3.5 Implementation and safety risks

1. **Hit-region mapping:** `render_styled` returns a sequence of styled text chunks. Style keys do not provide node coordinates. A generic `node`/ `label` run can cover cells for multiple nodes. Do not infer identity from visible labels or string searches.
2. **Semantic model ownership:** termaid's `parse()` currently documents a graph model, but that model is a third-party API dependency. Avoid exporting its classes across BRAVE's SDK. If required, isolate it within the adapter and pin the version.
3. **Output contract:** record and validate `render_styled`'s `version` field. Reject unknown schema versions with an actionable error instead of assuming chunk shape.
4. **Unicode alignment:** use termaid's cell-width behaviour or a compatible BRAVE utility for coordinates. Rich string offsets and terminal cell coordinates are not interchangeable.
5. **Source safety:** sanitize control characters and test terminal escape injection in labels. Preserve source for diagnostics, but never echo unsafe control bytes into the terminal.
6. **Performance:** termaid describes graph routing as approximate and dense layouts can cross or leave large gaps. Measure time, memory, output size, and usability for large/dense diagrams.
7. **Alpha lifecycle:** the upstream package metadata marks the project Alpha. Pin an exact package version and keep upgrade tests; do not track `main` automatically.
8. **Option mismatch:** termaid options are not a drop-in match for BRAVE's `direction`, `zoom`, `layout`, `wrap`, `width`, `height`, and theme contracts. Map each option explicitly or reject it.
9. **Unknown diagram handling:** termaid can return an empty drawing for types it does not draw. Check `type_problem` and reject empty output where a diagram is expected.

If no reliable hit-region contract is possible from the public API, choose one of these paths before removing the old geometry implementation:
- Keep a minimal semantic parser or identity extractor for flowchart node IDs and relationships, while termaid owns layout and rendering. Do not retain the full old renderer.
- Propose an upstream termaid API that returns a public render document with node/element geometry.
- Limit interactive selection to types where the adapter can prove stable identities and exact cell bounds. Render-only support remains useful for the other types.

Do not silently fall back to the old renderer. The root repository contract prohibits silent fallback and unnecessary compatibility wrappers.

## 4. BRAVE implementation architecture

Separate rendering, semantic identity, and navigation. The SDK remains the public integration boundary.

```mermaid
flowchart TD
    A[Mermaid source] --> B[BRAVE Canvas SDK adapter]
    B --> C[termaid render API]
    C --> D[StyledDocument]
    D --> E[BRAVE style mapper]
    E --> F[Rich Text lines]
    B --> G[Semantic identity / hit-region provider]
    G --> H[Stable item IDs + cell rectangles]
    F --> I[Existing DiagramCanvasWidget]
    H --> I
    I --> J[Viewer session]
    J --> K[Activation resolver]
    K --> L{Detail result}
    L -->|Child diagram| M[Push child navigation context]
    L -->|Structured detail| N[Inspector panel]
    L -->|No detail| O[Explain no drill-down is registered]
    M --> P[Breadcrumb / back stack]
```

Do not assume termaid can produce `G`. Prove the geometry strategy in Phase 1. The target model is the boundary; the source of hit regions remains an open technical decision until validated.

## 5. Proposed drill-down model

Keep drill-down data separate from Mermaid source. Mermaid describes visible topology; a BRAVE-owned detail provider resolves an activated semantic item to the next view or a detail panel.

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
- Stable diagram/context ID and item ID.
- Child diagram source or structured detail payload.
- Display title and optional summary.
- Whether activation opens a child diagram, inspector, or external BRAVE view.
- Parent reference for back navigation.
- Behaviour for unresolved items and invalid child sources.
- Data redaction rules for secrets and sensitive deployment configuration.

Do not infer configuration from a node label. Resolve details from an explicit provider or structured data source. Keep secrets out of diagram labels and inspector output.

## 6. Implementation TODOs

### Phase 0 — Baseline and API contract
- [ ] Read root, extension, SDK, and component-playground agent contracts before code changes.
- [ ] Record baseline test, lint, formatting, and build results on the migration branch.
- [ ] Inventory imports of `brave_tui.tui_canvas`, `lark`, and `networkx` across the repository.
- [ ] Confirm public SDK methods and all extension/demo call sites.
- [ ] Record termaid version, source commit, package metadata, license, and release status in the migration ADR.
- [ ] Pin termaid to an exact reviewed version. Do not depend on its moving `main` branch.
- [ ] Create a migration ADR that supersedes or updates ADR-0026/0027 where renderer responsibilities change.

### Phase 1 — Rendering quality improvements
- [x] Implement identifier-aware wrapping at punctuation, camelCase, and acronym boundaries in `CanvasText`.
- [x] Preserve combining marks and joined emoji as wrapping units.
- [x] Place wide glyphs by terminal-cell width in `CanvasGrid`.
- [x] Measure edge-label anchors and output extents with terminal-cell width.
- [x] Add focused tests for identifier wrapping, Unicode labels, control sanitization, and wide-glyph placement.
- [ ] Create representative Mermaid fixtures from current BRAVE tests: basic flow, branching, nested subgraphs, class/style directives, edge labels, sequence messages, ER, state, and long labels.
- [ ] Render the same fixtures through the current CanvasService and termaid `render()`.
- [ ] Compare node order, edge directions, edge labels, subgraph boundaries, shape support, visual density, and output dimensions. Record intentional differences.
- [ ] Add golden snapshots for existing BRAVE output before changing the renderer.
- [ ] Review upstream algorithms as reference material only. Do not install or import termaid.
- [ ] Define a BRAVE-owned styled-row representation only if current Rich `Text` roles cannot meet the rendering requirements.
- [ ] Build a style-key coverage report for `node`, `label`, `class:<name>`, `nodestyle:<id>`, `linkstyle:<index>`, edge, arrow, and subgraph runs.
- [ ] Determine whether any public termaid API provides node bounding boxes. Inspect supported public APIs; do not bind to private `Canvas` internals.
- [ ] Prove an exact node-ID-to-cell-rectangle strategy for ordinary, styled, multiline, wrapped, overlapping-label, and subgraph flowcharts.
- [ ] Test hit regions with wide characters, emoji, combining marks, tabs, and Rich style spans.
- [ ] Verify the same source renders with the expected plain text when all styled chunks on each row are joined.
- [ ] Improve BRAVE theme roles and style layering without adopting an upstream renderer API.
- [ ] Test themes, ASCII mode, arrow styles, gap, padding, label width, and all flow directions.
- [ ] Test width fitting: shrink gap/padding first, then wrap labels. Confirm no output or cell geometry exceeds the requested viewport where fitting is possible.
- [ ] Measure parse/render time and memory on small, medium, large, and dense diagrams. Include repeated renders to assess caching needs.
- [ ] Test termaid's unsupported-type and empty-render behaviour using `type_problem()`.
- [ ] Decide which types are render-only and which types support interactive item selection. Document the matrix.
- [ ] Evaluate termaid's optional Textual widget, but compare focus, key bindings, clicks, scrolling, resizing, and lifecycle against BRAVE's existing widget.
- [ ] Write a short decision record for hit-region ownership before deleting any BRAVE parser/layout module.

### Phase 2 — Adaptive layout and output quality
- [ ] Improve the existing BRAVE renderer behind the current SDK adapter boundary.
- [ ] Keep rendering in-process. Do not add an external renderer subprocess.
- [ ] Keep Rich `Text` as the renderer output and map semantic drawing roles to BRAVE theme roles.
- [ ] Preserve custom node/class/link styling where possible. Keep style mapping theme-independent.
- [ ] Implement adaptive fitting based on terminal cell width: reduce gap/padding, then wrap labels at word/identifier boundaries.
- [ ] Reuse the existing BRAVE detail-level zoom only when its semantics remain valid. Keep semantic zoom separate from terminal width fitting.
- [ ] Preserve ASCII rendering and add explicit arrow style only through a documented SDK/CLI option.
- [ ] Preserve actionable errors. Reject unsupported source types and unknown styled-document schema versions.
- [ ] Keep optional Rich/Textual imports lazy unless the relevant feature is used.
- [ ] Sanitize control characters and reject terminal escape sequences in rendered labels.
- [ ] Refactor the existing layout/drawing path only when tests prove a measurable improvement. Preserve stable node geometry.
- [ ] Retain only the semantic identity, hit-testing, navigation, and sequence-event logic BRAVE still owns.
- [ ] Remove obsolete parser/layout modules and dependencies after repository-wide usage checks.
- [ ] Update CLI help, extension docs, SDK reference, component playground, and affected ADRs in the same change.

### Phase 3 — Interaction and hierarchical drill-down
- [ ] Define a typed, extension-safe detail-provider contract. Keep BRAVE internals behind the SDK boundary.
- [ ] Define stable context IDs and semantic item IDs for details lookup.
- [ ] Add a navigation stack containing each diagram source, selected item, viewport offsets, and parent context.
- [ ] Make mouse activation, double-click, and Enter invoke the same activation resolver.
- [ ] Open a child diagram when the provider returns one.
- [ ] Show structured details when the provider returns a detail payload instead.
- [ ] Add breadcrumbs and back navigation. Restore parent selection and viewport on return.
- [ ] Define behaviour for items without registered details.
- [ ] Implement server → deployments → deployment configuration as the reference example.
- [ ] Support activation in inline diagrams, or document and test an explicit selection-only mode.
- [ ] Keep secret values out of diagram source, inspector text, logs, and error messages.

### Phase 4 — Broader Mermaid rendering coverage
- [ ] Add render-only support for additional Mermaid diagram families: block, git, gantt, pie, treemap, mindmap, timeline, kanban, quadrant, XY, journey, packet, and architecture where not already supported.
- [ ] Keep the renderable-type matrix separate from the interactive-type matrix.
- [ ] Define stable semantic selection per type before enabling interaction. Examples: sequence event, gantt task, kanban card, treemap cell, chart series, or timeline event.
- [ ] Add opt-in partial/streaming rendering for sources that are still arriving. Validate complete source before saving or executing it.
- [ ] Consider Markdown Mermaid-block extraction and stdin support as a later CLI enhancement, not a dependency of the renderer migration.
- [ ] Expose type-specific render options only where their meanings are clear. Avoid a single generic option that silently does nothing for some diagram types.

### Phase 5 — Regression, quality, and cleanup
- [ ] Add tests for every diagram type that BRAVE claims to render.
- [ ] Add tests for every diagram type that BRAVE claims to make interactive.
- [ ] Test node/item-region mapping after wrapping, resizing, zooming, and scrolling.
- [ ] Test mouse click, double-click, Enter, arrow keys, Tab, search, zoom, pan, and back navigation.
- [ ] Test nested drill-down at least three levels deep.
- [ ] Test missing providers, missing IDs, malformed child diagrams, unknown type, invalid options, and empty render results.
- [ ] Test restoration of parent selection and viewport.
- [ ] Test wide Unicode, emoji, combining marks, and control-character sanitization.
- [ ] Test large and dense diagrams for latency, memory, and readability.
- [ ] Run extension tests, SDK tests, Ruff lint/format, full pytest, extension validation, and the required build target.
- [ ] Audit dependency usage. Remove `lark` and/or `networkx` only when no remaining package path needs them.
- [ ] Update this file with completed items, decisions, ADR, and test links.

## 7. Acceptance criteria

- BRAVE retains its own parser, layout engine, renderer, and SDK contracts. No termaid dependency is added.
- Existing SDK entry points remain coherent and documented. Public API changes have an ADR and updated SDK reference.
- Existing diagrams retain documented behaviour or have explicit tested migration notes.
- Every interactive item maps to a stable semantic ID and exact terminal-cell bounds. No label-based guessing.
- Mouse and keyboard activation open the same detail path.
- Server → deployments → deployment configuration works as nested navigation.
- Back navigation restores parent context, selected item, and viewport.
- Width fitting and wrapping respect terminal cell width for Unicode text.
- Style roles map into BRAVE theme tokens without losing selection highlighting.
- Render-only and interactive type support are documented separately.
- Unsupported types and unknown API schemas fail clearly. No silent fallback to the legacy renderer.
- Tests cover integration, hit testing, navigation, drill-down, errors, and performance boundaries.

## 8. Handover notes

1. Continue with Phase 1. Improve the existing renderer in place. Do not add a termaid dependency or replace BRAVE's parser/layout engine.
2. Read root `AGENTS.md`, `extensions/brave_tui/AGENTS.md`, and `src/brave_tui_sdk/AGENTS.md` again before editing.
3. Preserve the SDK boundary. Extensions must not import `brave_tui` internals.
4. Reuse BRAVE's `DiagramCanvasWidget` unless termaid's Textual widget proves a better fit and preserves the selection, activation, viewport, and navigation contracts.
5. Do not mistake style chunks for geometry. Prove cell-bound mapping with tests.
6. termaid's 18 types are not 18 interactive graph types. Define render-only and interactive support separately.
7. Reimplement useful output ideas in BRAVE-owned code. Keep theme mapping, selection styling, and geometry in BRAVE.
8. Keep drill-down resolution separate from Mermaid labels and rendering.
9. Do not commit unless the user asks.

## 9. References

- Implementation principle: upstream is a source of ideas, not a runtime dependency.
- termaid upstream repository: https://github.com/fasouto/termaid
- termaid package metadata: https://github.com/fasouto/termaid/blob/main/pyproject.toml
- termaid Python public API: https://github.com/fasouto/termaid/blob/main/src/termaid/__init__.py
- termaid styled output schema and style roles: https://github.com/fasouto/termaid/blob/main/src/termaid/output/styled.py
- termaid Rich adapter: https://github.com/fasouto/termaid/blob/main/src/termaid/output/rich.py
- termaid terminal width and wrapping utilities: https://github.com/fasouto/termaid/blob/main/src/termaid/utils.py
- termaid changelog: https://github.com/fasouto/termaid/blob/main/CHANGELOG.md
- BRAVE ADR-0026: `docs/adr/adr-0026-expose-mermaid-canvas-as-tui-sdk-namespace.md`
- BRAVE ADR-0027: `docs/adr/adr-0027-add-interactive-mermaid-canvas-to-tui-sdk.md`
- BRAVE SDK canvas: `src/brave_tui_sdk/sdk_canvas.py`
- BRAVE canvas adapter: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_sdk_adapter.py`
- BRAVE canvas service: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_service.py`
- BRAVE viewer session: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_viewer_session.py`
- BRAVE viewer screen: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_viewer_screen.py`
- BRAVE interactive widget: `src/brave_tui_sdk/screen_components/diagram_canvas/diagram_canvas_widget.py`
