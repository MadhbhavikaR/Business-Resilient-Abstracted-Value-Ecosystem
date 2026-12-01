# brave-workflows

The `brave-workflows` extension discovers and runs workflow files declared by BRAVE extensions. It records each run so a failed or interrupted workflow can be resumed.

## Documentation

- [Developer overview](./docs/README.md)
- [API reference](./docs/api.md)
- [User help](./resources/help/README.md)
- [Workflow runtime](../../docs/architecture/core-workflow.md)

## Commands

```shell
brave-core-sdk extension validate
brave-core-sdk extension test
brave extension run
brave-core-sdk extension package
```

## Run a workflow

List available workflows:

```shell
brave exec --extension ./extensions/brave-workflows workflow:list
```

Run one workflow with JSON inputs:

```shell
brave exec --extension ./extensions/brave-workflows workflow:run draft_summary '{"topic":"BRAVE"}'
```

## Declare a workflow

An extension lists its workflow files in `extension.yaml`:

```yaml
workflows:
  - workflows/get-running.yaml
```

Each file is a YAML workflow definition in the format supported by BRAVE. Its ID is `<extension>:<id>`, where `<id>` is the file's `id` value.

Run a declared workflow from the command line:

```shell
brave exec --extension ./extensions/brave-workflows workflow:run <extension>:<id> '{"key":"value"}'
```

The terminal interface also registers a command for each declared workflow. Its inputs use `key=value` tokens.

## Layout

- `extension.yaml`: manifest and declared workflow list.
- `config.yaml`: default settings and their descriptions.
- `src/brave_workflows/`: extension code.
- `workflows/`: workflow definitions.
- `tests/`: automated tests.
- `resources/help/`: help pages shown to users.
