---
title: "ADR-0011: Enforce dependency-ordered engine startup with rollback"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "engine", "reliability"]
supersedes: ""
superseded_by: ""
---

# ADR-0011: Enforce dependency-ordered engine startup with rollback

## Status

**Accepted**
## Context

Engine startup coordinates extension loading, lifecycle transitions, capability checks, and service registration. Partial startup failures can leave stale services or half-initialized extensions if not handled consistently. Current engine behavior includes:

- dependency-ordered startup with cycle detection,
- pre-activation required-capability checks,
- rollback path removing newly added services and stopping partially started extensions.

This reliability behavior is accepted as an architectural decision.

## Decision

Standardize engine startup as:

- load/initialize/activate in dependency order only,
- check that every manifest dependency exists before loading any extension,
- check each extension's required capabilities and CLI contract before activating that extension,
- on startup failure, roll back newly registered services and stop started extensions in reverse order,
- keep stop path reverse-ordered for active extensions.

## Consequences

### Positive

- **POS-001**: A failed start removes services created during that attempt and stops extensions that reached the initialized or active state.
- **POS-002**: Dependency ordering and cycle detection prevent nondeterministic activation behavior.
- **POS-003**: Reverse-order teardown limits cascading failure effects during startup/stop transitions.

### Negative

- **NEG-001**: Rollback logic adds complexity and requires careful regression coverage.
- **NEG-002**: Startup failures can appear stricter to extension authors during early integration.
- **NEG-003**: Capability/service sequencing requires predictable extension manifests and hooks.

## Alternatives Considered

### Best-effort startup without rollback

- **ALT-001**: **Description**: Continue starting remaining extensions even after one fails, without cleanup.
- **ALT-002**: **Rejection Reason**: Rejected because it can leave runtime in inconsistent partially-started state.

### Parallel startup of independent extensions

- **ALT-003**: **Description**: Start multiple extensions concurrently when they appear dependency-independent.
- **ALT-004**: **Rejection Reason**: Rejected because current lifecycle/service contracts are ordered and easier to reason about sequentially.

### Ignore capability prerequisites until first use

- **ALT-005**: **Description**: Delay required-capability checks until runtime invocation.
- **ALT-006**: **Rejection Reason**: Rejected because failures would shift from startup validation to harder-to-debug runtime behavior.

## Implementation Notes

- **IMP-001**: Preserve startup ordering and cycle checks in [engine.py](../../src/brave/engine/engine.py) (`_resolve_start_order`).
- **IMP-002**: Keep rollback cleanup behavior in [Engine._rollback_start_failure](../../src/brave/engine/engine.py).
- **IMP-003**: Maintain reverse-order stop behavior in [Engine.stop](../../src/brave/engine/engine.py).

## References

- **REF-001**: [engine.md](../../docs/architecture/engine.md)
- **REF-002**: [engine.py](../../src/brave/engine/engine.py)
- **REF-003**: [services.py](../../src/brave/engine/services.py)
