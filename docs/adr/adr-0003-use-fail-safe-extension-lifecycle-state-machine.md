---
title: "ADR-0003: Use fail-safe extension lifecycle state machine"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "extensions", "lifecycle"]
supersedes: ""
superseded_by: ""
---

# ADR-0003: Use fail-safe extension lifecycle state machine

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE extensions execute initialization, activation, and shutdown hooks. Without explicit lifecycle guards, extensions can enter invalid states or become difficult to recover after hook failures. The current lifecycle implementation defines finite states and transition checks, with a key safety behavior: when a hook raises, state does not advance.

This behavior is foundational for predictable orchestration and should be documented as an accepted architecture decision.

## Decision

Adopt a strict extension lifecycle state machine with validated transitions:

- `loaded -> initialized -> active -> stopped`,
- unknown extensions raise explicit not-found errors,
- invalid transitions raise explicit value errors,
- transition target is pre-validated, but state update occurs only after successful hook execution.

This ensures retryability and prevents false-success states after partially failed lifecycle operations.

## Consequences

### Positive

- **POS-001**: Lifecycle behavior is deterministic and testable across extension boundaries.
- **POS-002**: Failed hooks do not corrupt extension state, enabling safe retries.
- **POS-003**: Explicit transition validation improves debugging and operator confidence.

### Negative

- **NEG-001**: Extensions with non-idempotent hooks require careful implementation to support retries.
- **NEG-002**: Strict transitions can expose integration bugs earlier, increasing initial onboarding friction.
- **NEG-003**: Additional lifecycle checks add small orchestration overhead.

## Alternatives Considered

### Implicit lifecycle without state tracking

- **ALT-001**: **Description**: Invoke hooks directly and infer current state from side effects.
- **ALT-002**: **Rejection Reason**: Rejected because implicit state is error-prone and difficult to recover or audit.

### Update state before hook execution

- **ALT-003**: **Description**: Optimistically move state first, then run hook.
- **ALT-004**: **Rejection Reason**: Rejected because hook failures would leave stale/incorrect lifecycle state.

### Allow arbitrary state jumps

- **ALT-005**: **Description**: Permit direct transitions (for example `loaded -> active`) for convenience.
- **ALT-006**: **Rejection Reason**: Rejected because it weakens contract guarantees and hides missing initialization steps.

## Implementation Notes

- **IMP-001**: Keep transition matrix and guarded state checks in [lifecycle.py](../../src/brave/core/extensions/lifecycle.py).
- **IMP-002**: Preserve hook-order semantics: validate transition, run hook, then commit state.
- **IMP-003**: Maintain explicit error classes and messages to keep operational failure diagnosis clear.

## References

- **REF-001**: [core-extensions.md](../../docs/architecture/core-extensions.md)
- **REF-002**: [lifecycle.py](../../src/brave/core/extensions/lifecycle.py)
- **REF-003**: [contract.py](../../src/brave/core/extensions/contract.py)
