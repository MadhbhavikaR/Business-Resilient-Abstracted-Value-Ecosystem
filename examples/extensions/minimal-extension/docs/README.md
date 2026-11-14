# minimal-extension

The smallest extension that passes every `brave extension` step.

## Commands

```shell
brave extension validate   # check manifest, SDK range, entry point, layout
brave extension test       # run tests/ with pytest
brave extension run        # run locally
brave extension package    # build dist/minimal-extension-1.0.0.zip
```

## Files

- `extension.yaml`: manifest. Only `name`, `version`, and `entry_point` are required.
- `src/minimal_extension/extension.py`: the extension class.
- `config.yaml`: default values.
- `tests/`: pytest tests.
- `resources/help/README.md`: help index. Required.
