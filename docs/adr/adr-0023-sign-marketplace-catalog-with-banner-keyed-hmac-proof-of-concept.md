---
title: "ADR-0023: Sign the marketplace catalog with a banner-keyed HMAC (proof of concept)"
status: "Accepted"
date: "2026-11-17"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "marketplace", "security", "release"]
supersedes: ""
superseded_by: ""
---

# ADR-0023: Sign the marketplace catalog with a banner-keyed HMAC (proof of concept)

## Status

**Accepted**
## Context

The tag release workflow, [tag-release-wheels.yml](../../.github/workflows/tag-release-wheels.yml), publishes the framework wheels and `brave-marketplace.json`. The marketplace extension pulls that catalog and installs the extensions it lists. Without a signature, a change to the catalog on the release host or in transit goes unnoticed.

The release must sign the catalog. The marketplace client must check the signature and reject a catalog that fails the check.

Release tags use `vMAJOR.MINOR.PATCH.EPOCH`. The first three numbers identify the framework release. `EPOCH` is a positive Unix timestamp in seconds. The tag must point to a commit that is on `main`.

The signing key must be available to the release job and to every client without a secret. The packaged `brave/banner` file meets this need. Every installed BRAVE package contains it.

## Decision

1. The release workflow signs the catalog with HMAC-SHA256.
2. The HMAC key is the SHA-256 hex text of the packaged `src/brave/banner` file. The file is package data in `brave-core`.
3. The signed text is the catalog JSON without the `signature` key. The text uses `json.dumps(..., sort_keys=True, separators=(",", ":"))` and UTF-8 encoding.
4. The catalog stores a `signature` object with `algorithm` (`HMAC-SHA256`) and `value` (the hex digest). The key bytes and a key label are not stored.
5. The workflow reads the catalog back and verifies the signature before it uploads the release asset.
6. The marketplace client, `MarketplaceService._verify_catalog_signature`, repeats the same check. It fails closed. A catalog without a valid signature raises `RuntimeError` and installs nothing. The error names the fix.
7. This design is a proof of concept. It detects accidental corruption and casual edits only.

## Consequences

- POS-001: The release needs no secret. Pull requests from forks can build the same catalog.
- POS-002: The client and the release use one derivation. A corrupted or edited catalog fails the check.
- POS-003: The change needs no key rotation process and no key distribution.
- NEG-001: The banner is public. Anyone can compute the same key and forge a valid catalog. The signature does not prove who published the catalog. Do not treat it as publisher authentication.
- NEG-002: Changing `src/brave/banner` changes the key. Every existing signature becomes invalid. Published catalogs must be re-released after such a change.
- NEG-003: Catalogs published before this change have no signature. They fail signature verification until a newly signed catalog is published under a valid timestamped release tag.

## Alternatives Considered

- ALT-001: Use a secret key in GitHub Secrets for HMAC. Not chosen for this proof of concept. It proves publisher identity only to holders of the secret. Clients then need a different trust path to get the verification key. The GPG design in [ADR-0024](./adr-0024-sign-marketplace-catalog-with-gpg.md) is a separate path.
- ALT-002: Sign with GPG. Proposed in [ADR-0024](./adr-0024-sign-marketplace-catalog-with-gpg.md); it is not implemented. It proves publisher identity and needs key management.
- ALT-003: Sign with Sigstore. Not chosen now. It needs keyless signing in CI and a verifier in the client. The verifier adds a large dependency.
- ALT-004: Publish the checksum next to the catalog. Rejected. An attacker who changes the catalog can change the checksum too.
- ALT-005: Warn and install anyway when the signature fails. Rejected. A warning does not stop a tampered catalog.

## Implementation Notes

- Workflow: [tag-release-wheels.yml](../../.github/workflows/tag-release-wheels.yml). The "Validate timestamped release tag" step accepts only `vMAJOR.MINOR.PATCH.EPOCH` tags with a positive Unix timestamp. The "Build marketplace catalog asset" step signs the catalog and verifies it.
- Client: [brave_marketplace_service.py](../../extensions/brave-marketplace/src/brave_marketplace_services/brave_marketplace_service.py) (`_verify_catalog_signature`, `_banner_signing_key`).
- Client tests: [test_brave_marketplace.py](../../extensions/brave-marketplace/tests/test_brave_marketplace.py). They cover signed, unsigned, and tampered catalogs.
- Catalog format and signature fields: [marketplace docs](../../extensions/brave-marketplace/docs/README.md).

## References

- [ADR-0024](./adr-0024-sign-marketplace-catalog-with-gpg.md): the planned replacement with GPG signatures.
- [ADR-0022](./adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md): the packaging split that ships the marketplace extension.
