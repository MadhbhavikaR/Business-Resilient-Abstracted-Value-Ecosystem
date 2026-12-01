# BRAVE: Business Resilient Abstracted Value Ecosystem

BRAVE is a Python-based, extensible data management platform built around the foundational idea of providing easy and best user experience by abstracting the complexities behind the scenes.

BRAVE being an extendable platform with very generic foundation, capabilities are provided by independently developed extensions that communicate with other extensions to perform your work. The Engine discovers extensions, validates prerequisites, resolves dependencies, and executes them in dependency-safe order.

The TUI runs in hybrid interaction mode by default: keyboard and mouse are both supported.

Use slash commands from the command center. Typing `/` opens suggestions immediately. Use `Up/Down` to move through suggestions, `Tab` to insert, and press `Enter` to run.

## Project navigation

- Repository contract and quality gates: [AGENTS.md](AGENTS.md)
- Documentation map: [docs/README.md](docs/README.md)
- Execution specs and plans: [docs/specs/README.md](docs/specs/README.md)

## Design Philosophy

- Core: runtime, configuration, logging, extension lifecycle.
- Engine: orchestration, execution, workflows.
- CLI: built into BRAVE and always available.
- Extensions: all capabilities beyond the platform itself.
- Tests mirror source structure for clear ownership.

## Contributor First Step

Before making any change, read [AGENTS.md](./AGENTS.md). It defines the binding development contract, verification gates, and AGENTS hierarchy rules for this repository.

## Getting Started

Requires [uv](https://docs.astral.sh/uv/) on PATH.

```bash
uv sync --system-certs
uv sync --system-certs --extra auth                     # optional: Microsoft device-code login (msal)
./bin/brave-cli.sh                                      # start empty platform (no extensions)
./bin/brave.sh                                          # tui-only launcher with foundational stack
./bin/local-test.sh                                     # reset ~/.brave (keep config.yaml, .venv), install wheels from output/, ask about agentic support and harnesses, start TUI
./bin/local-test.sh --git output/brave-framework.json --git output/brave-marketplace.json   # install from the release catalogs through bin/install.sh, then start TUI
./bin/build.sh                                          # build extensions + core/sdk wheels
./bin/build.sh --target extensions                      # extensions only
./bin/build.sh --target core                            # brave-core-sdk + brave-tui-sdk + brave-tui-devtools-sdk + brave-core only
uv --system-certs run --no-project python bin/build-catalog.py   # write signed brave-framework.json and brave-marketplace.json into output/
uv run --system-certs pytest -q
```

`./bin/build.sh` runs prerequisite quality gates before producing wheels:
- `ruff check src tests extensions`
- `ruff format --check src tests extensions`
- `pytest -q`

### Publish a GitHub Wheel Release

Create and push a Semantic Version tag from a commit on `main`:

```bash
git switch main
git pull --ff-only
git tag v1.2.3
git push origin v1.2.3
```

The `Semantic Version Release` workflow validates tags in `vMAJOR.MINOR.PATCH` format. It also accepts SemVer prerelease and build metadata, such as `v1.2.3-rc.1` and `v1.2.3+build.42`. The workflow builds all core, SDK, and extension wheels, creates the signed framework and marketplace catalogs, and publishes them as assets on the matching GitHub Release. The tag must point to a commit on `main`.

Each wheel keeps the version declared by its own project metadata or extension manifest. The Git tag identifies the combined BRAVE release. It does not rewrite individual package versions.

### Install from GitHub Release Wheels

Use the installer to install the foundational/core BRAVE wheels. Choose the sources with flags. The installer tries the sources in the order you pass them:

```bash
./bin/install.sh                                   # --pypi (default): the package index
./bin/install.sh --git <catalog-url> --git <catalog-url>   # release catalog JSON files
./bin/install.sh --git output/brave-framework.json --git output/brave-marketplace.json   # local catalog files from the build
./bin/install.sh --local <folder-with-wheels>      # wheel files in one folder (cannot combine with other sources)
```

A `--git` value is a GitHub URL in `lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem`, or a local `.json` file. The GitHub form uses `https://github.com/...` or `git@github.com:OWNER/REPO.git/<path>`. A local file reads its wheels from the same folder. Each catalog must carry a valid HMAC signature, and each wheel must match its sha256. Order does not matter. The marketplace merges all recorded catalogs into one list. When two catalogs list the same name and version, the catalog with the newer signed `epoch` wins. Each version of an extension gets its own row. The HMAC key is public, so the signature checks integrity only. It does not prove who published the catalog.

The installer installs these wheel distributions into the selected interpreter:

- `brave-core`
- `brave-core-sdk`
- `brave-tui-sdk`
- `brave-tui-devtools-sdk`
- `brave-extension-brave-http-client`
- `brave-extension-brave-auth`
- `brave-extension-brave-tui`
- `brave-extension-brave-terminal`
- `brave-extension-brave-workflows`

The installer asks two questions when it runs in a terminal:

- Install agentic support (`brave-agents-sdk`)?
- Install the Copilot harness add-on (`brave-extension-brave-harness-copilot`)?
- Download the Copilot CLI runtime (only when the Copilot add-on is selected and the runtime is missing)?

Use `--agentic yes|no`, `--harness copilot`, and `--non-interactive` to skip the questions. The only accepted harness value is `copilot`. The answers are saved to `~/.brave/install-profile.json`. The installer finds the Copilot runtime. It downloads it only after you answer `y`. Without a terminal, or with `--non-interactive`, it does not download. It prints the exact fix step. See [bin/harness/](./bin/harness/).

The pi harness is not part of this installer. Install the pi harness from the BRAVE-Extensions repository (`harness-pi/`).

To remove those packages later:

```bash
./bin/uninstall.sh
```

You can override the target interpreter for both scripts with `--python /path/to/python`.

### Monorepo Core/SDK Wheels

BRAVE now publishes three distribution wheels from this monorepo:

- `brave-core-sdk`: public extension-facing contracts (`brave_core_sdk`) with no core implementation logic.
- `brave-tui-sdk`: public TUI SDK contracts (`brave_tui_sdk`) for extension integrations.
- `brave-tui-devtools-sdk`: optional TUI devtools contracts (`brave_tui_devtools_sdk`) for diagnostics tooling.
- `brave-core`: runtime implementation (`brave`) that depends on `brave-core-sdk`.

Extension repositories should depend on `brave-core-sdk` and import contracts from `brave_core_sdk`.

On first run BRAVE creates `~/.brave/` (mode 0700), including encrypted secret storage and managed key material.

Related docs: [config](docs/architecture/core-config.md), [secrets](docs/architecture/core-secrets.md), [workflow](docs/architecture/core-workflow.md), [engine](docs/architecture/engine.md), [foundational extensions](docs/architecture/foundational-extensions.md), [tui runtime](docs/architecture/tui.md), [sessions](docs/architecture/sessions.md), [extension authoring rules](docs/architecture/extension-authoring-rules.md), [brave core sdk reference](docs/architecture/brave-core-sdk-reference.md), [tui sdk reference](docs/architecture/tui-sdk-reference.md).
Documentation map: [docs/README.md](docs/README.md).
Execution specs: [docs/specs](docs/specs/README.md).

## Folder Structure

```txt
Business-Resilient-Abstracted-Value-Ecosystem/
├── README.md, AGENTS.md, pyproject.toml, uv.lock
├── bin/                  # brave.sh, brave-cli.sh, build.sh, local-test.sh├── packaging/            # wheel manifests for brave-core-sdk, brave-tui-sdk, brave-tui-devtools-sdk, brave-core
├── docs/architecture/    # architecture contracts
├── docs/specs/           # agent-oriented implementation plans and execution specs
├── todo/                 # tool-managed task memory
├── lib/tools/            # edit.py and todo.py
├── src/brave/            # core + engine + run entry point
├── src/brave_core_sdk/        # public SDK contracts for extension repositories
├── extensions/           # foundational extensions (brave-http-client, brave-auth, brave_tui)
├── tests/                # mirrors src/brave + extensions
├── output/               # generated distribution artifacts (extensions + core/sdk wheels)
└── examples/
    ├── README.md
    └── extensions/
        ├── component-playground/
        ├── inter-extension-communication-demo/
        └── workflow-dsl-demo/
```

## Extension Help Manuals

Every extension directory with `extension.yaml` must include `resources/help/README.md` as the manual index. For command-driven extensions, command manuals are markdown pages linked from that index and rendered in the TUI help popup.

Mandatory checks:

- `tests/extensions/test_help_docs.py` enforces help index presence for foundational and example extensions.
- `./bin/build.sh` fails if required help indexes are missing.

## Extension Developer CLI

Create, check, test, run, and package an extension with the `brave-core-sdk extension` commands. Follow the [quick start](docs/quick-start.md) from install to package. The minimal manifest needs only `name`, `version`, and `entry_point`. See [docs/architecture/extension-cli.md](docs/architecture/extension-cli.md). Run any extension command headless with `brave exec`.

```shell
brave-core-sdk extension init my-extension
cd my-extension
brave-core-sdk extension validate
brave-core-sdk extension test
brave extension run
brave-core-sdk extension package
```

The example [examples/extensions/minimal-extension](examples/extensions/minimal-extension) passes each step.

## SDK demo extensions for authors

Use the curated example suite in [examples/README.md](examples/README.md) to study:

- one-component-per-page playground patterns with strict validation
- split-pane workspace rendering (rendered UI vs implementation code)
- direct extension-to-extension capability invocation
- workflow DSL orchestration across extension capabilities
- command-driven navigation and user-guidance flows

Quick verification: run the end-to-end command script in [examples/README.md](examples/README.md#end-to-end-walkthrough-script).

## Architectural Boundary

```txt
Core
├── output bus
├── extension lifecycle
├── configuration loading
└── extension registry

Engine
├── dependency resolution
├── prerequisite validation
├── execution planning
└── workflow execution

CLI
└── default user interface

Extensions
├── capabilities
├── dependencies
├── prerequisites
├── workflow configuration
├── accepted input types
└── produced output types
```
