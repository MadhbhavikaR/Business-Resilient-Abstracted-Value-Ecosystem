# inter-extension-communication-demo manual

Reference docs for the `inter-extension-communication-demo` extension.

## Pages

- [Communication demo commands and capabilities](writer.md)

## Quick command walkthrough

```text
/inter-extension-demo:write
/inter-extension-demo:path
/inter-extension-demo:screen
/inter-extension-demo:read
```

## Command line

```shell
brave exec --extension ./examples/extensions/inter-extension-communication-demo \
  inter-extension-communication-demo:write
```

`:write` writes the shared JSON file under your home folder and publishes its record to other extensions. Add `--json` for a machine-readable envelope.
