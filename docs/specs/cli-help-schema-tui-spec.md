# CLI Help Schema and TUI Extension Spec (cli_tui)

## 1. Quick start

| Item | Value |
|---|---|
| Goal | Turn a CLI tool's `--help` output into a reviewed YAML spec, then show that spec as a TUI form. |
| Status | `planned` |
| Date | 2026-11-03 |
| Location | `extensions/cli_tui/` (first-party BRAVE extension; planned, not yet created. Task T6 creates it.) |
| First target | `vim` (`vim --help`, VIM 9.1) |
| Spec format | `cli-spec` version `0.1` (YAML, validated by JSON Schema) |

### Scope

In scope:
- Probe a tool with `--help` and capture the text.
- Parse the text into a `cli-spec` YAML file.
- Validate spec files against a JSON Schema.
- Show the spec in TUI screens. Build a command-line string for preview.

Out of scope:
- Running the tool or the built command line from the TUI. Execution is `NA`.
- Parsing Click or argparse objects. Trogon-style introspection is not used.
- Integration with the BRAVE session or workflow engine in v0.1.

### Required checks (gate)

```bash
uv run --system-certs ruff check src tests extensions examples
uv run --system-certs pytest -q
```

Also run `brave-core-sdk extension validate` on `extensions/cli_tui` before merge. Run `./bin/build.sh` to check BSML files.

---

## 2. Mandatory constraints

Rules in this section apply to every task in section 6.

### Spec format

- MUST use `spec_version: "0.1"` in every spec file.
- MUST NOT store timestamps, hostnames, or user paths in a spec file. The same help text MUST produce the same spec bytes.
- MUST keep entries in source order from the help text. MUST NOT sort them by name.
- MUST give every option entry a unique `id`.
- MUST allow two entries with the same flag only when their `value.kind` differs or their `context` differs. Example: `-s` (silent) and `-s <scriptin>`.
- MUST load YAML with `yaml.safe_load`. MUST NOT load YAML with unsafe loaders.
- MUST validate a spec against the JSON Schema before the TUI shows it.

### Help parsing

- MUST run the probe as an argument list. MUST NOT use a shell.
- MUST set a timeout on the probe. The default is 5 seconds.
- MUST cap captured output. The default is 200 000 bytes.
- MUST NOT guess a meaning for a line that the parser cannot classify. MUST record a diagnostic with the line number instead. (No silent fallback.)
- MUST mark a generated spec as `review.status: draft` until a person reviews it.
- MUST NOT change `review.status` to `reviewed` in code. A person edits the file.

### BRAVE integration

- MUST follow the required layout in [extensions/AGENTS.md](../../extensions/AGENTS.md) and [extension-authoring-rules.md](../architecture/extension-authoring-rules.md).
- MUST pin dependency versions exactly.
- MUST reach the TUI only through `context.services["tui.sdk"]`. MUST NOT import Textual in extension business logic.
- MUST keep spec parsing and file I/O out of the screen code.
- MUST keep one class per Python file.
- MUST put screen assets (`.bsml`, `.tcss`) only in the screen family directory.
- MUST add a `settings_schema.descriptions` entry for every key in `config.yaml`.
- MUST include `resources/help/README.md` and at least one linked help page.

---

## 3. Spec file format (`cli-spec` 0.1)

### 3.1 Top-level fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | string | yes | Must be `"0.1"`. |
| `tool` | mapping | yes | `name` (string), `help_flags` (list, default `["-h", "--help"]`), `version_flags` (list, optional). |
| `review` | mapping | yes | `status` is `draft` or `reviewed`. |
| `usage` | list | yes | One entry per usage line. Order is source order. |
| `groups` | list | no | Section titles used by the form. Each has `id` and `title`. |
| `options` | list | no | Option entries. See 3.2. |
| `operands` | list | no | Positional inputs. See 3.4. |
| `diagnostics` | list | no | Parser messages. Empty for a clean parse. Written by the generator only. |

### 3.2 Option entry

| Field | Type | Required | Meaning |
|---|---|---|---|
| `id` | string | yes | Unique within the file. Lowercase, digits, `-`. |
| `flags` | list of strings | yes | Each flag as written in help, for example `-R`, `--cmd`, `+`. |
| `group` | string | no | Must match a `groups[].id`. |
| `summary` | string | yes | One line from the help text. |
| `value` | mapping | no | Omit for a flag with no value. See 3.3. |
| `context` | string | no | Mode name, if the help text states one. Filled by review. |
| `repeatable` | bool | no | Default `false`. |
| `notes` | string | no | Extra text from the help text. |

### 3.3 Value kinds

| `value.kind` | Syntax in help | Example |
|---|---|---|
| `none` | No value | `-R` |
| `required` | Value is the next argument | `-T <terminal>` |
| `optional_attached` | Value is optional and attached with no space | `-p[N]` |
| `required_attached` | Value is required and attached with no space | `+<lnum>` |

`value.names` lists the placeholder names in order. For `-V[N][fname]`, `names` is `[N, fname]` and `kind` is `optional_attached`.

### 3.4 Operand entry and usage entry

- Operand: `name`, `kind` (`file`, `text`, `tag`, or `other`), `multiple` (bool), `optional` (bool).
- Usage: `pattern` (string, same notation as POSIX synopsis), `summary` (string).

### 3.5 Example (vim, excerpt)

```yaml
spec_version: "0.1"
tool:
  name: vim
  help_flags: ["-h", "--help"]
  version_flags: ["--version"]
review:
  status: draft
usage:
  - pattern: "[arguments] [file ..]"
    summary: edit specified file(s)
  - pattern: "[arguments] -"
    summary: read text from stdin
groups:
  - id: modes
    title: Modes
  - id: scripting
    title: Scripting
options:
  - id: readonly
    flags: ["-R"]
    group: modes
    summary: Readonly mode (like "view")
  - id: verbose
    flags: ["-V"]
    group: modes
    summary: Be verbose [level N] [log messages to fname]
    value: { kind: optional_attached, names: [N, fname] }
  - id: silent-batch
    flags: ["-s"]
    group: scripting
    summary: Silent (batch) mode (only for "ex")
  - id: script-in
    flags: ["-s"]
    group: scripting
    summary: Read Normal mode commands from file <scriptin>
    value: { kind: required, names: [scriptin] }
  - id: help
    flags: ["-h", "--help"]
    summary: Print Help (this message) and exit
diagnostics: []
```

### 3.6 JSON Schema

- Path: `extensions/cli_tui/resources/schema/cli-spec-0.1.schema.json`.
- Draft: JSON Schema 2020-12.
- Every object sets `additionalProperties: false`, so typos fail.

---

## 4. Help parser (generator)

### 4.1 Pipeline

| Stage | Input | Output |
|---|---|---|
| 1. Probe | Tool name, help flag | Raw text, exit code, or error |
| 2. Section split | Raw text | Usage block, named sections (`Arguments:`, `Options:`) |
| 3. Line classify | Each non-empty line | Usage, option, operand, group title, continuation, or unknown |
| 4. Entry build | Classified lines | Option, usage, and operand entries |
| 5. Validate | Spec object | JSON Schema result. Errors fail the run. |
| 6. Emit | Spec object | Deterministic YAML with `review.status: draft` |

### 4.2 Probe rules

- Run `[tool, help_flag]` with `subprocess.run` and `shell=False`.
- Use a minimal environment. Set no `PATH` changes.
- On timeout, kill the process and return a diagnostic.
- Read `stdout` and `stderr`. Use the one that holds the help text. Record which one.
- Exit code is recorded. A non-zero exit is a warning, not a failure, because some tools print help and exit 1.

### 4.3 Line rules

- A line in a section that starts with `-` or `+` is an option line.
- Flags and value text are split on the first run of two or more spaces.
- Brackets `[ ]` mark optional values. Angle brackets `< >` mark placeholders.
- A line that is indented more than the option line is a continuation of the previous summary.
- A line that does not match any rule is an `unknown` line. It adds a diagnostic. It is not dropped.

### 4.4 Vim mapping (test fixture)

| Help line | Spec result |
|---|---|
| `-R  Readonly mode (like "view")` | `flags: [-R]`, no value |
| `-V[N][fname]  Be verbose [level N] [log messages to fname]` | `flags: [-V]`, `optional_attached`, names `[N, fname]` |
| `-s  Silent (batch) mode (only for "ex")` | `flags: [-s]`, no value |
| `-s <scriptin>  Read Normal mode commands from file <scriptin>` | `flags: [-s]`, `required`, names `[scriptin]` |
| `-r  List swap files and exit` | `flags: [-r]`, no value |
| `-r (with file name)  Recover crashed session` | `flags: [-r]`, no value, `notes` holds "(with file name)" |
| `-h  or  --help  Print Help (this message) and exit` | `flags: [-h, --help]` |
| `-T <terminal>  Set terminal type to <terminal>` | `flags: [-T]`, `required`, names `[terminal]` |
| `+<lnum>  Start at line <lnum>` | `flags: [+]`, `required_attached`, names `[lnum]` |
| `--startuptime <file>  Write startup timing messages to <file>` | `flags: [--startuptime]`, `required`, names `[file]` |
| `-p[N]  Open N tab pages (default: one for each file)` | `flags: [-p]`, `optional_attached`, names `[N]` |

The fixture file holds the full `vim --help` text. Tests run the parser on the fixture. Tests do not run `vim`.

---

## 5. BRAVE integration

### 5.1 Extension layout

```text
extensions/cli_tui/
  extension.yaml
  config.yaml
  AGENTS.md
  src/
    cli_tui/                  # package: models/, parser/, services/, sdk/, workspace/
    cli_spec_screens/         # screen family
      cli_spec_screens.bsml
      cli_spec_screens.tcss
  resources/
    schema/cli-spec-0.1.schema.json
    help/README.md
    help/*.md
  docs/README.md
  tests/extensions/cli_tui/   # mirrors src modules
  workflows/
  fixtures/vim-help.txt       # captured vim --help output
```

The package name `cli_tui` is extension-scoped. It does not clash with `brave_tui`.

### 5.2 Manifest sketch (`extension.yaml`)

```yaml
name: cli_tui
description: Turn CLI help text into a reviewed spec and show it as a TUI form.
version: "0.1.0"
entry_point: cli_tui.extension:CliTuiExtension
capabilities:
  - cli_spec
dependencies:
  - brave_tui==0.1.0
required_capabilities:
  - tui
```

The exact `entry_point` and `sdk` fields must match the current manifest schema. Confirm them with `brave-core-sdk extension validate --help` before writing the file.

### 5.3 Settings (`config.yaml`)

| Key | Default | Meaning |
|---|---|---|
| `home_root` | `~/.brave/cli-specs` | Folder for generated spec files. |
| `probe_timeout_seconds` | `5` | Timeout for the help probe. |
| `max_help_bytes` | `200000` | Output cap for the help probe. |

Each key needs a `settings_schema.descriptions.exact` entry.

### 5.4 Classes (one class per file)

| Role | Class (proposed) | Responsibility |
|---|---|---|
| `models/` | `CliSpec`, `CliOption`, `CliValue`, `CliOperand`, `CliUsage`, `CliGroup`, `CliDiagnostic` | Stable data contracts. Frozen dataclasses. |
| `services/` | `HelpProbe`, `SpecLoader`, `SpecWriter`, `SpecValidator` | Process run, YAML and JSON Schema I/O. |
| `parser/` | `HelpSectionSplitter`, `HelpLineClassifier`, `OptionLineParser`, `UsageLineParser`, `HelpSpecBuilder` | Help text to spec. No I/O. |
| `sdk/` | `CliSpecSdkRegistrar` | Registers commands and surfaces with `tui.sdk`. |
| `workspace/` | `SpecPickerPresenter`, `OptionFormPresenter`, `CommandPreviewPresenter`, `DiagnosticsPresenter` | Maps spec data to screen view models. |

### 5.5 Commands (proposed names)

| Command | Purpose |
|---|---|
| `/cli:import <tool>` | Probe `<tool> --help`, build a draft spec, save it under `home_root`. |
| `/cli:open <spec-file>` | Load and validate a spec, then open the screens. |
| `/cli:validate <spec-file>` | Run the JSON Schema check and print errors. |

### 5.6 Screens (from the help structure)

| Screen | Source in spec | Content |
|---|---|---|
| Usage picker | `usage[]` | One row per usage pattern. Chooses the mode for the other screens. |
| Option form | `options[]`, `groups[]` | One section per group. Flags as labels, values as inputs. Choices where known. |
| Operand form | `operands[]` | Files and text inputs. Repeats if `multiple`. |
| Command preview | Form values | Read-only string. Built from the flags. Not run. |
| Diagnostics | `diagnostics[]` | Lists unknown lines and their line numbers. |

The screens use `tui.sdk` surfaces. Layout is in `cli_spec_screens.bsml` and `.tcss`.

### 5.7 Security

- Spec files are data. The loader never executes code from them.
- The probe runs only the tool name the user gives. The tool name is checked against `^[A-Za-z0-9._-]+$`.
- Generated files go only under `home_root`.

---

## 6. Task plan

Status values: `planned | in_progress | done | blocked`.

| ID | Task | Depends on | Status | Verification |
|---|---|---|---|---|
| T1 | Write JSON Schema `cli-spec-0.1` and the frozen model classes | none | planned | Schema accepts the section 3.5 example and rejects an unknown key. |
| T2 | Implement `HelpProbe` (argument list, timeout, cap) | none | planned | Test with a local script that prints help and sleeps. |
| T3 | Implement the parser stages in section 4.1 | T1 | planned | Golden test on `fixtures/vim-help.txt` matches section 4.4. |
| T4 | Implement `SpecLoader` and `SpecWriter` (deterministic YAML) | T1 | planned | Two runs on the same input give identical bytes. |
| T5 | Add the vim fixture and golden spec file | T3, T4 | planned | Full pytest run passes. |
| T6 | Scaffold extension, `config.yaml`, `resources/help/`, `docs/README.md` | none | planned | `brave-core-sdk extension validate extensions/cli_tui` passes. |
| T7 | Build screens and `tui.sdk` registration | T4, T6 | planned | Screen run on the vim spec. `./bin/build.sh` BSML check passes. |
| T8 | Update docs and index links | T1–T7 | planned | Links resolve (see section 7). |

Dependency rules:
- T1, T2, and T6 can run in parallel.
- T3 needs T1 only. T3 does not need the probe to run.
- Do not start T7 before T4 and T6 are `done`.

---

## 7. Verification

For each task:
- Run the gate in section 1.
- Record the command and the result in section 9.

For docs:

```bash
rg -n "cli-help-schema-tui-spec|cli_tui" docs README.md extensions
```

The index in [README.md](./README.md) must link this file.

---

## 8. Risks and rollback

| Risk | Control |
|---|---|
| Help text format changes between tool versions | `tool.version_flags` is recorded. A new version makes a new draft. Old specs stay as they are. |
| Parser misreads a line | Unknown lines become diagnostics. Review changes `draft` to `reviewed`. |
| Two options share a flag | Entries stay separate. Each needs a distinct `value.kind` or `context`. |
| Probe hangs or prints too much | Timeout and byte cap (section 2). |
| Spec drifts from code | Gate runs the golden test. Spec changes go in the same commit. |

Rollback: remove `extensions/cli_tui/` and this spec link from the index. No other runtime depends on it.

---

## 9. Evidence log

| Date | Task | Command | Result |
|---|---|---|---|
| — | — | — | No evidence yet. All tasks are `planned`. |

---

## 10. Decisions still open

1. Confirm the extension name `cli_tui` and the spec location.
2. Confirm the command names in section 5.5.
3. Confirm the exact manifest fields after `brave-core-sdk extension validate --help`.
4. Confirm whether the first release includes the screens or only `/cli:import` and `/cli:validate`.
