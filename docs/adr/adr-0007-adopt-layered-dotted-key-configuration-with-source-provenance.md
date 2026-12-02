---
title: "ADR-0007: Adopt layered dotted-key configuration with source provenance"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "configuration", "core"]
supersedes: ""
superseded_by: ""
---

# ADR-0007: Adopt layered dotted-key configuration with source provenance

## Status

**Accepted**
## Context

BRAVE needs deterministic, auditable runtime configuration across extension defaults, repository config files, user-home overrides, and environment variables. Without a strict merge model, operators cannot reliably explain effective values. Current code provides:

- flat dotted-key normalization from files/environment,
- ordered layer merge where later layers override earlier values,
- per-key source tracking in immutable resolved config.

This model is accepted as a core architectural decision.

## Decision

Standardize configuration as an immutable resolved `Config` built from ordered layers:

- nested mappings are flattened into dotted keys,
- layers merge left-to-right with last write winning,
- source layer is retained per key (`source_of`),
- command-line overrides have the highest precedence. Environment variables do not override command-line values.

## Consequences

### Positive

- **POS-001**: Effective values are auditable with per-key source attribution.
- **POS-002**: Dotted-key model simplifies overrides across files, env, and extension namespaces.
- **POS-003**: Deterministic ordering improves reproducibility and operational debugging.

### Negative

- **NEG-001**: Consumers must learn dotted-key conventions rather than raw nested documents.
- **NEG-002**: Conflicting leaf/parent key shapes can produce explicit conversion errors in nested reconstruction.
- **NEG-003**: Layer ordering mistakes can still produce unintended overrides if not reviewed carefully.

## Alternatives Considered

### Deep-merge nested documents without flattening

- **ALT-001**: **Description**: Keep raw nested structures and merge recursively.
- **ALT-002**: **Rejection Reason**: Rejected because source provenance and deterministic leaf override auditing become harder.

### Put environment variables above command-line overrides

- **ALT-003**: **Description**: Allow environment variables to replace command-line overrides.
- **ALT-004**: **Rejection Reason**: Rejected because explicit command-line values are the final layer in the current resolver.

### Mutable runtime config map

- **ALT-005**: **Description**: Expose mutable config object that extensions can rewrite during startup.
- **ALT-006**: **Rejection Reason**: Rejected because it weakens traceability and introduces side-effect-driven behavior.

## Implementation Notes

- **IMP-001**: Keep flattening and format parsing in [file.py](../../src/brave/core/config/file.py).
- **IMP-002**: Preserve env-to-dotted mapping contract in [env.py](../../src/brave/core/config/env.py).
- **IMP-003**: Maintain layer merge and source tracking in [resolver.py](../../src/brave/core/config/resolver.py) and [models.py](../../src/brave/core/config/models.py).

## References

- **REF-001**: [core-config.md](../../docs/architecture/core-config.md)
- **REF-002**: [bootstrap.py](../../src/brave/bootstrap.py)
- **REF-003**: [models.py](../../src/brave/core/config/models.py)
