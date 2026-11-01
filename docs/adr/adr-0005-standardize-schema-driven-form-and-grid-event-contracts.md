---
title: "ADR-0005: Standardize schema-driven form and grid event contracts"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "tui", "forms", "events"]
supersedes: ""
superseded_by: ""
---

# ADR-0005: Standardize schema-driven form and grid event contracts

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE TUI extension workflows depend on consistent interaction contracts for form validation and tabular data editing. Ad hoc event payloads and inconsistent validation behavior would increase extension complexity and reduce interoperability across runtime components.

The current implementation already provides:

- strict markup/event validation rules,
- automatic per-control feedback and required/constraint checks,
- structured `oninvalid` and `onsubmit` payloads,
- an editable grid subsystem with commit/cancel lifecycle, typed normalization, and dirty tracking.

These patterns should be recorded as accepted architectural decisions for future extensions.

## Decision

Adopt standardized runtime contracts for form and grid interactions:

- forms emit JSON payloads with deterministic keys and structured invalid feedback,
- field-level feedback uses constrained severities (`error`, `warning`, `suggestion`),
- editable data-grid commits emit stable row/column identity and normalized values,
- invalid edits remain non-committed while preserving current editor context.

This decision prioritizes predictable extension integration over loosely structured UI interactions.

## Consequences

### Positive

- **POS-001**: Extensions receive uniform event shapes, reducing per-extension glue code.
- **POS-002**: Built-in validation and feedback improve UX consistency and lower defect rates.
- **POS-003**: Stable row/column identity + dirty tracking enables deterministic downstream persistence workflows.

### Negative

- **NEG-001**: Extension authors must conform to stricter schema/event conventions.
- **NEG-002**: Runtime contract evolution requires compatibility management across SDK and host runtime.
- **NEG-003**: Typed normalization and validation paths increase implementation surface area to maintain.

## Alternatives Considered

### Leave validation entirely to extension code

- **ALT-001**: **Description**: Runtime renders controls only; all validation and feedback are extension-implemented.
- **ALT-002**: **Rejection Reason**: Rejected because it duplicates logic, fragments UX, and increases extension complexity.

### Emit unstructured/raw event payloads

- **ALT-003**: **Description**: Emit free-form strings per control without standardized JSON contracts.
- **ALT-004**: **Rejection Reason**: Rejected because downstream handlers become brittle and difficult to evolve safely.

### Reuse raw DataTable editing behavior directly

- **ALT-005**: **Description**: Avoid wrapper subsystem and expose Textual edit behavior as-is.
- **ALT-006**: **Rejection Reason**: Rejected because commit/cancel semantics, typed validation, and dirty-state tracking would be inconsistent across extensions.

## Implementation Notes

- **IMP-001**: Preserve markup/event validation logic in [brave_app.py](../../src/brave_tui_sdk/app/brave_app.py) and [markup_parser.py](../../src/brave_tui_sdk/parser/markup_parser.py).
- **IMP-002**: Maintain editable grid contract behavior in [editable_grid_widget.py](../../src/brave_tui_sdk/app/editable_grid_widget.py).
- **IMP-003**: Keep read-only and sortable table event stability in [table_widget.py](../../src/brave_tui_sdk/app/table_widget.py).

## References

- **REF-001**: [tui-sdk-reference.md](../../docs/architecture/tui-sdk-reference.md)
- **REF-002**: [brave_app.py](../../src/brave_tui_sdk/app/brave_app.py)
- **REF-003**: [editable_grid_widget.py](../../src/brave_tui_sdk/app/editable_grid_widget.py)
