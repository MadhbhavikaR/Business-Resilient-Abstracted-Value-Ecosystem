---
title: "ADR-0024: Sign the marketplace catalog with GPG"
status: "Proposed"
date: "2026-11-17"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "marketplace", "security", "release"]
supersedes: ""
superseded_by: ""
---

# ADR-0024: Sign the marketplace catalog with GPG

## Status

**Proposed**
## Context

[ADR-0023](./adr-0023-sign-marketplace-catalog-with-banner-keyed-hmac-proof-of-concept.md) signs the catalog with an HMAC. The key is the public banner hash. Anyone can forge a catalog that passes the check. The HMAC only detects accidental corruption or casual edits.

The catalog needs proof of who published it. The publisher must hold a private key that clients do not hold. The public verification key must reach clients through a trusted path.

## Decision

1. The release workflow signs the catalog with a GPG private key. The key is stored in GitHub Secrets. The job imports it in memory and deletes it at the end of the run.
2. The release publishes a detached signature, `brave-marketplace.json.asc`, next to the catalog.
3. The marketplace client verifies the detached signature against a public key pinned in the BRAVE distribution. Clients reject a catalog with a missing or invalid signature.
4. The client verification path is part of the marketplace extension. It checks the signature before it reads the entries.
5. Key rotation and revocation are documented in the marketplace docs before this ADR moves to Accepted.

## Consequences

- POS-001: Only the holder of the private key can publish a valid catalog. The signature proves the publisher.
- POS-002: A GPG signature is a standard format. Users can verify a download with standard tools.
- NEG-001: The release job needs a secret. Fork pull requests cannot produce a signed catalog.
- NEG-002: Key management is needed. The team must plan rotation, revocation, and the pinned public key location.
- NEG-003: The client needs a verifier. A `gpg` binary adds a system dependency. A Python library adds a package dependency.

## Alternatives Considered

- ALT-001: Keep the banner HMAC. Rejected for production. The key is public, so the signature proves nothing about the publisher.
- ALT-002: Sign with Sigstore keyless signing. Not chosen now. It needs an OIDC identity trust policy and a verifier in the client. Revisit when the team needs transparency logs.
- ALT-003: Sign with minisign or an Ed25519 key. Possible. It has a smaller verifier than GPG. Choose it if the team prefers a single small key format over GPG tooling.
- ALT-004: Use a `gpg` binary in the client. Not chosen yet. It needs no Python dependency but depends on the user's system.
- ALT-005: Use a Python GPG library in the client. Not chosen yet. It needs a pinned dependency in the marketplace `pyproject.toml`.

## Implementation Notes

- This is a proposed design. The current release workflow and marketplace client continue to use the banner-derived HMAC described in ADR-0023. Do not describe GPG verification as available until the workflow, client, key distribution, rotation, and revocation steps are implemented and tested.
- When this ADR is accepted, set [ADR-0023](./adr-0023-sign-marketplace-catalog-with-banner-keyed-hmac-proof-of-concept.md) to Superseded and set its `superseded_by` field to this record.
- The workflow change belongs in [tag-release-wheels.yml](../../.github/workflows/tag-release-wheels.yml).
- The client verifier belongs in the marketplace service. Choose the verifier before implementation (ALT-004 or ALT-005).
- Update the marketplace docs and the schema description when this ADR is accepted.

## References

- [ADR-0023](./adr-0023-sign-marketplace-catalog-with-banner-keyed-hmac-proof-of-concept.md): the current proof of concept.
- [Marketplace docs](../../extensions/brave-marketplace/docs/README.md): the catalog format.
