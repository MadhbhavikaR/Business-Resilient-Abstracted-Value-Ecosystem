---
title: "ADR-0012: Centralize idempotent runtime logging with optional rotation"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "observability", "logging"]
supersedes: ""
superseded_by: ""
---

# ADR-0012: Centralize idempotent runtime logging with optional rotation

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE spans core runtime, engine, and extensions, and requires a consistent logging baseline. Repeated startup paths and test invocations can accidentally duplicate handlers, causing noisy/duplicated logs. Current logging setup enforces:

- centralized root logger configuration,
- idempotent stream handler installation,
- optional rotating file handler driven by config.

This behavior is accepted as the project logging architecture baseline.

## Decision

Adopt centralized logging configuration with:

- one BRAVE-managed stream handler on the root logger,
- optional rotating file handler controlled by `general.log.file.*` settings,
- explicit log-level normalization and validation,
- idempotent reconfiguration semantics to avoid duplicate handlers.

## Consequences

### Positive

- **POS-001**: Logging behavior remains consistent across CLI, engine, and extension paths.
- **POS-002**: Idempotent handler management prevents duplicate output during repeated initialization.
- **POS-003**: Optional rotation supports production-like retention without external logrotate dependency.

### Negative

- **NEG-001**: Root-logger-level configuration can interact with external logger expectations.
- **NEG-002**: Misconfigured file paths/permissions can disable file logging at runtime.
- **NEG-003**: Shared global logging policy may require coordination when adding specialized log sinks.

## Alternatives Considered

### Per-module ad hoc logger setup

- **ALT-001**: **Description**: Let each module configure handlers independently.
- **ALT-002**: **Rejection Reason**: Rejected because handler duplication and inconsistent formatting become likely.

### External-only log management

- **ALT-003**: **Description**: Emit plain stderr only and rely on external tooling for all rotation/format policy.
- **ALT-004**: **Rejection Reason**: Rejected because BRAVE runtime needs built-in portable defaults across environments.

### Non-idempotent one-shot initialization

- **ALT-005**: **Description**: Configure handlers once and do not handle repeated calls.
- **ALT-006**: **Rejection Reason**: Rejected because tests and multi-init flows would produce duplicate handlers and noisy logs.

## Implementation Notes

- **IMP-001**: Keep centralized setup in [logging_setup.py](../../src/brave/engine/logging_setup.py).
- **IMP-002**: Preserve log-level validation and boolean/numeric config coercions.
- **IMP-003**: Maintain engine initialization call site in [Engine.__init__](../../src/brave/engine/engine.py:49).

## References

- **REF-001**: [engine.md](../../docs/architecture/engine.md)
- **REF-002**: [logging_setup.py](../../src/brave/engine/logging_setup.py)
- **REF-003**: [core-config.md](../../docs/architecture/core-config.md)
