# brave-marketplace

BRAVE marketplace extension.

This extension fetches one or more release index JSON files and lists available
extensions. It supports pull, install, and uninstall workflows in CLI and TUI.

## Commands

```shell
brave-core-sdk extension validate   # check manifest, SDK range, entry point, layout, config
brave-core-sdk extension test       # run tests in tests/
brave extension run                 # run the extension locally
brave-core-sdk extension package    # build dist/brave-marketplace-1.0.0.zip
```

## Headless CLI

Run extension commands without the TUI:

```shell
brave exec --extension . --list
brave exec --extension . marketplace:sources
brave exec --extension . marketplace:list --refresh true
brave exec --extension . marketplace:install --name auth
brave exec --extension . marketplace:uninstall --name auth --mode keep-settings
```

## Layout

- `extension.yaml`: manifest (only `name`, `version`, and `entry_point` are required)
- `config.yaml`: required. Holds default values and their `settings_schema` descriptions
- `src/brave_marketplace/`: extension code
- `src/brave_marketplace_services/`: marketplace service logic
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
