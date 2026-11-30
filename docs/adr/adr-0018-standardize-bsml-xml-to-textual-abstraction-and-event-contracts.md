---
title: "ADR-0018: Standardize BSML XML-to-Textual abstraction and event contracts"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "tui", "bsml", "events"]
supersedes: ""
superseded_by: ""
---

# ADR-0018: Standardize BSML XML-to-Textual abstraction and event contracts

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE TUI uses BSML (an HTML/XML-inspired markup) as a declarative UI contract while rendering through Textual widgets at runtime. Without a stable mapping layer, extension UI behavior and event handling become inconsistent across controls and releases.

The current framework already provides a parser + registry + app adapter that:

- parses BSML into validated node trees,
- maps nodes to Textual widget factories,
- emits normalized `UIEvent` contracts,
- supports both canonical and DOM-style event attribute forms.

This relationship and its supported component/event surface must be documented as an accepted architectural decision.

## Decision

Adopt and enforce a stable BSML-to-Textual abstraction contract:

- BSML remains the declarative authoring format for extension UI structure.
- Textual remains the rendering/runtime event engine.
- `brave_tui_sdk` is the boundary translating markup attributes to runtime events.
- Event attributes support canonical kebab-case keys and DOM-style aliases.

## Consequences

### Positive

- **POS-001**: Extension UI definitions stay declarative and framework-portable.
- **POS-002**: Runtime behavior is normalized via a single `UIEvent` abstraction.
- **POS-003**: DOM-style aliases reduce migration friction for web-oriented authors.

### Negative

- **NEG-001**: Event semantics are constrained by Textual runtime capabilities.
- **NEG-002**: Alias normalization increases parser/adapter maintenance surface.
- **NEG-003**: Some browser-specific behaviors require framework-defined approximations.

## Alternatives Considered

### Expose raw Textual widget code only

- **ALT-001**: **Description**: Remove BSML and force extension authors to compose Textual widgets directly in Python.
- **ALT-002**: **Rejection Reason**: Rejected because it weakens declarative contracts and increases extension boilerplate/coupling.

### Keep BSML but no normalized event contract

- **ALT-003**: **Description**: Allow arbitrary per-component event wiring without standardized names/payloads.
- **ALT-004**: **Rejection Reason**: Rejected because cross-component consistency and SDK portability degrade.

### Support only one event attribute form

- **ALT-005**: **Description**: Accept only kebab-case event keys (`on-change`, `on-click`).
- **ALT-006**: **Rejection Reason**: Rejected because HTML-style DOM event attributes are the primary authoring form for BSML.

## Implementation Notes

- **IMP-001**: Attribute validation for supported HTML-style events is implemented in [markup_parser.py](../../src/brave_tui_sdk/parser/markup_parser.py).
- **IMP-002**: Runtime event binding/dispatch is implemented in [brave_app.py](../../src/brave_tui_sdk/app/brave_app.py).
- **IMP-003**: Supported component registry is implemented in [builtin_components.py](../../src/brave_tui_sdk/app/builtin_components.py).

### Supported Components

Component source-of-truth is the registry in `brave_tui_sdk.app.builtin_components`.

- **CMP-001**: Layout/text: `div`, `p`, `h1`..`h6`, `label`, `button`
- **CMP-002**: Inputs/selectors: `input`, `textarea`, `checkbox`, `switch`, `dropdown`, `dropdown-option`, `radio-group`, `radio`
- **CMP-003**: Pickers: `date-picker`, `time-picker`, `calendar-picker`
- **CMP-004**: Data widgets: `table`, `column`, `row`, `cell`, `data-grid`
- **CMP-005**: Navigation/overlay: `tabs`, `tab`, `ul`, `ol`, `menu`, `li`, `tree-view`, `tree-item`, `accordion`, `accordion-item`, `dialog`, `modal`, `command-palette`, `command-option`
- **CMP-006**: Feedback/visualization: `progress`, `spinner`, `badge`, `status`, `alert`, `log-viewer`, `line`, `sparkline`, `toast`, `notification`

## Supported Events

HTML-style DOM event attributes are supported:

- **EVT-001**: `onfocus`
- **EVT-002**: `onclick`
- **EVT-003**: `ondblclick`
- **EVT-004**: `oninput`
- **EVT-005**: `onchange`
- **EVT-006**: `onkeydown`
- **EVT-007**: `onkeyup`
- **EVT-008**: `onsubmit`
- **EVT-009**: `onmouseover`
- **EVT-010**: `onmouseout`
- **EVT-011**: `onmouseenter`
- **EVT-012**: `onmouseleave`
- **EVT-013**: `onload`
- **EVT-014**: `onscroll`
- **EVT-015**: table-specialized `on-row-select`, `on-sort`
- **EVT-016**: form-specialized `onreset`, `oninvalid`

Tooltip linkage contract:

- **EVT-017**: when present, `tooltip`/`title`/`help` is attached to pointer/focus/load event payloads.

## References

- **REF-001**: [tui-sdk-reference.md](../architecture/tui-sdk-reference.md)
- **REF-002**: [tui.md](../architecture/tui.md)
- **REF-003**: [extension-authoring-rules.md](../architecture/extension-authoring-rules.md)
