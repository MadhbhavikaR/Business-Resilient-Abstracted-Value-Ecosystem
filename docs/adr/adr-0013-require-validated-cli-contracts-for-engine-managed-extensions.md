---
title: "ADR-0013: Require validated CLI contracts for engine-managed extensions"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "extensions", "cli"]
supersedes: ""
superseded_by: ""
---

# ADR-0013: Require validated CLI contracts for engine-managed extensions

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE needs predictable command-surface behavior across extensions. Without a validated CLI metadata contract, command discovery and invocation guidance can drift between extensions. Current implementation already enforces:

- structured CLI contract models via Pydantic,
- non-empty invocation list with command/summary validation,
- engine startup validation requiring non-interactive extensions to declare `cli-first`,
- extension name consistency between runtime extension and CLI contract.

This should be captured as an accepted architecture decision.

## Decision

Adopt mandatory CLI contract validation for engine-managed extensions:

- every non-TUI extension must return a valid `CliExtensionContract`,
- `extension_name` must match the extension runtime name,
- default strategy for non-interactive extensions is `cli-first`,
- invocation metadata must contain at least one concrete command descriptor.

Interactive extensions (`tui`, `brave_tui`) remain strategy-exempt from the `cli-first` requirement.

## Consequences

### Positive

- **POS-001**: CLI discoverability and extension invocation metadata become uniform and tool-friendly.
- **POS-002**: Invalid or inconsistent contracts are rejected during startup rather than at runtime usage.
- **POS-003**: Default invocation policy reduces boilerplate for extension authors.

### Negative

- **NEG-001**: Extension authors must maintain an additional metadata contract.
- **NEG-002**: Strict startup checks can block execution when contract fields regress.
- **NEG-003**: Strategy exceptions for interactive extensions require ongoing explicit handling.

## Alternatives Considered

### Optional CLI metadata

- **ALT-001**: **Description**: Allow extensions to omit CLI contracts and rely on ad hoc docs.
- **ALT-002**: **Rejection Reason**: Rejected because tooling cannot rely on stable command metadata.

### String-only command declaration without schema validation

- **ALT-003**: **Description**: Accept plain strings for commands without typed model validation.
- **ALT-004**: **Rejection Reason**: Rejected because validation quality and compatibility guarantees weaken.

### Enforce `cli-first` for all extensions including TUI

- **ALT-005**: **Description**: Remove interactive-strategy exceptions and apply one strategy universally.
- **ALT-006**: **Rejection Reason**: Rejected because interactive shells have different runtime interaction semantics.

## Implementation Notes

- **IMP-001**: Keep engine-level CLI contract checks in [engine.py](../../src/brave/engine/engine.py).
- **IMP-002**: Preserve typed contract schema in [cli_extension_contract.py](../../src/brave_core_sdk/cli_extension_contract.py) and [cli_invocation.py](../../src/brave_core_sdk/cli_invocation.py).
- **IMP-003**: Maintain default contract policy in [extension.py](../../src/brave_core_sdk/extension.py).

## References

- **REF-001**: [core-extensions.md](../../docs/architecture/core-extensions.md)
- **REF-002**: [engine.py](../../src/brave/engine/engine.py)
- **REF-003**: [cli_extension_contract.py](../../src/brave_core_sdk/cli_extension_contract.py)
