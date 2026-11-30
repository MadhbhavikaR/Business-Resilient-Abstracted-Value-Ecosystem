---
name: brave-extension-review
description: "Review a BRAVE extension in this repo against the required rules for CLI, command-center input and autocomplete, optional slash-command arguments and precedence, workflow capability, settings, tests, and docs. Use after building or changing an extension, or when asked to check whether an extension meets the requirements, before a merge or release."
---

# BRAVE Extension Review

Use this skill to check one extension against the requirements. It reports each check as pass, fail, unverified, or N/A. It does not change code. Use `brave-extension-build` to fix the findings.

## 1. Scope

1. Name the extension folder. Stop and ask if it is unclear.
2. Read the root `AGENTS.md` and the nearest child `AGENTS.md`.
3. Read `extension.yaml`, `config.yaml`, `pyproject.toml` when present, and `src/`.

## 2. Run the automatic checks

Run these from the repo root. Record each exit code and the first failing lines.

1. `brave-core-sdk extension validate <dir>`. This runs the manifest, layout, settings-schema, and SDK checks.
2. `brave-core-sdk extension test <dir>`. This runs the extension test suite.
3. From the repo root: `uv run --system-certs ruff check src tests extensions examples`
4. From the repo root: `uv run --system-certs pytest -q`
5. From the repo root when packaging or metadata changed: `./bin/build.sh --target extensions`. This builds every extension.

If a command fails because a package is missing, install it then. Do not install packages before a check fails.

## 3. Manual checks

Check each row. Use `grep` or `view` to find the evidence. Record the file and line.

### 3.1 Structure and manifest

| # | Check | Evidence |
|---|---|---|
| S1 | `extension.yaml` has `name`, `version` (quoted), `sdk`, `entry_point`, and `description`. | Manifest file. |
| S2 | `name` matches the folder name. | Manifest and folder. |
| S3 | `extension.yaml`, `config.yaml`, `resources/help/README.md`, `docs/README.md`, and `docs/api.md` exist. `pyproject.toml` exists when the extension imports a third-party package. | File list. |
| S4 | `pyproject.toml`, when present, lists third-party dependencies only. It never lists `brave_core_sdk`. A missing file is valid when every import is runtime-provided. | `pyproject.toml`. |
| S5 | Every `required_capabilities` entry is provided by a named extension, and that extension is in `dependencies`. | Manifest. |
| S6 | The root `bin/build.sh` supports `-h` and `--help`. Extensions have no `bin/` folder. | `grep -n "\-h\|--help" bin/build.sh`. |

### 3.2 CLI (required)

| # | Check | Evidence |
|---|---|---|
| C1 | `cli_commands(config)` returns at least one `CliCommand`. | Extension class. |
| C2 | Every input is a `CliParameter` with a description. Required inputs have `required=True`. | Parameter definitions. |
| C3 | Defaults and choices come from one source. Tests read that same source. | Code and tests. |
| C4 | CLI errors show a `fix:` line and return a non-zero exit code. | Handler code. |
| C6 | Every command name is `<group>:<verb>` or `<group>:<verb>:<object>`. Use colons only. Names contain no `/`, spaces, or hyphens. | `cli_commands(config)` and help page headings. |
| C5 | Stdin prompts run only in a declared interactive command. Every value that a flag or payload can supply is never prompted. Prompts use injectable read and write functions. | `grep -rn "input(" src`, command declaration, tests. |

### 3.3 Command-center input and autocomplete

Mark this section N/A when the extension has no TUI. Say so in the report.

| # | Check | Evidence |
|---|---|---|
| T1 | TUI calls use `services["tui.sdk"]`, with `.commands` and `.runtime`. | `provide_services`. |
| T2 | Every `register_*`, `open_input_form_popup`, and `show_bottom_panel` call uses `.runtime`. | `grep -rn "runtime\." src`. |
| T3 | Every slash command has a handler that takes `(app, args)`. | Command registration. |
| T4 | Each command with arguments has an autocomplete provider, through `register_completion_provider` or `register_prefix_completer`. A command that takes a path also uses the `local:` format and keeps only the file types the command accepts. | Registration code and provider tests. |
| T5 | Completers return only values the command accepts. | Completer code and tests. |
| T6 | Fixed-value fields use `dropdown`. True or false values use `checkbox`. Path fields use `directory`, or `text` when the host does not offer it. No field uses `select` or `switch`. | Field builder. |
| T7 | The extension loads when no TUI service exists. | Test with an empty services mapping. |

### 3.4 Optional parameters and precedence

| # | Check | Evidence |
|---|---|---|
| P1 | Slash command arguments are optional. A command with no arguments still opens its form. | Handler and tests. |
| P2 | Unknown, repeated, and malformed arguments show an error and do not open the form. | Tests. |
| P3 | Precedence is command-center argument, then CLI input or default, then settings. | Model code and tests. |
| P4 | A value outside a dropdown's settings options is an error. The form does not open. | Test. |

### 3.5 Workflow capability

Mark this section N/A when the extension provides no capability. Say so in the report.

The run-mode checks (W9 to W11) are target design. The repo does not yet read a `run_mode` field. Mark W9 to W11 Unverified when the code has no mode detection. Do not mark them Fail for this reason alone.

| # | Check | Evidence |
|---|---|---|
| W1 | Every name in `capabilities` is returned from `provide_services`. | Code and manifest. |
| W2 | The capability callable takes a `payload` dict and returns a result dict. | Callable. |
| W3 | The callable reuses the CLI validation. There is no second rule set. | Code. |
| W4 | The callable raises `ValueError` for caller input errors and `RuntimeError` for run failures, each with a `fix:` line. Each has a test. | Tests. |
| W5 | Workflow YAML has no side effects. Side effects are in the callable. | `workflows/` files. |
| W6 | Each workflow loads with `ServerlessWorkflowCatalog.load_from_directory`, and a test covers it. | Test. |
| W7 | Workflow inputs are declared in `brave.inputSchema` metadata. | Workflow metadata. |
| W8 | Payload delivery from the platform is not claimed as verified unless a live run confirmed it. | Docs. |
| W9 | A workflow declares its run mode: `tui`, `cli`, or `both`. The mode is detected at run start. | Workflow metadata and code. |
| W10 | In `cli` or `both` mode, each missing value is read from stdin once. A supplied value is never prompted. Missing values with no stdin fail with a `fix:` line. | Code and tests. |
| W11 | In TUI mode, each input step is one screen with Previous and Next. A fully automated TUI run ends with a mandatory summary screen. | Code, docs. |

### 3.6 Settings

| # | Check | Evidence |
|---|---|---|
| G1 | Each setting has a default. `config.yaml` declares `settings_schema.descriptions.exact` and `settings_schema.descriptions.regex`, and each key has a description. Keys are namespaced under `extensions.<name>.`. | `config.yaml`. |
| G2 | `on_initialize(config)` reads the settings. Bad types raise a clear error. | Code and tests. |
| G3 | Each default matches its CLI default. A test checks it. | Tests. |
| G4 | Option lists are in `config.yaml`, not in code. | Code. |

### 3.7 Errors, logging, and style

| # | Check | Evidence |
|---|---|---|
| E1 | No bare `except:` and no silent `pass` in an `except` block. | `grep -rn "except:" src` and `grep -rn -A1 "except" src`. |
| E2 | Each caught exception is handled or logged at the right level. | Code. |
| E3 | Errors name the failing input and a fix. | Messages. |
| E4 | Only comments that clarify code are present. | Code. |

### 3.8 Tests

| # | Check | Evidence |
|---|---|---|
| X1 | `tests/test_*.py` exists with `def test_` functions. | Test folder. |
| X2 | Tests use fakes for the TUI runtime and context. Tests do not call a live host. | Tests. |
| X3 | Tests cover the CLI, each form field kind, each precedence layer, each error, and the workflow callable. | Test names. |

### 3.9 Docs

| # | Check | Evidence |
|---|---|---|
| D1 | `docs/api.md` lists every command, argument, field, settings key, and capability. | Docs. |
| D2 | `docs/README.md` and `resources/help/README.md` describe setup and use. | Docs. |
| D3 | Repo docs use ASD-STE100 style: short sentences, one instruction per sentence, active voice, the same term for the same concept, and command form for required actions. | Docs. |
| D4 | Claims that a live host did not verify are marked unverified. | Docs. |
| D5 | Each command has its own page in `resources/help/`, listed in `resources/help/README.md`. Each page lists every input, every valid combination with its result, each error with its fix, and one example per input axis. The capability callable has the same page. | Help pages. |

## 4. Report

Write the report in this order:

1. **Summary:** the extension name, the commands run, and the exit codes.
2. **Findings table:**

| # | Check | Result | File | Lines | Fix |
|---|---|---|---|---|---|
| 1 | C3 | Fail | `src/.../cli.py` | 12-20 | Move defaults into one source. |

Result values are `Pass`, `Fail`, `Unverified`, or `N/A`.

3. **Not verified live:** each claim that needs a BRAVE host.
4. **Next step:** offer to fix the failures with `brave-extension-build`.

Do not report success while any check is `Fail`.
