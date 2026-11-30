# brave-workflows

brave-workflows BRAVE extension.

## Commands

```shell
brave-core-sdk extension validate   # check manifest, SDK range, entry point, layout, config
brave-core-sdk extension test       # run tests in tests/
brave extension run                 # run the extension locally (needs the BRAVE platform)
brave-core-sdk extension package    # build dist/brave-workflows-1.0.0.zip
```

## Headless CLI

Run the workflow commands without the TUI:

```shell
brave exec --extension ./extensions/brave-workflows --list
brave exec --extension ./extensions/brave-workflows workflow:list
brave exec --extension ./extensions/brave-workflows workflow:run draft_summary '{"topic":"BRAVE"}'
brave exec --extension ./extensions/brave-workflows --json workflow:list
```

The commands are declared in `src/brave_workflows/services/brave_workflows_workflow_cli_commands.py`.

## Declared workflows

Other extensions can ship workflows. An extension lists its workflow files in
`extension.yaml`:

```yaml
workflows:
  - workflows/get-running.yaml
```

- Each path is a `.yaml` or `.yml` file directly under `workflows/`.
- The workflow id is `<extension>:<id>`. `<id>` is the `id` field in the file.
- `<id>` must not contain `:`.
- A duplicate id stops the workflows service with an error.

Run a declared workflow:

- CLI: `brave exec --extension ./extensions/brave-workflows workflow:run <extension>:<id> '{"key":"value"}'`
- TUI: `/<extension>:<id> key=value`

TUI inputs are `key=value` tokens. A value that is valid JSON keeps its JSON type.
Other values stay text. Without the TUI, declared workflows run only through `workflow:run`.

## Layout

- `extension.yaml`: manifest. `name` is required. Other fields have defaults.
- `config.yaml`: required. Holds default values and their `settings_schema` descriptions
- `src/brave_workflows/`: extension code
- `workflows/`: Serverless workflow files
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
