# Coding framework for BRAVE contributors

This page sets the rules and checks for changes to the BRAVE code.

## Summary

- Change the code in the folder that owns the behavior.
- Update the docs in the same change.
- Run the gates before you report that a change is done.

## Where the code lives

| Folder | Contents |
| --- | --- |
| `src/brave/` | The core runtime, the engine, and the extension loader. |
| `src/brave_core_sdk/` | The public core SDK. |
| `src/brave_tui_sdk/` | The public TUI SDK. |
| `src/brave_agents_sdk/` | The agents SDK. |
| `extensions/` | The first-party extensions. |
| `examples/extensions/` | Example extensions. |
| `packaging/` | The package definitions of the SDKs. |
| `bin/` | The launch, build, and install scripts. |

## Rules

1. Use `uv run --system-certs` for every Python command.
2. Declare Python dependencies only in `pyproject.toml` or in the extension `pyproject.toml`.
3. Use one class for each Python module.
4. Reuse existing code. Read the existing SDK before you add a helper or a new SDK.
5. Do not add a wrapper, shim, or compatibility layer. Do not keep old names alive.
6. Raise an explicit error when input is invalid.
7. Do not add `# noqa` comments. Fix the code.
8. Make surgical changes. Do not change unrelated files.
9. Do not edit files under `lib/tools/` unless the owner asks for the change.

## Gates

Run the smallest gate that covers your change. Run the full set before you report a finished change.

Run these commands from the repository root:

```bash
uv run --system-certs ruff check src tests extensions examples
uv run --system-certs ruff format --check src tests extensions examples
uv run --system-certs pytest -q
```

Run the build target for the SDK or packaging change:

```bash
./bin/build.sh --target core
```

Run the build target for an extension metadata or extension code change:

```bash
./bin/build.sh --target extensions
```

Run the build targets one at a time. Parallel runs write to the same `docs/sphinx/_build` folder.

A change is done when every gate for its scope passes.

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
