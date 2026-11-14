# Coding framework for BRAVE contributors

This page explains how to change the BRAVE code. It lists the rules, the checks, and the documents to update.

## Summary

- Change the code in the folder that owns the behavior.
- Update the docs in the same change.
- Run the checks before you report that a change is done.

## Where the code lives

| Folder | Contents |
| --- | --- |
| `src/brave/` | The core runtime, the engine, and the extension loader. |
| `src/brave_core_sdk/` | The public core SDK. |
| `src/brave_tui_sdk/` | The public TUI SDK. |
| `src/brave_agents_sdk/` | The harness SDK. |
| `extensions/` | The first-party extensions. |
| `examples/extensions/` | Example extensions. `component-playground` is the template. |
| `packaging/` | The package definitions of the SDKs. |
| `bin/` | The launch, build, and install scripts. |

## Rules

1. Use one class for each Python file.
2. Use `uv run --system-certs` for every Python command.
3. Reuse existing code before you add a new class or a new module.
4. Keep the public SDK names stable. Document each change of a public name.
5. Do not change files under `lib/tools/` unless the owner asks for the change.

## Checks

Run these commands from the repository root:

```bash
uv run --system-certs ruff check src tests extensions examples
uv run --system-certs pytest -q
```

Run the build script when you change the SDK or the packaging:

```bash
./bin/build.sh --target core
```

A change is not done until both checks pass.

## Documents to update

| When you change | Update |
| --- | --- |
| The extension manifest or the layout | [core-extensions.md](./core-extensions.md) |
| The SDK surface | [brave-core-sdk-reference.md](./brave-core-sdk-reference.md) |
| The engine or the lifecycle | [engine.md](./engine.md) |
| The bus | [core-bus.md](./core-bus.md) |
| A foundational extension | [foundational-extensions.md](./foundational-extensions.md) |
| The repository tree | [repository-architecture.md](./repository-architecture.md) |
| The index | [../README.md](../README.md) |

## Not verified on a live host

- The commands in this page were run in the repository. The build script was not run for this page.
