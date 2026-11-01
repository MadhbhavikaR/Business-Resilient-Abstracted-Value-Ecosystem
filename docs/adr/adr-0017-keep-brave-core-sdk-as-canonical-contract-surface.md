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

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE extension authors need a stable import surface independent of core runtime internals. Direct imports from internal `brave.core.*` modules increase coupling and make internal refactors harder. Current project structure establishes:

- canonical public contracts in `brave_core_sdk`,
- compatibility re-export shims from selected `brave.core.*` modules,
- architecture docs instructing external extension repositories to import from SDK package.

This boundary decision should be explicitly accepted.

## Decision

Treat `brave_core_sdk` as the canonical contract package for extension/public integration:

- public contract evolution occurs first in SDK package modules,
- core runtime may re-export select symbols for compatibility,
- new external extension guidance must prefer SDK imports over internal core paths.

Compatibility exports are transitional stability aids, not a license to couple to internal runtime implementation modules.

## Consequences

### Positive

- **POS-001**: Public API stability improves while allowing internal core refactoring.
- **POS-002**: Extension repositories target one documented contract package.
- **POS-003**: Compatibility shims support gradual migration from legacy import paths.

### Negative

- **NEG-001**: Dual surfaces (SDK canonical + core compatibility exports) require discipline to avoid drift.
- **NEG-002**: Contract changes may require synchronized updates across SDK docs and compatibility wrappers.
- **NEG-003**: Long-lived compatibility shims can delay full migration if not periodically reviewed.

## Alternatives Considered

### Expose only internal core modules

- **ALT-001**: **Description**: Instruct extension authors to import directly from `brave.core`.
- **ALT-002**: **Rejection Reason**: Rejected because it couples extension code to runtime internals and hinders refactoring.

### Remove compatibility re-exports immediately

- **ALT-003**: **Description**: Force all consumers to switch to SDK imports in one breaking change.
- **ALT-004**: **Rejection Reason**: Rejected because compatibility shims reduce migration risk for existing integrations.

### Duplicate contract definitions in core and SDK

- **ALT-005**: **Description**: Maintain independent parallel contract classes in both namespaces.
- **ALT-006**: **Rejection Reason**: Rejected because parallel contract ownership creates divergence risk and confusion.

## Implementation Notes

- **IMP-001**: Preserve canonical exports in [brave_core_sdk/__init__.py](../../src/brave_core_sdk/__init__.py).
- **IMP-002**: Keep compatibility wrappers in [core/extensions/contract.py](../../src/brave/core/extensions/contract.py), [core/extensions/cli_contract.py](../../src/brave/core/extensions/cli_contract.py), and [core/bus/output.py](../../src/brave/core/bus/output.py).
- **IMP-003**: Maintain documentation guidance in [core-extensions.md](../../docs/architecture/core-extensions.md) and [brave-core-sdk-reference.md](../../docs/architecture/brave-core-sdk-reference.md).

## References

- **REF-001**: [brave-core-sdk-reference.md](../../docs/architecture/brave-core-sdk-reference.md)
- **REF-002**: [brave_core_sdk/__init__.py](../../src/brave_core_sdk/__init__.py)
- **REF-003**: [core-extensions.md](../../docs/architecture/core-extensions.md)
