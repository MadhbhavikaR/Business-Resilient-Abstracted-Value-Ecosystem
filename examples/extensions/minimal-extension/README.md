# minimal-extension

minimal-extension BRAVE extension.

## Commands

```shell
brave extension validate   # check manifest, SDK range, entry point, layout
brave extension test       # run tests in tests/
brave extension run        # run the extension locally
brave extension package    # build dist/minimal-extension-1.0.0.zip
```

## Layout

- `extension.yaml`: manifest (only `name`, `version`, and `entry_point` are required)
- `src/minimal_extension/`: extension code
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
