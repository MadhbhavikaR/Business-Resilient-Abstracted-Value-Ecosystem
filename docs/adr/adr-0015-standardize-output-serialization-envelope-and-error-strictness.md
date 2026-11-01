---
title: "ADR-0015: Standardize output serialization envelope and error strictness"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "core-bus", "serialization"]
supersedes: ""
superseded_by: ""
---

# ADR-0015: Standardize output serialization envelope and error strictness

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE outputs may cross process boundaries and need stable serialization semantics. Loose encoding/decoding policies can hide malformed payloads and break compatibility unexpectedly. Current serializer behavior defines:

- a canonical JSON envelope containing identity, type, timestamps, producer, attributes, and payload,
- strict malformed-document errors,
- ISO timestamp parsing enforcement,
- backward tolerance for missing `id` by generating a fresh identifier.

This should be accepted as a durability/interoperability contract.

## Decision

Adopt a strict JSON output envelope contract:

- serialized documents must include required structural keys and valid timestamp format,
- payloads must be JSON-native serializable at publish boundary,
- malformed or non-object documents must raise explicit serialization errors,
- deserialization may synthesize a new `id` when absent for compatibility.

## Consequences

### Positive

- **POS-001**: Output transport is deterministic and portable across integrations.
- **POS-002**: Strict decoding catches corruption/schema drift early.
- **POS-003**: Compatibility path for absent IDs supports controlled evolution of older payload sources.

### Negative

- **NEG-001**: Non-JSON-native payloads require extension-side wrapping/adaptation.
- **NEG-002**: Strict parse failures can break legacy consumers if they emit malformed envelopes.
- **NEG-003**: ISO timestamp expectations require consistent producer clock/format behavior.

## Alternatives Considered

### Relaxed best-effort deserialization

- **ALT-001**: **Description**: Accept partial/malformed documents and coerce missing fields silently.
- **ALT-002**: **Rejection Reason**: Rejected because silent coercion hides data quality and compatibility defects.

### Binary serializer as default wire format

- **ALT-003**: **Description**: Use binary encoding for performance and compactness.
- **ALT-004**: **Rejection Reason**: Rejected because JSON remains simpler for debugging, logging, and cross-language interoperability.

### Drop support for missing `id`

- **ALT-005**: **Description**: Require `id` strictly even for older payload producers.
- **ALT-006**: **Rejection Reason**: Rejected because controlled compatibility easing supports incremental migration.

## Implementation Notes

- **IMP-001**: Preserve envelope shape in [serialization.py](../../src/brave/core/bus/serialization.py).
- **IMP-002**: Keep `Output` validation boundaries in [output.py](../../src/brave/core/bus/output.py) and [brave_core_sdk/output.py](../../src/brave_core_sdk/output.py).
- **IMP-003**: Maintain explicit `SerializationError` failure signaling paths.

## References

- **REF-001**: [core-bus.md](../../docs/architecture/core-bus.md)
- **REF-002**: [serialization.py](../../src/brave/core/bus/serialization.py)
- **REF-003**: [engine.py](../../src/brave/engine/engine.py)
