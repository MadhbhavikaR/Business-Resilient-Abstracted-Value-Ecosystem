---
title: "ADR-0006: Use explicit channel creation and typed pull-bus semantics"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "core-bus", "runtime"]
supersedes: ""
superseded_by: ""
---

# ADR-0006: Use explicit channel creation and typed pull-bus semantics

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE extensions and engine components exchange outputs through a shared core bus. If the bus silently created channels or used push callbacks only, misconfiguration would be harder to detect and consumer coupling would increase. The current implementation in bus/channel/subscription modules enforces:

- explicit channel creation,
- typed pull-based consumption,
- family/exact matching without consuming non-matching outputs.

This behavior is an architectural contract and must be captured as accepted.

## Decision

Standardize core bus behavior as:

- channels must be explicitly created before publish/subscribe,
- unknown channels must raise a not-found error immediately,
- subscriptions are pull-based with optional type filters (`None`, exact, `family.*`),
- non-matching outputs remain queued for other subscribers.

## Consequences

### Positive

- **POS-001**: Misnamed channels fail fast instead of silently creating divergent event streams.
- **POS-002**: Typed filters allow bounded consumption without producer-consumer direct coupling.
- **POS-003**: Queue-preserving non-match behavior enables multiple subscribers with different filters.

### Negative

- **NEG-001**: Callers must explicitly manage channel lifecycle before publishing.
- **NEG-002**: Pull semantics require polling/loop logic in consumers.
- **NEG-003**: Large unmatched queues can accumulate if no subscriber drains a type family.

## Alternatives Considered

### Implicit channel auto-creation on publish

- **ALT-001**: **Description**: Create channels automatically the first time publish/subscribe is called.
- **ALT-002**: **Rejection Reason**: Rejected because typos and configuration errors become silent runtime behavior.

### Push-callback pub/sub as primary API

- **ALT-003**: **Description**: Deliver outputs directly via callback registration instead of pull subscriptions.
- **ALT-004**: **Rejection Reason**: Rejected because it increases temporal coupling and complicates deterministic testing.

### Remove type-pattern matching

- **ALT-005**: **Description**: Allow only exact type-name matching.
- **ALT-006**: **Rejection Reason**: Rejected because family-level subscriptions are useful for cohesive domain streams.

## Implementation Notes

- **IMP-001**: Preserve explicit-channel behavior in [bus.py](../../src/brave/core/bus/bus.py).
- **IMP-002**: Keep filter matching and queue semantics in [channel.py](../../src/brave/core/bus/channel.py).
- **IMP-003**: Maintain typed pull interface in [subscription.py](../../src/brave/core/bus/subscription.py).

## References

- **REF-001**: [core-bus.md](../../docs/architecture/core-bus.md)
- **REF-002**: [bus.py](../../src/brave/core/bus/bus.py)
- **REF-003**: [channel.py](../../src/brave/core/bus/channel.py)
