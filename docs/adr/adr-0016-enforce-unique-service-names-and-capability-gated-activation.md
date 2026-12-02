---
title: "ADR-0016: Enforce unique service names and capability-gated activation"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "engine", "capabilities", "services"]
supersedes: ""
superseded_by: ""
---

# ADR-0016: Enforce unique service names and capability-gated activation

## Status

**Accepted**
## Context

Extensions exchange functionality through named services and declared required capabilities. If names collide or capability prerequisites are ignored, runtime behavior becomes ambiguous and order-sensitive. Existing engine and service registry behavior already enforces:

- unique non-empty names across regular services and owner-scoped service factories,
- required capability checks before the dependent extension activates,
- one cached owner-scoped service instance for each consuming extension.

This contract should be recorded as accepted architecture behavior.

## Decision

Adopt strict service/capability coordination:

- a service name must be non-empty and unique in the engine's service registry,
- the engine checks each extension's `required_capabilities` before it activates that extension,
- a duplicate name raises `ValueError`, and a missing service lookup raises `KeyError`,
- an owner-scoped service factory creates and caches one instance for each consuming extension. Extensions access it through their own service view; the root registry cannot resolve it.

## Consequences

### Positive

- **POS-001**: Service ownership is unambiguous across extension boundaries.
- **POS-002**: Capability prerequisites fail early at startup instead of deeper runtime paths.
- **POS-003**: Explicit failures improve diagnosis of integration miswiring.

### Negative

- **NEG-001**: Teams must coordinate service naming conventions to avoid collisions.
- **NEG-002**: Startup can fail more often during early integration of new extensions.
- **NEG-003**: Capability ordering constraints can reduce flexibility in ad hoc extension activation.

## Alternatives Considered

### Last-write-wins duplicate service registration

- **ALT-001**: **Description**: Allow later extensions to overwrite existing service names.
- **ALT-002**: **Rejection Reason**: Rejected because it creates ambiguous ownership and order-coupled behavior.

### Deferred capability checks

- **ALT-003**: **Description**: Validate capabilities only when extension functionality is first invoked.
- **ALT-004**: **Rejection Reason**: Rejected because failures move from startup determinism to runtime uncertainty.

### Optional unknown-service fallback objects

- **ALT-005**: **Description**: Return placeholder/null services when lookups miss.
- **ALT-006**: **Rejection Reason**: Rejected because success-shaped fallbacks mask integration defects.

## Implementation Notes

- **IMP-001**: Preserve uniqueness and retrieval semantics in [services.py](../../src/brave/engine/services.py).
- **IMP-002**: Keep pre-activation capability checks in [Engine.start](../../src/brave/engine/engine.py).
- **IMP-003**: Maintain rollback behavior to remove partially registered services on startup failure.

## References

- **REF-001**: [engine.md](../../docs/architecture/engine.md)
- **REF-002**: [services.py](../../src/brave/engine/services.py)
- **REF-003**: [engine.py](../../src/brave/engine/engine.py)
