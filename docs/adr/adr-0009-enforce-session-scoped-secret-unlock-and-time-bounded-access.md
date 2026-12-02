---
title: "ADR-0009: Enforce session-scoped secret unlock and time-bounded access"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "security", "session-management"]
supersedes: ""
superseded_by: ""
---

# ADR-0009: Enforce session-scoped secret unlock and time-bounded access

## Status

**Accepted**
## Context

Interactive BRAVE workflows require temporary access to secret material without long-lived plaintext key exposure in process memory or command history. The session secret-store wrapper currently supports:

- explicit unlock/lock semantics,
- timeout-driven auto-lock for user-supplied master-key sessions,
- setup-time master-key confirmation and hash verification.

This model should be treated as an approved security and UX architecture decision.

## Decision

Adopt session-scoped secret access controls:

- secret operations require an available store instance,
- user-supplied master-key sessions can be locked explicitly or after the configured timeout,
- a first-time user-supplied master key requires confirmation,
- BRAVE stores a derived verification record and checks it on later unlocks,
- managed-key mode opens the store during startup and remains unlocked for the process lifetime. Session timeout does not apply to managed-key mode.

When locked, secret operations must fail with explicit lock-state errors.

## Consequences

### Positive

- **POS-001**: User-supplied master-key access can be limited to an active session window. Managed-key mode has a different lifetime and remains unlocked until the process ends or the store is locked explicitly.
- **POS-002**: Timeout-based lock reduces risk of unattended sessions retaining secret access.
- **POS-003**: Hash-verified unlock protects against accidental use of incorrect master keys.

### Negative

- **NEG-001**: Users need to re-authenticate more often in long-running interactive sessions.
- **NEG-002**: Timeout configuration tuning is required to balance usability and security posture.
- **NEG-003**: Additional unlock-state transitions increase implementation/test complexity.

## Alternatives Considered

### Use a managed key for the full process lifetime

- **ALT-001**: **Description**: Open the encrypted store at startup with a managed key and keep it available until the process ends.
- **ALT-002**: **Rejection Reason**: Not selected when the user supplies a master key. BRAVE still supports this mode when managed keys are enabled.

### Prompt on every secret access

- **ALT-003**: **Description**: Require master-key prompt for each `get`/`set`/`delete`.
- **ALT-004**: **Rejection Reason**: Rejected because it creates excessive friction for interactive workflows.

### Apply a timeout to every key mode

- **ALT-005**: **Description**: Start a session timer for both managed and user-supplied keys.
- **ALT-006**: **Rejection Reason**: The current implementation does not start a timeout for managed-key stores.

## Implementation Notes

- **IMP-001**: Keep unlock/lock/timeout behavior in [session_secret_store.py](../../src/brave/core/secrets/session_secret_store.py).
- **IMP-002**: Preserve explicit locked-state failures for secret operations.
- **IMP-003**: Maintain setup confirmation and hash-verification paths for non-managed key mode.

## References

- **REF-001**: [core-secrets.md](../../docs/architecture/core-secrets.md)
- **REF-002**: [session_secret_store.py](../../src/brave/core/secrets/session_secret_store.py)
- **REF-003**: [secret_store.py](../../src/brave/core/secrets/secret_store.py)
