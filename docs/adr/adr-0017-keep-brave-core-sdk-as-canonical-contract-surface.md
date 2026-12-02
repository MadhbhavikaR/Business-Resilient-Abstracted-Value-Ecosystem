---
title: "ADR-0017: Keep brave-core-sdk as canonical contract surface"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "sdk", "compatibility"]
supersedes: ""
superseded_by: ""
---

# ADR-0017: Keep brave-core-sdk as canonical contract surface

## Status

**Accepted**
## Context

BRAVE extension authors need a stable import surface independent of core runtime internals. Direct imports from internal `brave.core.*` modules increase coupling and make internal refactors harder. Current project structure establishes:

- public contracts are defined and exported by `brave_core_sdk`,
- core runtime code imports the public types from the SDK instead of re-exporting them from `brave.core.*`,
- extension guidance directs external packages to the SDK imports.

This boundary decision should be explicitly accepted.

## Decision

Treat `brave_core_sdk` as the canonical contract package for extension/public integration:

- public extension contracts are defined in `brave_core_sdk`,
- external extensions import those contracts from `brave_core_sdk`, not from `brave.core.*`,
- internal runtime modules can change without changing the public import path.

## Consequences

### Positive

- **POS-001**: Public API stability improves while allowing internal core refactoring.
- **POS-002**: Extension repositories target one documented contract package.
- **POS-003**: One public package gives extension authors a clear import path.

### Negative

- **NEG-001**: Extension authors must update imports when an internal module path changes; internal paths are not supported as a public API.
- **NEG-002**: Contract changes require synchronized updates across SDK docs and code.
- **NEG-003**: The SDK must be versioned and documented as the public contract for external extensions.

## Alternatives Considered

### Expose only internal core modules

- **ALT-001**: **Description**: Instruct extension authors to import directly from `brave.core`.
- **ALT-002**: **Rejection Reason**: Rejected because it couples extension code to runtime internals and hinders refactoring.

### Re-export SDK contracts from core runtime modules

- **ALT-003**: **Description**: Make public SDK classes available through matching `brave.core.*` modules.
- **ALT-004**: **Rejection Reason**: Rejected because it creates two import paths and ties public contracts to internal module layout.

### Duplicate contract definitions in core and SDK

- **ALT-005**: **Description**: Maintain independent parallel contract classes in both namespaces.
- **ALT-006**: **Rejection Reason**: Rejected because parallel contract ownership creates divergence risk and confusion.

## Implementation Notes

- **IMP-001**: Preserve canonical exports in [brave_core_sdk/__init__.py](../../src/brave_core_sdk/__init__.py).
- **IMP-002**: Import the canonical types from [brave_core_sdk](../../src/brave_core_sdk/). Do not add compatibility re-exports in `brave.core`.
- **IMP-003**: Maintain documentation guidance in [core-extensions.md](../../docs/architecture/core-extensions.md) and [brave-core-sdk-reference.md](../../docs/architecture/brave-core-sdk-reference.md).

## References

- **REF-001**: [brave-core-sdk-reference.md](../../docs/architecture/brave-core-sdk-reference.md)
- **REF-002**: [brave_core_sdk/__init__.py](../../src/brave_core_sdk/__init__.py)
- **REF-003**: [core-extensions.md](../../docs/architecture/core-extensions.md)
