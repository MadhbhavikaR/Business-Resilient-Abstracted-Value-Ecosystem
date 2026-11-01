---
title: "ADR-0014: Enforce manifest entrypoint and source-layout validation"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "extensions", "loading"]
supersedes: ""
superseded_by: ""
---

# ADR-0014: Enforce manifest entrypoint and source-layout validation

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

Extension loading is a high-risk boundary: malformed entrypoints, invalid return types, or ambiguous source paths can cause runtime failures that are difficult to diagnose later. BRAVE loader behavior currently validates:

- entrypoint string shape (`module:attribute`),
- importability of extension source rooted at manifest location with required `src/` layout,
- callable entry target producing an `ExtensionContract`,
- loaded contract name equality with manifest name.

These constraints are accepted architecture decisions for extension safety and determinism.

## Decision

Adopt strict extension-loading validation rules:

- manifest entrypoint must be explicit and callable,
- extension source must satisfy expected filesystem layout (`src/` presence when source path exists),
- loaded instance must implement `ExtensionContract`,
- runtime contract `name` must exactly match manifest `name`.

Any violation must fail loading with explicit extension-load errors.

## Consequences

### Positive

- **POS-001**: Loader rejects malformed or mismatched extensions early with precise error semantics.
- **POS-002**: Name matching prevents accidental runtime identity drift across manifest and code.
- **POS-003**: Source-layout requirements improve portability and consistency across extension repositories.

### Negative

- **NEG-001**: Extension authors must align repository layout and entrypoint declarations strictly.
- **NEG-002**: Dynamic/implicit loading patterns are intentionally constrained.
- **NEG-003**: Import-path heuristics can require manual adjustment for unconventional package structures.

## Alternatives Considered

### Best-effort loading with warnings

- **ALT-001**: **Description**: Attempt to load even when some validation checks fail, while warning.
- **ALT-002**: **Rejection Reason**: Rejected because partial validation produces unpredictable runtime behavior.

### Accept non-contract return types

- **ALT-003**: **Description**: Allow generic objects and inspect methods dynamically.
- **ALT-004**: **Rejection Reason**: Rejected because explicit contract typing is required for stable lifecycle and engine behavior.

### Ignore manifest/contract name mismatch

- **ALT-005**: **Description**: Trust runtime instance identity and ignore manifest name differences.
- **ALT-006**: **Rejection Reason**: Rejected because registry, config namespacing, and dependency resolution depend on manifest identity.

## Implementation Notes

- **IMP-001**: Maintain strict loader checks in [loader.py](../../src/brave/core/extensions/loader.py).
- **IMP-002**: Preserve extension-load failure signaling through [ExtensionLoadError](../../src/brave/core/exceptions/extension_load_error.py).
- **IMP-003**: Keep manifest identity constraints consistent with [manifest.py](../../src/brave/core/extensions/manifest.py).

## References

- **REF-001**: [core-extensions.md](../../docs/architecture/core-extensions.md)
- **REF-002**: [loader.py](../../src/brave/core/extensions/loader.py)
- **REF-003**: [engine.py](../../src/brave/engine/engine.py)
