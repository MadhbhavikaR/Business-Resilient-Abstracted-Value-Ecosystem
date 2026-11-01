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

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

Interactive BRAVE workflows require temporary access to secret material without long-lived plaintext key exposure in process memory or command history. The session secret-store wrapper currently supports:

- explicit unlock/lock semantics,
- optional timeout-driven auto-lock,
- setup-time master-key confirmation and hash verification.

This model should be treated as an approved security and UX architecture decision.

## Decision

Adopt session-scoped secret access controls:

- secret operations require an unlocked in-memory session store,
- sessions can be explicitly locked and auto-locked via configured timeout,
- first-time setup without managed keys requires master-key confirmation,
- persisted hash verification is used to validate future unlock attempts.

When locked, secret operations must fail with explicit lock-state errors.

## Consequences

### Positive

- **POS-001**: Secret access is bounded to active authenticated session windows.
- **POS-002**: Timeout-based lock reduces risk of unattended sessions retaining secret access.
- **POS-003**: Hash-verified unlock protects against accidental use of incorrect master keys.

### Negative

- **NEG-001**: Users may need to re-authenticate more often in long-running interactive sessions.
- **NEG-002**: Timeout configuration tuning is required to balance usability and security posture.
- **NEG-003**: Additional unlock-state transitions increase implementation/test complexity.

## Alternatives Considered

### Always-unlocked process store

- **ALT-001**: **Description**: Keep secrets store available for full process lifetime once started.
- **ALT-002**: **Rejection Reason**: Rejected because it increases exposure risk on unattended terminals.

### Prompt on every secret access

- **ALT-003**: **Description**: Require master-key prompt for each `get`/`set`/`delete`.
- **ALT-004**: **Rejection Reason**: Rejected because it creates excessive friction for interactive workflows.

### No timeout support

- **ALT-005**: **Description**: Support lock/unlock manually only.
- **ALT-006**: **Rejection Reason**: Rejected because automatic lock windows are needed for safer default operation.

## Implementation Notes

- **IMP-001**: Keep unlock/lock/timeout behavior in [session_secret_store.py](../../src/brave/core/secrets/session_secret_store.py).
- **IMP-002**: Preserve explicit locked-state failures for secret operations.
- **IMP-003**: Maintain setup confirmation and hash-verification paths for non-managed key mode.

## References

- **REF-001**: [core-secrets.md](../../docs/architecture/core-secrets.md)
- **REF-002**: [session_secret_store.py](../../src/brave/core/secrets/session_secret_store.py)
- **REF-003**: [secret_store.py](../../src/brave/core/secrets/secret_store.py)
