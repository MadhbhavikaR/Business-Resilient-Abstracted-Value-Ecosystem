# Extension authoring rules

Scope: the rules that every BRAVE extension must follow. Read this page before you build or release an extension. The `brave-core-sdk extension validate` command checks most rules.

Each rule states how it is enforced:

- **Static**: `validate` checks the rule. `package` runs the same checks and stops on any error.
- **Partial static**: `validate` checks part of the rule. A reviewer checks the rest.
- **Review**: No tool checks the rule. A reviewer checks it.

## Rules

| # | Rule | Enforcement | Enforced by |
|---|------|-------------|-------------|
| 1 | Declare the SDK range. Set `sdk` in `extension.yaml`, for example `">=0.1,<0.2"`. The range must include the installed SDK version. | Static | SDK range check in the validator. |
| 2 | Put the manifest at the folder root. Name the file `extension.yaml`. | Static | Manifest discovery in the validator. |
| 3 | Use only the manifest fields in the schema. See [core-extensions.md](./core-extensions.md#manifest-fields). | Static | Manifest schema checker. |
| 4 | Name the extension in lowercase. Start with a letter. Use only lowercase letters, digits, `_`, and `-`. | Static | Manifest schema checker (`name` pattern). |
| 5 | Match the names. The `name` in `extension.yaml` must equal the `name` passed to `super().__init__`. | Partial static | `EntryNameChecker`. A value that is not a string literal is skipped. |
| 6 | Provide the help file. Create `resources/help/README.md`. | Static | Layout check. |
| 7 | Describe every setting. Each default in `config.yaml` needs an `exact` entry under `settings_schema.descriptions`, or a `regex` pattern that matches it. | Static | `SettingsSchemaChecker`. |
| 8 | Remove stale descriptions. Delete each `exact` entry whose setting no longer exists, and each `regex` pattern that matches no default. | Static | `SettingsSchemaChecker`. |
| 9 | Keep one Python package. Put the code in a package under `src/`. Do not put an `*.egg-info` folder in `src/`. | Partial static | `PackageNamespaceChecker`. It checks that each top-level folder under `src/` starts with the extension name, and it reports an `*.egg-info` folder. |
| 9a | Keep the screen package files. Each screen package contains `*_cli.py`, `*_controller.py`, `*_model.py`, `.bsml`, and `.tcss` files. | Review | No static check. |
| 10 | Declare third-party imports. List each third-party package in `pyproject.toml`. | Static | `DependencyDeclarationChecker`. |
| 11 | Use only public SDK symbols. Do not import the internal `brave` package. | Static, with one route | `InternalImportChecker`. See [Route: brave_tui internal imports](#route-brave_tui-internal-imports). |
| 12 | Name commands with a clear form. Use lowercase names. Use `:` to group related commands, for example `greet:hello`. | Partial static | `CommandDeclarationChecker` checks literal names. `CliCommand` rejects names that are empty or contain `/` or a space. |
| 13 | Give each command a summary. Set `summary` in each `CliCommand`. | Partial static | `CommandDeclarationChecker` checks literal summaries. `CliCommand` rejects an empty summary. |
| 14 | Return results, not print output. Return a `CliResult` from a command handler. | Partial static | `HandlerPrintChecker`. It reports `print()` calls in modules that declare a `CliCommand`. |
| 15 | Set `CliResult.exit_code` to a non-zero value when a command fails. | Review | No static check. |
| 16 | Set `brave.inputs` to a JSON object. Store the text in the workflow file metadata. | Partial static | `WorkflowInputsChecker`. It checks the `brave.inputs` value in workflow files. |
| 17 | List the published types. List each type in `output_types`, and use the type in `src/`. | Static | `OutputTypesChecker`. Each declared type must appear as a string literal in `src/`. |
| 18 | Do not hold secrets in settings. Store secrets with the secrets API. See [core-secrets.md](./core-secrets.md). | Static | `SecretSettingChecker`. It reports a setting whose name looks like a secret and whose default in `config.yaml` is not empty. |
| 19 | Ask the user through the interaction API. Use `InteractionService` for questions. Do not read the terminal directly. See [core-interaction.md](./core-interaction.md). | Partial static | `TerminalReadChecker`. It reports `input(` calls and `sys.stdin` use in extension code. |
| 20 | Write tests. Put tests in `tests/`. Run `test` before you package. | Partial static | Layout check for `tests/`. The `test` command runs the tests. |
| 21 | Validate before you package. Run `validate`, then `package`. | Static | `package` runs the validator and stops on any error. |
| 22 | Update the docs with each change. Update the help file and the extension docs when you change a command or a setting. | Review | No static check. |

## Route: brave_tui internal imports

Rule 11 forbids imports of the internal `brave` package. This route is the only exception.

- Route: `brave_tui` imports the internal `brave` package.
- Condition: the extension lives under `extensions/`.

Other extensions that import the `brave` package fail validation.

## Limits of the static checks

- **Rules 5, 12, and 13.** The checker reads only string literals. A value that is not a literal is not checked. `CliCommand` checks the name and summary when it creates the command.
- **Rule 9.** The check reads the folders under `src/`.
- **Rule 14.** The check reads only modules that declare a `CliCommand`.
- **Rule 19.** The check reads the extension source.
- **Rule 20.** The layout check requires the `tests/` folder. It does not require any test. The `test` command reports failing tests.

## Checklist before release

- [ ] Run `brave-core-sdk extension validate <folder>`. Confirm that it prints `valid:`.
- [ ] Run `brave-core-sdk extension test <folder>`. Confirm that it exits with `0`.
- [ ] Run `brave-core-sdk extension package <folder>`. Confirm that it writes `dist/<name>-<version>.zip`.
- [ ] Keep the screen package files from rule 9a.
- [ ] Update the help file so it describes every command and setting.
- [ ] Remove every secret value from `config.yaml` and from the help file.
