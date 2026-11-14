# workflows

workflows BRAVE extension.

## Commands

```shell
brave-core-sdk extension validate   # check manifest, SDK range, entry point, layout, config
brave-core-sdk extension test       # run tests in tests/
brave extension run                 # run the extension locally (needs the BRAVE platform)
brave-core-sdk extension package    # build dist/workflows-1.0.0.zip
```

## Headless CLI

Run extension commands without the TUI:

```shell
brave exec --extension . --list           # list commands
brave exec --extension . hello --who Ada  # run the hello command
brave exec --extension . --json hello     # print the result as JSON
brave exec --extension . hello --help     # show the command's inputs
```

The command is declared in `src/workflows/hello_cli.py`. Add more commands
there and return them from `cli_commands()` in `src/workflows/workflows_extension.py`.

## Layout

- `extension.yaml`: manifest (only `name`, `version`, and `entry_point` are required)
- `config.yaml`: required. Holds default values and their `settings_schema` descriptions
- `src/workflows/`: extension code
- `src/workflows/hello_cli.py`: headless CLI commands
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
