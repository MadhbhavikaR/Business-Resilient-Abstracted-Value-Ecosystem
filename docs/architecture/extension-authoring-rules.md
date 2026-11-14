# Extension authoring rules

Every BRAVE extension must follow these rules. This page is for extension authors.

The SDK checks most rules with `brave-core-sdk extension validate <folder>`. Some rules are checked at run time by the host. Some rules need a reviewer. Each rule states how it is enforced.

Enforcement labels:

- **Static**: the validator checks the rule before you package. `package` runs the same checks.
- **Partial static**: the validator checks part of the rule. The rest is checked at run time or by review.
- **Review**: a reviewer checks the rule. No tool checks it.

## Rules

| # | Rule | Enforcement | Enforced by |
|---|------|-------------|-------------|
| 1 | Declare the SDK range. Set `sdk` in `extension.yaml`, for example `">=0.1,<0.2"`. The range must include `0.1.2`. | Static | `sdk` check in the validator. |
| 2 | Keep one manifest file. Put `extension.yaml` at the folder root. | Static | Manifest discovery in the validator. |
| 3 | Use allowed manifest fields only. Do not add fields that are not in the table in [core-extensions.md](./core-extensions.md). | Static | Manifest schema checker. |
| 4 | Name the extension in lowercase. The name starts with a letter and uses only letters, digits, `_`, and `-`. | Static | Manifest schema checker (name pattern). |
| 5 | Match the names. The `name` in `extension.yaml` must equal the `name` passed to `super().__init__`. | Partial static | `EntryNameChecker`. A missing `name` keyword, or a name that is not a literal, is skipped. The host checks these at load time. |
| 6 | Provide the help file. Create `resources/help/README.md`. | Static | Layout check. |
| 7 | Describe every setting. Each default in `config.yaml` needs an `exact` entry under `settings_schema.descriptions`, or a `regex` pattern that matches it. | Static | `SettingsSchemaChecker`. |
| 8 | Remove stale descriptions. Delete each `exact` entry whose setting no longer exists, and each `regex` pattern that matches no setting. | Static | `SettingsSchemaChecker`. |
| 9 | Keep one Python package. Put the code in one package under `src/`. Do not put an `*.egg-info` folder in `src/`. | Partial static | `PackageNamespaceChecker`. It checks that each top-level name under `src/` matches the extension name, and it reports an `*.egg-info` folder. |
| 10 | Declare third-party imports. List each third-party package in `pyproject.toml`. | Static | `DependencyDeclarationChecker`. |
| 11 | Use only public SDK symbols. Do not import from internal modules of `brave`. | Static, with one route | `InternalImportChecker`. See [Route: brave_tui internal imports](#route-brave_tui-internal-imports). |
| 12 | Name commands with a clear form. Use lowercase names, and `:` to group related commands, for example `greet:hello`. | Partial static | `CommandDeclarationChecker` checks literal names. `CliCommand` also checks the name when it is created. |
| 13 | Give each command a summary. Set `summary` in each `CliCommand`. | Partial static | `CommandDeclarationChecker` checks literal summaries. `CliCommand` also checks the summary when it is created. |
| 14 | Return results, not print output. Return a `CliResult` from a command handler. | Partial static | `HandlerPrintChecker`. It checks modules that declare a `CliCommand`. |
| 15 | Use `CliResult.exit_code` for failures. Set `exit_code` to `1` when the command fails. | Review | No static check. See [Not verified on a live host](#not-verified-on-a-live-host). |
| 16 | Keep workflow inputs as a JSON object. Set `brave.inputs` to a JSON object text. A `default` key in `brave.inputSchema` is allowed. | Partial static | `WorkflowInputsChecker`. It checks the `brave.inputs` value in workflow files under `workflows/`. |
| 17 | List the published types. List each type in `output_types`, and make sure the code uses it. | Static | `OutputTypesChecker`. Each declared type must appear as a string literal in `src/`. |
| 18 | Do not hold secrets in settings. Store secrets with the secrets API. See [core-secrets.md](./core-secrets.md). | Static | `SecretSettingChecker`. It checks the leaf name of each setting in `config.yaml`. |
| 19 | Ask the user through the interaction API. Use `InteractionService` for questions. Do not read the terminal directly. See [core-interaction.md](./core-interaction.md). | Partial static | `TerminalReadChecker`. It flags `input(` and `sys.stdin` in extension code. |
| 20 | Write tests. Put tests in `tests/`. Run `test` before you package. | Partial static | Layout check for `tests/`. The `test` command runs the tests. |
| 21 | Validate before you package. Run `validate`, then `package`. | Static | `package` runs the validator and stops on any error. |
| 22 | Document each change. Update the help file and the extension docs when you change a command or a setting. | Review | No static check. |

## Route: brave_tui internal imports

Rule 11 forbids imports of the internal `brave` package. This route is the only exception. It is explicit. Do not add to it without a documented reason.

- Route: `brave_tui` may import `brave.*` internal modules.
- Condition: the extension lives under `extensions/` (foundational).
- Reason: TUI integration with the host shell.

Any other extension that imports `brave.*` fails validation.

## Limits of the static checks

- **Rule 5, rule 12, rule 13.** A value that is not a string literal is not checked. The `CliCommand` constructor and the host check the value at run time.
- **Rule 9.** The top-level folder name check uses the manifest name. The check does not read the built wheel.
- **Rule 14.** The check reads only modules that declare a `CliCommand`. It does not read helper modules that print.
- **Rule 16.** The check reads only the `brave.inputs` metadata value. It does not check the `brave.inputSchema` default.
- **Rule 19.** The check reads extension code only. It does not read SDK code. The SDK prompter for workflow inputs is allowed.
- **Rule 20.** The layout check requires the `tests/` folder. It does not require any test. The `test` command reports failing tests.

## Checklist before release

- [ ] `brave-core-sdk extension validate <folder>` prints `valid:`.
- [ ] `brave-core-sdk extension test <folder>` exits with `0`.
- [ ] `brave-core-sdk extension package <folder>` writes `dist/<name>-<version>.zip`.
- [ ] Every command appears in `brave exec --list`.
- [ ] The help file describes every command and setting.
- [ ] No secret value appears in `config.yaml` or in the help file.

## Not verified on a live host

These items need a run on a live host. The static checks do not cover them.

- Rule 5, the name match when the entry class gets its name from a base class. The host checks it at load time.
- Rule 15, the exit code path with a failing command. Run a failing command on a live host before release.
- Rule 22, the documentation update. A reviewer must confirm it.

