# brave-core-sdk

Public BRAVE core SDK contracts for extension authors.

The wheel contains only the `brave_core_sdk` package. It does not contain BRAVE core.

## Extension commands

The `brave-core-sdk` command provides the extension development commands. These commands need only this wheel:

```shell
brave-core-sdk extension init my-extension
brave-core-sdk extension validate
brave-core-sdk extension test
brave-core-sdk extension package
```

The `run` command is not in this wheel. It runs through `brave extension run` from the `brave-core` package.

See [extension-cli.md](../../docs/architecture/extension-cli.md) for the command reference.
