---
title: "ADR-0010: Use fail-fast declarative workflow dispatch with shared context"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "workflow", "dsl"]
supersedes: ""
superseded_by: ""
---

# ADR-0010: Use fail-fast declarative workflow dispatch with shared context

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE needs a lightweight framework-level workflow runner that coordinates extension-defined actions while keeping domain logic outside core orchestration. Current workflow DSL engine behavior is:

- requires non-empty `steps`,
- skips malformed/blank steps safely,
- resolves handlers by action name,
- fails fast on unsupported actions,
- executes handlers against a shared mutable context returned to caller.

This contract should be explicitly accepted to guide extension workflow authoring.

## Decision

Adopt a declarative step-dispatch execution model where:

- workflow orchestration remains generic and synchronous in core,
- action semantics are provided externally via handler mapping,
- unknown declared actions are treated as hard errors,
- state is carried through one shared context dictionary.

## Consequences

### Positive

- **POS-001**: Clear boundary between framework orchestration and extension/domain behavior.
- **POS-002**: Simple action-handler contract is easy to test and reason about.
- **POS-003**: Fail-fast unknown-action behavior prevents silent workflow drift.

### Negative

- **NEG-001**: Shared mutable context requires disciplined key conventions across handlers.
- **NEG-002**: Synchronous execution limits direct support for long-running async workflows.
- **NEG-003**: Minimal schema enforcement means workflow authoring errors can surface only at run time.

## Alternatives Considered

### Hardcode workflow actions in core

- **ALT-001**: **Description**: Implement all known actions directly in framework engine internals.
- **ALT-002**: **Rejection Reason**: Rejected because it tightly couples core runtime to domain-specific behavior.

### Ignore unknown actions

- **ALT-003**: **Description**: Treat unknown actions as no-op to keep workflows resilient.
- **ALT-004**: **Rejection Reason**: Rejected because silent no-op behavior hides authoring errors and can invalidate outcomes.

### Typed immutable context objects

- **ALT-005**: **Description**: Use strict typed immutable state snapshots per step.
- **ALT-006**: **Rejection Reason**: Rejected for now because the current lightweight engine optimizes for simplicity and low overhead.

## Implementation Notes

- **IMP-001**: Keep orchestration behavior in [workflow_dsl_engine.py](../../src/brave/core/workflow/workflow_dsl_engine.py).
- **IMP-002**: Preserve unsupported-action `ValueError` behavior for deterministic failure signaling.
- **IMP-003**: Keep extension-specific action logic outside core engine via injected handler maps.

## References

- **REF-001**: [core-workflow.md](../../docs/architecture/core-workflow.md)
- **REF-002**: [workflow_dsl_engine.py](../../src/brave/core/workflow/workflow_dsl_engine.py)
- **REF-003**: [engine.md](../../docs/architecture/engine.md)
