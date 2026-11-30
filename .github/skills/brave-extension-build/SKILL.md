---
name: brave-extension-build
description: "Build a BRAVE extension in this repo with the required CLI, command-center input and autocomplete, optional slash-command arguments, workflow capability and payload support, settings, tests, and docs. Use when creating a new extension, or adding a command, form, argument, completer, or workflow capability to an existing one, or when another extension must call this one in a workflow."
---

# BRAVE Extension Build

Use this skill to create or change an extension under this repo. Pair it with
`brave-extension-review` before you report the work as done.

The rules in this skill apply to every extension. The root [AGENTS.md](../../../AGENTS.md) and the nearest child `AGENTS.md` still control. Repo paths in this skill are relative to the repo root.

Repo-wide rules that apply to every extension:

- One class per Python file.
- Use `uv --system-certs` for every Python command.
- Every extension directory that has `extension.yaml` must include `resources/help/README.md`.
- Do not change `lib/tools/` unless the user asks.
- Use Google-style docstrings on public code.

## 0. Prerequisite: one help page per command

Every command needs its own page in `resources/help/`. Do not create the command code before this page plan exists.

1. Create one page for each command. Name it `resources/help/<command>.md`. Add it to `resources/help/README.md`.
2. In each page, list every input. Give each input its name, type, default, choices, and whether it is required.
3. In each page, list every valid combination of values. Use a table with one row for each combination. Include the scope, choice, and checkbox values that change the output.
4. For each combination, state the result. Name the files or values produced.
5. For each invalid input, show the exact error text and the fix.
6. Add one runnable example for each axis of the input list. Mark any example that was not run as unverified.
7. Give the capability callable the same page. Show the payload keys, the result keys, and the errors.
8. If the list of combinations is too large to show, group the rows by axis. Say how the other axes multiply the count.

Write each page in ASD-STE100 style. Do not start code or form work until these pages exist.

## 1. Read before you edit

1. Read the root `AGENTS.md`, then the `AGENTS.md` in each folder you touch.
2. Read [extension-guide.md](../../../docs/architecture/extension-guide.md), [extension-authoring-rules.md](../../../docs/architecture/extension-authoring-rules.md), [core-extensions.md](../../../docs/architecture/core-extensions.md), and [extension-cli.md](../../../docs/architecture/extension-cli.md).
3. Read the nearest working example:
   - [component-playground](../../../examples/extensions/component-playground): CLI, TUI, and settings.
   - [brave-auth](../../../extensions/brave-auth): canonical required layout.
   - [workflow-dsl-demo](../../../examples/extensions/workflow-dsl-demo): workflows.
   - [inter-extension-communication-demo](../../../examples/extensions/inter-extension-communication-demo): shared capabilities.

## 2. Create the skeleton

1. Run `brave-core-sdk extension init -h`. Read the options. The `brave-core-sdk` wheel must be installed.
2. Run `brave-core-sdk extension init <name>`. The name uses lowercase letters, digits, `-`, and `_`. It must start with a letter.
3. Edit `extension.yaml`. Set `description` and `version` (quoted `MAJOR.MINOR.PATCH`).
4. Run `brave-core-sdk extension validate <dir>` before you continue.

The repo layout is defined in [core-extensions.md](../../../docs/architecture/core-extensions.md#plugin-layout-canonical). Every extension folder must contain:

- `extension.yaml`, `config.yaml`
- `pyproject.toml` when the extension imports a third-party package. Foundational extensions under `extensions/` may omit it.- `src/` with the entry module
- `resources/help/README.md`
- `docs/README.md`, `docs/api.md`
- `workflows/` (can be empty)
- `tests/test_*.py` with at least one `def test_` function

`brave-core-sdk extension validate` checks the layout, the manifest, the `sdk` range, and the entry point. `pyproject.toml` lists third-party packages only. Never list `brave_core_sdk` there. Do not add path-based wheel references. Runtime-provided packages (`textual`, `yaml`, `rich`, `cryptography`, `pyte`, and the BRAVE SDK packages) need no declaration.

Extensions have no `bin/` folder. The root [bin/build.sh](../../../bin/build.sh) builds every extension. Run `./bin/build.sh --target extensions` from the repo root. Do not add a build script to the extension.

Each extension that imports a third-party package has its own `pyproject.toml`. Use the existing `resources/help/README.md` and `docs/` files from the example as a model.

## 3. Manifest

Set these fields in `extension.yaml`:

| Field | Rule |
|---|---|
| `name` | Same as the folder name. Lowercase letters, digits, `-`, and `_`. Starts with a letter. |
| `version` | Quoted `MAJOR.MINOR.PATCH`. |
| `sdk` | Required PEP 440 range, for example `">=0.1,<0.2"`. `brave-core-sdk extension validate` checks it. |
| `description` | One-line summary. |
| `entry_point` | `module:ClassName`. The module is under `src/`. The class must build with no arguments. |
| `capabilities` | Names this extension provides, for example `myext.generate`. Use a dotted prefix that matches the extension. |
| `required_capabilities` | Names this extension calls. Always list them. Do not rely on load order. |
| `dependencies` | Every extension this one calls. Pin an exact version. Use `"name==version"` or the mapping form `{name, version, source}`. `source` is `pypi:`, `git:`, `local:`, or `zip:`. Prefer `pypi:` or `git:` in committed manifests. |

Reference: [brave-auth/extension.yaml](../../../extensions/brave-auth/extension.yaml) for dependency mapping. Do not add unknown manifest fields. The loader rejects them.

## 4. CLI (required)

Every extension must have a headless CLI.

- Return the commands from `cli_commands(config)` as `CliCommand` objects. Use `config` (the extension's settings section) to build command choices.
- Name every command `<group>:<verb>` or `<group>:<verb>:<object>`, for example `contracts:get`, `http:status`, or `agents:add:skill`. Use colons only. The name must not contain `/`, spaces, or hyphens.
- Run a command with `brave exec --extension <dir> <group:verb> [--flag value]`. Check its flags with `--help`.
- Use the same command and kind names in the CLI, the TUI, and workflow payloads.
- Share one execution path between the CLI and any workflow capability. Both call the same function.
- Raise `ValueError` with a `fix:` line for caller input errors. Raise `RuntimeError` with a `fix:` line for run failures. The CLI wrapper maps both to a non-zero exit code.
- Describe each input as a `CliParameter`. Set `required`, `default`, and `choices`.
- Accept `name=value` input. Mark required inputs as required.
- Put every default and choice in one place. Tests must read the same source.
- Print errors with a clear `fix:` line. Return a non-zero exit code on failure.
- Prompt on stdin only in a command that the extension declares interactive. Use the injectable `read` and `write` functions so tests do not call `input()`.
- Never prompt for a value that a flag, `name=value` argument, or payload supplies.
- When a required value is missing and stdin is not available, fail with a `fix:` line that names the flag.
- Shell scripts must support `-h` and `--help`.

Reference: `component_playground_cli.py` in [component-playground](../../../examples/extensions/component-playground/src/component_playground_cli.py). The CLI wrapper and the command registration in [component_playground.py](../../../examples/extensions/component-playground/src/component_playground.py) show the pattern.

## 5. Command-center input with autocomplete (required when the extension has a TUI)

Register the TUI parts in `provide_services(context)`. Read `context.services["tui.sdk"]`. Use its `.commands` and `.runtime`. Read the shape from [tui-sdk-reference.md](../../../docs/architecture/tui-sdk-reference.md). Do not assume an older key such as `tui`.

| Need | Call | Notes |
|---|---|---|
| Slash command | `commands.register(...)` | Handler gets `(app, args)`. |
| Argument autocomplete for a slash command | `runtime.register_completion_provider(provider)` | Provider has `complete(command_token, suffix_text)`. It runs after the command name and after each space. |
| Prefix autocomplete | `runtime.register_prefix_completer(prefix, completer)` | Use for `prefix:value` input. |
| Form popup | `runtime.open_input_form_popup(schema, on_done=...)` | Schema fields: `name`, `label`, `kind`, `value`, `required`, `options`. |
| Message | `runtime.show_bottom_panel(title, text)` | Use it for errors. |

Rules:

- Call every `runtime.*` method on `.runtime`. Calling it on `.sdk` fails at load time, and one failure stops the whole extension.
- Use the completer to return only values that the command accepts.
- Use these form field kinds: `text`, `dropdown`, `checkbox`, `number`, `textarea`, and `directory`. Use `dropdown` for every value with a fixed list. Use `checkbox` for every `true`/`false` value. The renderer in [input_form](../../../extensions/brave_tui/src/brave_tui/tui_dashboard/workspace/components/input_form/) reads these kinds. An unknown kind raises an error. Do not use `select` or `switch`.
- Keep widget structure and labels in BSML under `src/<screen_name>/`. Keep styles in `resources/**/*.tcss`. Prefix every CSS selector with the extension name. See [extension-authoring-rules.md](../../../docs/architecture/extension-authoring-rules.md#10-extension-css-contract-mandatory).
- Put `directory` only where a path is expected. Do not claim path autocomplete until a live host confirms it.
- Give every slash command with arguments a completion provider. Use `register_completion_provider` for slash-command arguments.
- A slash command that takes a file or folder path uses `local:` items in the command-center format. Use `LocalPathCompletionProvider` from `brave_core_sdk`, then keep only the folders and file types the command accepts. Accept a plain path too, so the command still works without the prefix. The handler strips `local:`.
- Use `register_prefix_completer` only for a `prefix:value` input. Skip it when the extension has no such input, and say so in the docs.
- Keep the TUI code behind a check. The extension must still load when no TUI exists.

Reference: `register` in [component_playground.py](../../../examples/extensions/component-playground/src/component_playground.py). It calls `self._sdk.commands.register(...)` and `self._sdk.runtime.*`.

## 6. Optional parameters on slash commands

Slash commands take optional `name=value` arguments. A user can skip each one.

- Parse with one function, for example `parse_form_arguments`. Accept a list or a shell-quoted string. This is a target design. The repo has no shared parser yet, so put it in the extension and test it.
- Reject unknown names, repeated names, bad tokens, and unclosed quotes with `ValueError`.
- Show the error in the bottom panel. Do not open the popup.

Precedence, highest first. Use it for every default and dropdown value:

1. Command-center argument.
2. CLI input or CLI default.
3. Settings from `config.yaml`, through `on_initialize(config)`.

A value outside the options from settings is an error. Reject it and do not open the popup. The settings options have the final say.

Reference: no shared helper exists in the repo yet. Build the parser in the extension and test it. Keep the `ValueError` rule above.

## 7. Data sharing between extensions (workflow capability)

A workflow does not call a slash command. A workflow step calls a **capability** with a **payload**. The payload is the only data path from one extension to another. Do not share data through files, globals, or the settings of another extension.

### 7.1 Data contract (provider)

1. Name the capability with a dotted prefix, for example `myext.generate`. Add it to `capabilities` in `extension.yaml`.
2. Accept one `payload` argument. It is a `dict`.
3. Use only JSON-safe values in the payload: `str`, `int`, `float`, `bool`, `None`, and lists or dicts of these.
4. Use the `CliParameter` names as keys. Use the same defaults, choices, and required rules as the CLI.
5. Pass large data by reference. Send a file path or an ID. Do not send file contents in the payload.
6. Return a `dict` result. Use the same keys in every call. Put the error text in the result only when the caller can act on it.
7. Raise `ValueError` for bad input. Name the bad key and the fix. Do not return a partial result.
8. Call the same validation function that the CLI uses. Do not write a second set of rules.
9. Keep side effects in the callable. Do not put them in the workflow YAML.

### 7.2 Registration (provider)

1. Build the callable in `provide_services(context)`.
2. Return it in the mapping that `provide_services` returns. Use the capability name as the key.
3. Keep the callable free of TUI objects. A workflow must run with no TUI.

### 7.3 Consumer (another extension)

1. Add the provider to `dependencies` as `name==version`. Use the exact version.
2. Add the capability name to `required_capabilities`.
3. Declare the workflow step in a file under `workflows/`. Use Serverless Workflow 0.8 with an operation state and a `functionRef`. Set `functionRef.refName` to the capability name. Set `functionRef.arguments` to the payload, with keys that match the provider's `CliParameter` names. The SDK loader rejects a `capability` or `payload` key under an action (tested with `ServerlessWorkflowCatalog.load_from_directory`). The platform's mapping from `refName` to a capability is unverified.
4. Declare the workflow inputs in `brave.inputSchema` metadata. Use JSON text.
5. Read the capability from `context.services` at run time. Fail with a clear message when it is `None`. Do not continue with a missing capability.
6. Pass the step result to the next step. Read only the keys listed in the provider's `docs/api.md`.

### 7.4 Required tests

- Provider: the callable accepts a valid payload and returns the documented keys.
- Provider: each bad payload raises `ValueError` with the key name.
- Provider: the callable runs with no TUI service.
- Consumer: `ServerlessWorkflowCatalog.load_from_directory` loads the workflow.
- Consumer: a missing capability fails with a clear message.

### 7.5 Documentation

- In the provider `docs/api.md`, list each capability, its payload keys, types, defaults, and result keys.
- In the consumer `docs/api.md`, list each provider it needs and the exact version.

### 7.6 Unverified

These points are not confirmed by a live run. Mark them unverified in any report:

- How the platform passes a payload to a provider callable at run time. The SDK helper passes `capability_invoker=None`. The platform code is not in this repo.
- Whether a step result is returned to the consumer as the provider's result dict unchanged.
- Whether the platform checks the `dependencies` version range before it runs a step.

### 7.7 Run modes for a workflow (target design)

The repo does not yet read a `run_mode` field. The CLI detects a TTY today ([extension-cli.md](../../../docs/architecture/extension-cli.md)). Treat the steps below as the target design. Confirm the current behaviour before you rely on it.

A workflow runs in TUI mode or CLI mode. The developer sets the mode in the workflow metadata:
`tui`, `cli`, or `both`. The default is `both`.

1. Detect the mode at run start. Use TUI mode when the `tui.sdk` service is present. Otherwise use CLI mode.
2. Refuse a run when the detected mode is not allowed. Fail with a `fix:` line.
3. For each input step, use the supplied value when one exists. Ask only for a missing value.
4. CLI mode: read each missing value from stdin, one prompt at a time. Show the question, the choices, and the default.
5. TUI mode: show one screen for each input step. Pre-fill the supplied values. The user edits them and clicks Previous or Next.
6. TUI mode, every run: the summary screen is the last screen. It appears after the last step finishes. A fully automated run shows only this screen. The summary lists each step, its inputs, its result, and any error.


Screen navigation (Previous and Next) depends on TUI SDK support that is not verified live. Mark it unverified in the docs.

## 8. Settings

- Declare every setting in `config.yaml` with a default. Use `settings_schema.descriptions.exact` and `settings_schema.descriptions.regex` for the description of each key. Use `regex: {}` when no pattern is needed. Keys are namespaced under `extensions.<name>.` at run time ([core-config.md](../../../docs/architecture/core-config.md)).
- Read settings in `on_initialize(config)`. Accept a mapping. Reject bad types with a clear error.
- Add a test that every default matches the CLI default.
- Put every option list in `config.yaml`. Do not hard-code it in code.
- `brave-core-sdk extension validate` fails when a default has no description or a description key is stale.

## 9. Errors and logging

- Handle each exception or log it at the right level. Do not use a bare `except`.
- Raise explicit errors. Do not fall back silently.
- Name the failing input and the fix in each error message.

## 10. Tests

- Put tests in `tests/test_*.py`.
- Use fake objects for the TUI runtime, the context, and the capability caller. Do not call a live host in unit tests.
- Run `uv run --system-certs pytest -q <extension>/tests` from the repo root. Run `brave-core-sdk extension test <dir>` for the extension suite.
- Cover the CLI, each form field kind, each precedence layer, each error, and the workflow callable.

## 11. Docs

- `docs/api.md`: every command, argument, field, settings key, and capability.
- `docs/README.md`: the extension overview and setup.
- `resources/help/README.md`: the user help text. Each command has its own page. See section 0.
- `README.md`: keep it short. Put the detail in `docs/`.
- TUI screens: before you write BSML markup, read [tui-component-catalog.md](../../../docs/architecture/tui-component-catalog.md). Use only the attributes and values listed there. Check the result with [tui-screenshot](../tui-screenshot/SKILL.md) when layout matters.
- Write repo docs in ASD-STE100 style: short sentences, one instruction per sentence, active voice, the same term for the same concept, and command form for required actions.
- Mark anything you did not verify live as unverified.

## 12. Verify

Run the smallest checks that cover the change. These are the repo gates from [extension-authoring-rules.md](../../../docs/architecture/extension-authoring-rules.md#8-validation-gates):

1. `brave-core-sdk extension validate <dir>`: manifest, `sdk` range, entry point, layout, and settings schema.
2. `uv run --system-certs ruff check src tests extensions examples`
3. `uv run --system-certs pytest -q`
4. `./bin/build.sh --target extensions` when you change packaging or extension metadata. This builds every extension. Use `--target core` when you change SDK or packaging code.

Then run `brave-extension-review`.

## 13. Known limits

- **Argument autocomplete for slash commands with `name=value` input.** Verified by unit tests only. A live host must confirm that the command center shows it, like `/login`.
- The command center does not confirm live path autocomplete or the `directory` field. The `checkbox` kind is also unverified on a live host. If the host does not render it, use a `dropdown` with `true`/`false`.
- Path suggestions for `local:` items use `LocalPathCompletionProvider`. They are verified by unit tests only. A live host must confirm them.
- The host clips the form buttons when the form is long. The extension cannot fix this. See the framework learnings file in `specs/`.
- Workflow payload delivery is unverified (see section 7.6).
- Workflow Previous and Next navigation in TUI mode is unverified (see section 7.7).
- Run a live BRAVE host check before you claim a UI feature works.

## 14. Learnings

Write `specs/` learnings only when the user asks. Use the `learnings-spec` skill.
