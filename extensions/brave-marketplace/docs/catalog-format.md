# Marketplace catalog format

This page defines the JSON format that BRAVE marketplace sources publish.

## Catalog structure

A catalog is one JSON document. It contains a schema version, an epoch, and an array of extension records.

```json
{
  "schema_version": "1.2",
  "epoch": 1764547200,
  "extensions": [
    {
      "name": "auth",
      "description": "Authentication provider.",
      "version": "0.1.0",
      "source": "pypi:brave-extension-auth==0.1.0",
      "artifact_url": "https://example.invalid/brave-extension-auth-0.1.0.whl",
      "sha256": "<wheel checksum>",
      "dependencies": ["http-client==0.1.0"],
      "homepage": "https://github.com/owner/repo"
    }
  ]
}
```

## Catalog fields

| Field | Meaning |
|---|---|
| `schema_version` | Catalog format version. |
| `epoch` | Unix timestamp in seconds for the catalog release. |
| `extensions` | List of extension package records. |

Each record includes a name and version. Add a description, dependency list, homepage, and install source when those values apply.

Provide at least one of `source` or `artifact_url`:

- `source` identifies a package-index, Git, or local installation source.
- `artifact_url` points to a wheel or archive download.

Each wheel record also includes its SHA-256 checksum. The installer checks the checksum before installation.

## Release catalogs

The release workflow publishes two catalog files:

- `brave-framework.json` lists core and SDK wheels.
- `brave-marketplace.json` lists extension wheels.

Both files use the release epoch from the final component of the release tag. See [Release process](../../../docs/releases.md).

## Catalog selection

The marketplace combines the configured extension catalogs. For the same extension name and version, the catalog with the newer epoch takes precedence. Different versions remain separate entries.

## Related pages

- [Marketplace overview](./README.md)
- [Marketplace API](./api.md)
- [Catalog security](./catalog-security.md)
- [Marketplace configuration](./configuration.md)
