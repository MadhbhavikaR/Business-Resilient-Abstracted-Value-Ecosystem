# brave-marketplace docs

The marketplace extension reads release index JSON files and manages extension
install and uninstall workflows.

## Release index JSON format

Use one JSON file per source URL.

```json
{
  "schema_version": "1.2",
  "epoch": 1763043300,
  "extensions": [
    {
      "name": "auth",
      "description": "Auth token provider.",
      "version": "0.1.0",
      "source": "pypi:brave-extension-auth==0.1.0",
      "artifact_url": "https://example.invalid/brave-extension-auth-0.1.0.whl",
      "dependencies": ["http-client==0.1.0"],
      "homepage": "https://github.com/owner/repo"
    }
  ]
}
```

Rules:

1. Set `extensions` to an array.
2. Set `epoch` to the release epoch integer. The release workflow sets it to the tag number.
3. Set `name` and `version`. Add `description` when needed.
4. Set at least one of `source` or `artifact_url`.
5. Use `source` for pypi/git/local install source strings.
6. Use `artifact_url` for release wheel or zip download URLs.
7. Set `dependencies` to a string list when needed.

The release workflow [tag-release-wheels.yml](../../../.github/workflows/tag-release-wheels.yml)
publishes this file as `brave-marketplace.json` on every release tag. It also publishes `brave-framework.json`, which lists the core and SDK wheels for `install.sh --git`. Each row has a `sha256` for its wheel.
Release tags use the format `r<epoch>`, for example `r1763043300`. The tag does not follow the framework or extension versions.
The workflow sets `epoch` to the tag number.

## Catalog signature

The release workflow adds a `signature` object to `brave-marketplace.json`:

```json
"signature": {
  "algorithm": "HMAC-SHA256",
  "value": "<hex digest>"
}
```

To verify a catalog:

1. Remove the `signature` key from the document.
2. Serialize the rest with `json.dumps(doc, sort_keys=True, separators=(",", ":"))`, encoded as UTF-8.
3. Compute the SHA-256 hex digest of the `src/brave/banner` file. Use that hex text as the HMAC key.
4. Compute HMAC-SHA256 of the serialized bytes with that key.
5. Compare the result with `signature.value` in constant time.

The marketplace client checks the signature before it reads any entry. It fails closed. A catalog without a valid signature raises an error and installs nothing. Run `pull` again after a new release. `bin/install.sh --git` checks the same signature with the same key before it uses any wheel.

This signature detects accidental change and tampering with the file. It is a proof of concept only. The banner hash is public, so anyone can create a valid signature. The signature does not prove who published the catalog. See [ADR-0023](../../../docs/adr/adr-0023-sign-marketplace-catalog-with-banner-keyed-hmac-proof-of-concept.md). The planned GPG signing is in [ADR-0024](../../../docs/adr/adr-0024-sign-marketplace-catalog-with-gpg.md).

## Settings

Configure sources in `extensions.brave-marketplace.catalog_sources`.
Each source has a `kind`. `extensions` (the default) lists extension wheels. The marketplace shows and installs them. `framework` lists core and SDK wheels. The marketplace skips a `framework` source. `install.sh --git` reads it.

`install.sh --git <local-catalog.json>` records the file in `install-profile.json` under `catalogs`. The marketplace reads each recorded local catalog as an extra source. A relative `artifact_url` resolves against the catalog folder. A missing file raises an error that names the fix.

The marketplace merges all sources into one list. Each row is one name and version pair.

- Same name and same version in two catalogs: the catalog with the newer signed `epoch` wins. A catalog without an integer `epoch` raises an error.
- Same name with different versions: each version gets its own row. The Install button installs that row's version.
- Install or Remove on an extension that is already installed: the button reads Remove.

```yaml
extensions:
  brave-marketplace:
    catalog_sources:
      official:
        url: "https://github.com/<owner>/<repo>/releases/latest/download/brave-marketplace.json"
        kind: "extensions"
        auth_provider: ""
        auth_env: ""
      framework:
        url: "https://github.com/<owner>/<repo>/releases/latest/download/brave-framework.json"
        kind: "framework"
        auth_provider: ""
        auth_env: ""
```

Set `auth_provider` and `auth_env` only when the source needs a token from the
`auth` extension.
