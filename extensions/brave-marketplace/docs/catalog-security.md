# Marketplace catalog security

This page explains how BRAVE checks catalog signatures and wheel files.

## Signature format

A signed catalog contains a `signature` object:

```json
{
  "algorithm": "HMAC-SHA256",
  "value": "<hex digest>"
}
```

To calculate the signature, the catalog builder removes the `signature` field. It serializes the remaining document as compact JSON with sorted keys. It then calculates HMAC-SHA256 using the SHA-256 hash of the `brave/banner` file as the key.

The marketplace and installer verify the signature before they use catalog entries. They also compare each downloaded wheel with the SHA-256 checksum in the catalog.

## Security boundary

The current HMAC key comes from a public file. Anyone who can read that file can calculate a matching signature.

The signature detects changes made after the catalog was signed. It does not prove who published the catalog. The key is derived from the public `brave/banner` file, so anyone with the package can derive the same key and create a matching signature. Treat the check as an integrity check only. Do not use it as proof of publisher identity. Do not treat it as publisher authentication.

The current HMAC design is recorded in [ADR-0023](../../../docs/adr/adr-0023-sign-marketplace-catalog-with-banner-keyed-hmac-proof-of-concept.md). The planned move to GPG signatures is recorded in [ADR-0024](../../../docs/adr/adr-0024-sign-marketplace-catalog-with-gpg.md).

## Related pages

- [Catalog format](./catalog-format.md)
- [Marketplace overview](./README.md)
- [Release process](../../../docs/releases.md)
