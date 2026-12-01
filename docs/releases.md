# Publish a BRAVE release

This guide explains release tags and the files that the release workflow publishes.

## Release tag format

Use `vMAJOR.MINOR.PATCH.EPOCH`. The final component is a Unix timestamp in seconds.

Example:

```text
v1.2.3.1764547200
```

Generate the timestamp with `date +%s`. Do not use milliseconds.

## Create and push a release tag

Create the tag from a commit on `main`:

```bash
git switch main
git pull --ff-only
epoch="$(date +%s)"
git tag "v1.2.3.$epoch"
git push origin "v1.2.3.$epoch"
```

Replace `1.2.3` with the release's major, minor, and patch numbers.

The workflow checks the four-part tag format, the positive Unix timestamp, and that the tagged commit belongs to `main`.

## Published files

The workflow builds the core, SDK, and extension wheels. It creates two catalogs:

- `brave-framework.json` lists core and SDK wheels.
- `brave-marketplace.json` lists extension wheels.

Both catalogs contain the epoch from the release tag. The workflow uploads the wheels and catalogs to the matching GitHub Release.

The installer selects the newest published release that contains both catalogs. Set `BRAVE_RELEASE_TAG` to pin an installation to one tag. See [Install BRAVE](./installing.md).

## Package versions

The release tag identifies the combined BRAVE release. It does not change the version declared by each wheel or extension manifest. Each package keeps its own version.

## Existing releases

Older tags such as `v0.1.0` predate the four-part format. They remain available as legacy releases. Use the four-part format for every new release.

## Related pages

- [Install BRAVE](./installing.md)
- [Marketplace catalog format](../extensions/brave-marketplace/docs/catalog-format.md)
