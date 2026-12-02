---
title: "ADR-0008: Secure secrets with AES-GCM PBKDF2 and atomic permissioned storage"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "security", "secrets"]
supersedes: ""
superseded_by: ""
---

# ADR-0008: Secure secrets with AES-GCM PBKDF2 and atomic permissioned storage

## Status

**Accepted**
## Context

BRAVE stores credential material (tokens and client secrets) on disk for CLI/TUI workflows. Plaintext or weakly protected storage would create high operational risk. The current implementation applies:

- AES-256-GCM authenticated encryption,
- PBKDF2-HMAC-SHA256 key derivation with 480,000 iterations, a fresh 16-byte salt, and a fresh 12-byte nonce for each save,
- strict file-system permissions and atomic write/replace persistence.

This security posture is accepted as a baseline architecture decision.

## Decision

Use encrypted on-disk secret storage with the following required controls:

- secrets persisted as encrypted JSON payload with authenticated encryption (AES-GCM),
- key derivation via PBKDF2-HMAC-SHA256 with 480,000 iterations, a fresh 16-byte random salt, and a fresh 12-byte nonce for each save,
- directory mode `0700` and secret/key file mode `0600`, where the operating system supports these permission modes,
- directory/file permissions enforced (`700` dir, `600` files),
- atomic save semantics via temporary file + fsync + replace.

Managed-key mode stores a random 32-byte key in a sidecar `.key` file. BRAVE uses that key when no user-supplied master key is provided and managed-key mode is enabled. The master-key verification record for user-supplied keys uses PBKDF2-HMAC-SHA512 with 600,000 iterations.

## Consequences

### Positive

- **POS-001**: Confidentiality and integrity protections are applied to stored secret values at rest.
- **POS-002**: Atomic writes reduce corruption risk from interrupted persistence operations.
- **POS-003**: Permission normalization reduces accidental exposure through lax default file modes.

### Negative

- **NEG-001**: Key-management mode selection adds operational complexity for deployments.
- **NEG-002**: PBKDF2 derivation adds computational overhead on load/save operations.
- **NEG-003**: Incorrect master key usage surfaces as decryption failures requiring explicit recovery handling.

## Alternatives Considered

### Plaintext secrets file

- **ALT-001**: **Description**: Persist name/value credentials in readable JSON or YAML.
- **ALT-002**: **Rejection Reason**: Rejected because it does not provide acceptable protection for credential material.

### Encryption without authenticated mode

- **ALT-003**: **Description**: Use non-AEAD encryption and separate integrity checks.
- **ALT-004**: **Rejection Reason**: Rejected because AEAD provides simpler and stronger confidentiality+integrity guarantees.

### Non-atomic in-place updates

- **ALT-005**: **Description**: Rewrite the secrets file directly without temp-replace flow.
- **ALT-006**: **Rejection Reason**: Rejected because partial writes can corrupt the store during crashes/interruption.

## Implementation Notes

- **IMP-001**: Keep crypto format and derivation behavior in [secret_store.py](../../src/brave/core/secrets/secret_store.py).
- **IMP-002**: Preserve managed-key and explicit-key resolution order in [bootstrap.py](../../src/brave/bootstrap.py).
- **IMP-003**: Maintain explicit error signaling for decryption/corruption conditions via core secret-store exceptions.

## References

- **REF-001**: [core-secrets.md](../../docs/architecture/core-secrets.md)
- **REF-002**: [secret_store.py](../../src/brave/core/secrets/secret_store.py)
- **REF-003**: [bootstrap.py](../../src/brave/bootstrap.py)
