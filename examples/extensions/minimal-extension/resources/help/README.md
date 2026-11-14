# minimal-extension

minimal-extension BRAVE extension.

## Manuals

- [Developer guide](../../docs/README.md): commands, layout, and tests for this extension.

## Usage

Run the TUI with `brave`, then open the extension from the command center.

Run headless from the repository root:

```shell
brave exec --extension ./examples/extensions/minimal-extension minimal-extension:info
brave exec --extension ./examples/extensions/minimal-extension --json minimal-extension:info
```

`minimal-extension:info` prints the extension name and version.
