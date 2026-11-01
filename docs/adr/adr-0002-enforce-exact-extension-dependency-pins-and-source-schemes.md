---
title: "ADR-0002: Enforce exact extension dependency pins and source schemes"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "extensions", "dependency-management"]
supersedes: ""
superseded_by: ""
---

# ADR-0002: Enforce exact extension dependency pins and source schemes

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

Extension loading in BRAVE must remain deterministic across local development, CI, and runtime environments. Unpinned dependencies or loosely defined source references can resolve differently over time and produce non-reproducible extension graphs. The current implementation in extension dependency parsing and source resolution already codifies strict behavior:

- dependency entries require exact version pins,
- source references use constrained schemes,
- dependency version conflicts fail fast.

This behavior should be explicitly recorded as an accepted architectural decision.

## Decision

BRAVE accepts and standardizes strict dependency contracts for extensions:

- every dependency must be exact-pinned (`name==version` or mapping with exact `version`),
- only approved source schemes are allowed (`local:`, `git:`, `pypi:`, `zip:`),
- dependency resolution must reject version conflicts and missing required manifests.

The resolver may install remote sources through controlled installer paths, but it must preserve exact dependency version guarantees.

## Consequences

### Positive

- **POS-001**: Extension resolution is reproducible and auditable across environments.
- **POS-002**: Version drift and transitive ambiguity are prevented by contract-level validation.
- **POS-003**: Failure modes are explicit and early, reducing latent runtime breakage.

### Negative

- **NEG-001**: Extension authors must manage version updates intentionally, increasing maintenance overhead.
- **NEG-002**: Strict pinning reduces flexibility for opportunistic patch upgrades.
- **NEG-003**: Remote-source installation adds operational dependency on package installation tooling.

## Alternatives Considered

### Allow semver ranges

- **ALT-001**: **Description**: Permit dependency ranges (for example `>=1.2,<2.0`) to reduce pin churn.
- **ALT-002**: **Rejection Reason**: Rejected because range resolution can differ by environment and time, reducing deterministic builds.

### Permit untyped source URLs

- **ALT-003**: **Description**: Accept arbitrary source strings without explicit scheme contracts.
- **ALT-004**: **Rejection Reason**: Rejected because validation and tooling cannot reliably infer installation/lookup semantics.

### Resolve dependencies lazily at activation time

- **ALT-005**: **Description**: Postpone strict checks until extension activation.
- **ALT-006**: **Rejection Reason**: Rejected because late failure increases blast radius and complicates incident triage.

## Implementation Notes

- **IMP-001**: Keep strict parsing in [dependency.py](../../src/brave/core/extensions/dependency.py) for exact version + source scheme enforcement.
- **IMP-002**: Preserve resolver fail-fast behavior in [resolution.py](../../src/brave/core/extensions/resolution.py) for conflicts and missing dependencies.
- **IMP-003**: Keep manifest validation consistent in [manifest.py](../../src/brave/core/extensions/manifest.py).

## References

- **REF-001**: [core-extensions.md](../../docs/architecture/core-extensions.md)
- **REF-002**: [dependency.py](../../src/brave/core/extensions/dependency.py)
- **REF-003**: [resolution.py](../../src/brave/core/extensions/resolution.py)
