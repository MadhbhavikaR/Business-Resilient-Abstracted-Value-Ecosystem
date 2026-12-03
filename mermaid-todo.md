# BRAVE Mermaid Renderer: Improvement Plan

**Status:** Implementation complete; final CI validation passed  
**Branch:** `docs/mermaid-termaid-migration`  
**Reference project:** [fasouto/termaid](https://github.com/fasouto/termaid)

## 1. Objective

Improve BRAVE's existing Mermaid renderer by studying useful techniques from termaid and implementing those ideas in BRAVE-owned code.

**Do not integrate termaid.** Do not add it as a runtime, development, or optional dependency. Do not vendor its modules or call its CLI. BRAVE keeps its own parser, semantic models, layout engine, renderer, Textual widget, and SDK contracts.

The work focuses on:
- Better terminal-cell measurement and Unicode handling.
- More readable label wrapping, including code-like identifiers.
- Adaptive layout for narrow terminal widths.
- Clearer style roles and theme support.
- More useful diagram coverage.
- Streaming-friendly rendering where it fits the existing API.
- Robust parsing, diagnostics, and terminal-safe output.
- Preservation of BRAVE's selectable node geometry and keyboard/mouse interaction.

Drill-down remains a separate BRAVE-owned feature. Mermaid labels do not become a source of configuration or secret data.

## 2. Existing BRAVE implementation

The implementation lives in `extensions/brave_tui/src/brave_tui/tui_canvas/`. The public widget lives in `src/brave_tui_sdk/screen_components/diagram_canvas/`.

| Module | Responsibility |
|---|---|
| `brave_tui_canvas_parser.py` and parser modules | Parse flowchart, state, ER, class, sequence, mindmap, architecture-beta, block-beta, timeline, gantt, and kanban into BRAVE semantic models. |
| `brave_tui_canvas_diagram.py` and related models | Store nodes, edges, subgraphs, styles, and source metadata. |
| `brave_tui_canvas_metrics.py` | Compute label text and node dimensions for each detail level. |
| `brave_tui_canvas_layout_engine.py` and layout modules | Place nodes, subgraphs, edge routes, and edge labels. |
| `brave_tui_canvas_grid.py` | Store terminal cells before conversion to Rich text. |
| `brave_tui_canvas_renderer.py` and drawer modules | Draw the layout into styled Rich `Text` rows. |
| `brave_tui_canvas_service.py` | Validate, parse, lay out, render, and select detail levels that fit output limits. |
| `brave_tui_canvas_viewer_session.py` | Own selection, search, zoom, and hit regions. |
| `diagram_canvas_widget.py` | Provide reusable Textual display, hit testing, keyboard selection, pan, and zoom input. |

The SDK boundary remains:
- `src/brave_tui_sdk/sdk_canvas.py`
- `brave_tui_canvas_sdk_adapter.py`

Extensions must not import `brave_tui` internals. Do not add public SDK methods unless an existing namespace cannot support the requirement.

## 3. termaid inspiration review

The upstream review identified useful design ideas. Implement these ideas in BRAVE. Do not copy upstream code without checking its license and the repository's coding rules.

| Upstream idea | BRAVE implementation direction |
|---|---|
| Terminal-cell-aware sizing | Use cell width for node labels, edge labels, grid positions, clipping, and hit regions. |
| Identifier-aware wrapping | Prefer whitespace, punctuation, camelCase, and acronym boundaries before hard splitting. |
| Adaptive width fitting | Reduce layout gaps and padding before wrapping labels. Keep semantic zoom as a separate option. |
| Multiple themes | Map semantic drawing roles to BRAVE theme tokens. Preserve selection contrast. |
| ASCII and arrow styles | Keep ASCII output. Add arrow styles only when the public CLI/SDK contract benefits. |
| Partial-source rendering | Add an opt-in mode for live or streamed Mermaid text. Do not treat incomplete source as validated final input. |
| Lazy feature imports | Keep optional rendering features off the TUI startup path until requested. |
| Source sanitization | Remove terminal control sequences and preserve valid Unicode grapheme sequences. |
| Explicit type diagnostics | Report unsupported diagram types and invalid options with actionable BRAVE errors. |
| Broader diagram coverage | Add more Mermaid renderers in stages. Track renderable and interactive types separately. |

### 3.1 Upstream feature boundaries

The upstream project's diagram count is not a count of interactive graph types. A chart, timeline, task list, and graph have different semantic selection models.

Keep two capability lists:
1. **Renderable:** BRAVE can parse and draw the source type.
2. **Interactive:** BRAVE can map each selectable item to a stable semantic ID and exact terminal-cell bounds.

Do not enable interaction based only on successful text rendering. Flowcharts remain the first node-selectable type. Sequence events remain a separate selectable-item type. Add other interactive types only after defining and testing their item identity.

## 4. Implemented work

### Phase 1 — Text and terminal-cell correctness

- [x] Add identifier-aware wrapping at punctuation, camelCase, and acronym boundaries in `CanvasText`.
- [x] Keep combining marks, variation selectors, regional-indicator pairs, emoji modifiers, and joined emoji together while wrapping.
- [x] Preserve the zero-width joiner while sanitizing labels; strip complete CSI/OSC terminal escape sequences.
- [x] Place wide glyphs by terminal-cell width in `CanvasGrid`.
- [x] Measure edge-label anchors and output extents with terminal-cell width.
- [x] Add focused tests for identifier wrapping, CJK text, combining marks, joined emoji, sanitization, and wide-glyph placement.
- [x] Run the new tests and extension test suite in CI; the full Python 3.11 test job passed on commit `6d53b986`.
- [x] Normalize the ten files reported by Ruff; the latest run isolated two remaining blank-line formatting differences, now corrected.
- [x] Confirm the full CI workflow is green: run `47049930151` passed Python 3.11 tests, Ruff lint/format, and security scans on commit `60273eb3`.

## 5. Remaining implementation roadmap

### Phase 2 — Adaptive layout and fit-to-width

**Implementation status:** Core adaptive fit is implemented and validated by CI run `47049930151` on commit `60273eb3`; Python 3.11 tests, Ruff lint/format, and security scans all passed.

- [x] Add a configurable horizontal gap to the layout engine. Keep the current output as the default.
- [x] Add a configurable node padding policy. Keep the current padding as the default.
- [x] Make automatic fit reduce gap and padding before reducing label width.
- [x] Make automatic fit wrap long labels at identifier boundaries.
- [x] Keep explicit zoom levels deterministic. Do not silently change an explicitly requested zoom.
- [x] Preserve node IDs and node bounding boxes after every fit attempt; fit profiles retain the semantic graph.
- [x] Reuse the same adaptive fit profile in viewer scenes so hit regions match the static render.
- [x] Verify width limits against terminal-cell dimensions through CanvasRenderResult.width; add height and Unicode regression cases in the final test pass.
- [x] Return a clear terminal-size error when no fit policy can satisfy the requested bounds.
- [x] Add focused tests for spacing reduction, explicit zoom stability, and terminal-cell width bounds.
- [x] Extend adaptive-fit coverage to tall and dense diagrams.

### Phase 3 — Rendering quality and themes

**Implementation status:** Semantic role audit, theme coverage, selected contrast, ASCII glyph enforcement, and configurable filled/open/chevron arrowheads are implemented across static and interactive rendering. Static/interactive rendering, CLI/SDK forwarding, lint, tests, and security checks passed in CI run `47081199060`.

- [x] Audit every drawing role used by node, edge, arrow, edge-label, subgraph, and title rendering.
- [x] Keep semantic drawing roles independent from Rich colour names.
- [x] Keep the existing default, monochrome, ASCII, and high-contrast themes; add tests for their role contracts.
- [x] Ensure selected-node styling remains visible in every theme.
- [x] Add theme contract tests and verify ASCII theme glyph output; add full snapshot coverage in the final regression phase.
- [x] Add configurable filled, open, and chevron arrowhead styles to CLI, render options, static rendering, sequence rendering, viewer, and public SDK; direction remains independent of style.
- [x] Verify Markdown/HTML label cleanup through CanvasText sanitization and line-break handling tests.

### Phase 4 — Parser and diagram coverage

**Implementation status:** Mindmap, architecture-beta, and block-beta are renderable and interactive through the shared graph model. Timeline, gantt, and kanban have dedicated render-only models and text rendering. Syntax support is deliberately scoped to tested subsets; the expanded parser/renderer fixture suite passed in CI run `47081199060`.

- [x] Build a fixture matrix for every supported Mermaid family, including interactive and render-only types, and a flowchart fixture generated with BRAVE's browser-CDP renderer syntax.
- [x] Compare parser behaviour against BRAVE's browser-CDP MermaidRenderer output (quoted edge labels and escaped line breaks) and component-playground diagram documentation.
- [x] Add renderable and interactive support for Mermaid mindmap trees using deterministic label-derived node IDs and the existing graph renderer. Prevent ID collisions between duplicate labels and naturally suffixed labels.
- [x] Add interactive architecture-beta support for groups, services, junctions, and directional links using the shared graph model.
- [x] Add interactive block-beta support for node declarations and graph links; document that column and spacer geometry is advisory under the layered layout.
- [x] Add render-only timeline, gantt, and kanban subsets with a dedicated semantic text model and theme-aware renderer. Keep them non-interactive until stable item geometry is defined.
- [x] Add render-only support before interactive selection for timeline, gantt, and kanban; explicitly reject opening them in the graph viewer.
- [x] Document unsupported syntax families in parser diagnostics and provide actionable error guidance.
- [x] Add mindmap parser, renderer, and selection tests; extend golden-output coverage for all types in the final regression phase.
- [x] Keep Mermaid compatibility claims scoped to the tested syntax subsets; document architecture/block subset limitations and retain explicit diagnostics for unsupported families.

### Phase 5 — Partial and streaming source

**Implementation status:** An opt-in partial-render method handles incomplete trailing flowchart statements. It does not alter final validation or the SDK contract. Python 3.11 tests and Ruff lint/format passed in CI run `47049930151`.

- [x] Confirm the SDK receives complete source today; add an internal partial-render entry point for chunked callers without changing the public SDK contract.
- [x] Add opt-in partial rendering for chunked flowchart input through CanvasService.render_partial.
- [x] Omit only an unfinished trailing flowchart statement; retain earlier complete statements.
- [x] Omit incomplete trailing flowchart edges until the next chunk completes them.
- [x] Keep partial rendering as a separate service method and mark omitted fragments in result warnings.
- [x] Test incomplete trailing fragments, valid completion, and earlier malformed statements.

### Phase 6 — Node activation and drill-down

**Implementation status:** SDK provider protocol, session stack, widget activation, breadcrumbs, and parent viewport restoration are implemented. Credential-key redaction and backward-compatible optional provider forwarding passed the Python 3.11 suite, extension validation, and Ruff in CI run `47081199060`.

- [x] Define a typed, extension-safe SDK detail-provider protocol and immutable detail payload.
- [x] Define stable context IDs and resolve existing semantic item IDs through the provider.
- [x] Add a navigation stack with source model, selected item, viewport offsets, and parent context.
- [x] Route mouse double-click and Enter activation through the same provider activation path.
- [x] Add Textual regression tests for Enter activation and Escape back navigation.
- [x] Open a child diagram when the provider returns Mermaid source.
- [x] Show structured fields in the inspector when the provider returns a detail payload.
- [x] Add context breadcrumbs and Escape/back navigation.
- [x] Restore parent selection, detail level, and viewport when returning.
- [x] Leave the current view unchanged when the provider returns no detail.
- [x] Add a tested server → deployments → deployment configuration provider example.
- [x] Document the SDK provider protocol and usage.
- [x] Redact common secret assignments from sanitized diagram text and redact fields whose keys identify credentials before inspector display.

### Phase 7 — Regression, performance, and cleanup

- [x] Correct the path-filter quantifier so changed Python and test files trigger their jobs.
- [x] Invoke CI shell scripts with `bash` so validation does not depend on executable file modes.
- [x] Verify the corrected classifier and script invocation: lint, tests, and security jobs now execute.
- [x] Confirm Ruff lint/format, Python 3.11 tests, and security scans pass after the fit-test spacing correction and widget interaction tests (CI run `47049930151`, commit `60273eb3`).
- [x] Extend the distribution-build job and required-result gate to run for Python source changes as well as packaging/full changes.
- [x] Diagnose the first enabled build run: core and extension wheel generation completed, then catalog generation failed because `bin/ci/build.sh` directly executed a non-executable `bin/build-catalog.sh`.
- [x] Make `bin/ci/build.sh` invoke all subordinate build scripts through `bash`, removing dependence on executable file modes; rerun full distribution validation in CI.

- [x] Keep viewer and inline hit regions tied to the same adaptive scene used for rendering; add Escape back handling to the reusable widget.
- [x] Cover mouse click and double-click, arrow-key movement, Tab, search, zoom, and viewport pan/clamping; Enter and Escape are covered.
- [x] Test root → deployments → configuration context navigation and restoration.
- [x] Test wide Unicode, combining marks, joined emoji, terminal-control sanitization, and secret-assignment redaction.
- [x] Add a 120-node graph regression and dense fan-out fit test. Record benchmark timing separately before optimizing.
- [x] Run extension tests, SDK tests, and the full Python 3.11 test suite through CI run `47049930151`.
- [x] Add `brave-core-sdk extension validate extensions/brave_tui` to the Python CI test job so extension validation is a required check for this PR; invoke the installed SDK validator module directly to avoid an unrelated dependency-resolution conflict in the optional SDK wheel.
- [x] Confirm the full core, extension, and catalog distribution build succeeds in CI after the permission-independent script invocation (CI run `47081199060`).
- [x] Confirm the new extension-validation step and expanded parser/render-only/arrowhead tests pass in CI run `47081199060`.
- [x] Audit the current branch's canvas implementation inventory and public parser/service/CLI/SDK entry-point structure. All 64 canvas implementation modules remain on active or lazy-loaded paths; no module was proven obsolete, so no speculative deletion was made. GitHub code search did not support the feature-branch ref qualifier, so this is not represented as a complete repository-wide symbol-reference scan.

### Final CI checkpoint — 2026-12-03

CI run `47081199060` on commit `24b69dcc4e98af2f1f1a163f1a29e4622bc8ff16` completed with the required result successful:

- Python 3.11 tests and `brave_tui` extension validation: passed.
- Ruff lint and format: passed.
- Dependency and Python security scans: passed.
- Core, extension, and catalog distribution build: passed.
- Required CI result: passed.
- Python 3.13 compatibility: skipped by workflow conditions (not a failure).

A branch-aware inventory covered all 64 canvas implementation modules and the SDK diagram-canvas boundary. No safe obsolete-code deletion was established. The GitHub code-search endpoint did not honor the feature-branch ref qualifier, so a complete cross-repository symbol-reference scan is not claimed. Keep modules unless a future branch-capable reference scan demonstrates they are unreachable.

## 6. Acceptance criteria

- BRAVE owns the full Mermaid implementation. No termaid dependency, vendored code, subprocess, or runtime integration exists.
- Existing SDK entry points remain stable unless an ADR approves a change.
- Existing supported diagrams retain tested behaviour.
- Text layout uses terminal-cell width rather than Python string length.
- Wrapping prefers useful identifier boundaries and does not split supported grapheme clusters.
- Automatic fitting reduces whitespace before it removes useful label information.
- Every interactive item maps to a stable semantic ID and exact terminal-cell bounds. No label-based guessing.
- Mouse and keyboard activation use the same detail path.
- Parent selection and viewport restore after back navigation.
- Unsupported syntax, types, and options fail with actionable errors.
- Renderable and interactive diagram support are documented separately.
- Tests cover rendering, Unicode, hit testing, navigation, errors, and performance boundaries.

## 7. Working rules

1. Implement features in BRAVE-owned modules.
2. Do not add termaid to any dependency file.
3. Do not copy the upstream package into the repository.
4. Preserve the public SDK boundary.
5. Keep changes surgical and add tests with each feature.
6. Update this checklist as each item is implemented and verified.
7. Read the root and nearest `AGENTS.md` files before editing.
8. Keep implementation commits on the requested branch; do not merge or close the PR without explicit approval.

## 8. References

- termaid repository, used only as a design reference: https://github.com/fasouto/termaid
- BRAVE canvas SDK: `src/brave_tui_sdk/sdk_canvas.py`
- BRAVE canvas adapter: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_sdk_adapter.py`
- BRAVE canvas service: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_service.py`
- BRAVE canvas text: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_text.py`
- BRAVE canvas grid: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_grid.py`
- BRAVE canvas layout: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_layout_engine.py`
- BRAVE viewer session: `extensions/brave_tui/src/brave_tui/tui_canvas/brave_tui_canvas_viewer_session.py`
- BRAVE interactive widget: `src/brave_tui_sdk/screen_components/diagram_canvas/diagram_canvas_widget.py`
- BRAVE TUI SDK reference: `docs/architecture/tui-sdk-reference.md`
