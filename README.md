# BRAVE — Business Resilient Abstracted Value Ecosystem

BRAVE is an extensible Python platform for running tools, services, and workflows through one command-line and terminal interface.

BRAVE keeps its core runtime separate from its extensions. The core starts extensions, checks their dependencies, and makes their services available to other extensions. Extensions add features such as authentication, HTTP requests, workflows, and the interactive terminal interface.

## Get started

- **Install a published release:** follow the [installation guide](docs/installing.md).
- **Run from a repository checkout:** follow the [quick start](docs/quick-start.md).
- **Build an extension:** follow the [extension development guide](docs/architecture/extension-guide.md).

## Documentation

| If you want to… | Read |
|---|---|
| Install or remove BRAVE | [Installation guide](docs/installing.md) |
| Publish a release | [Release guide](docs/releases.md) |
| Understand the platform | [Documentation map](docs/README.md) |
| Build or validate an extension | [Extension guide](docs/architecture/extension-guide.md) |
| Browse first-party extensions | [Extension catalogue](extensions/README.md) |
| Study working examples | [Examples](examples/README.md) |

## Development

Install the project dependencies and start the terminal interface:

```bash
uv sync --system-certs
./bin/brave.sh
```

Start the command-line host without the terminal interface:

```bash
./bin/brave-cli.sh
```

Run the test suite:

```bash
uv run --system-certs pytest -q
```

Read [AGENTS.md](./AGENTS.md) before changing the repository. It contains the instructions and verification requirements for coding agents.

## Repository layout

- `src/`: core runtime and public SDK packages.
- `extensions/`: first-party extensions.
- `examples/extensions/`: example extensions.
- `packaging/`: wheel package definitions.
- `bin/`: launch, build, install, and uninstall scripts.
- `docs/`: human documentation, architecture references, and decisions.
- `tests/`: automated tests.
