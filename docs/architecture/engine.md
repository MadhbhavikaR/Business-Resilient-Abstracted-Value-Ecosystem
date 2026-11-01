# Engine

The engine executes discovered extensions against the resolved platform config. It owns the shared bus, drives the extension lifecycle (load -> initialize with the extension's own config section -> activate), and collects extension outputs on a single results channel. Code lives in `src/brave/engine/` with tests mirrored under `tests/engine/`.

## Components

| Module | Class / constant | Responsibility |
| --- | --- | --- |
| `context.py` | `EngineContext` | Frozen handle passed to `run`: extension `name`, resolved platform `config`, shared `bus`, and optional `services` registry |
| `engine.py` | `Engine`, `RESULTS_CHANNEL` | Dependency-ordered `start(registry)`, `run()`, `stop()`; publishes outputs on `results`; installs centralized logging |
| `logging_setup.py` | `configure_logging` | Central stdlib logging setup, idempotent across repeated calls |
| `services.py` | `ServiceRegistry` | Named service objects shared between extensions (duplicate names raise `ValueError`) |

The CLI entry point `src/brave/run.py` (`brave` via `uv run --system-certs brave`) routes orchestration through `AppRunner` directly, and the module entrypoint invokes that runner (`bin/brave-cli.sh`, `bin/brave.sh`).

## Contracts

- Start: `Engine.start(registry)` resolves manifest dependency order and then load/register/initialize/activate in that order.
- Services: manifest `required_capabilities` must exist before activation; `provide_services(context)` registrations are added after activation.
- Run: each active extension receives one `run(context)` invocation in start order; every returned item must be `Output`.
- Stop: started extensions are stopped in reverse start order.
- Config: extension initialization sees only `config.section("extensions.<name>")`; runtime sees full resolved config through context.
- Logging and CLI exit codes: framework-wide logging is configured from `log.level` and optional `general.log.file.*`; fatal platform errors are logged and CLI returns exit code `1`.

## Usage

```python
from brave.bootstrap import BootstrapCompositionRoot
from brave.engine import Engine, RESULTS_CHANNEL

registry = BootstrapCompositionRoot.build_extension_registry(["examples/extensions"])
config = BootstrapCompositionRoot.build_config(extensions=registry)

engine = Engine(config)
engine.start(registry)
sub = engine.bus.subscribe(RESULTS_CHANNEL)
outputs = engine.run()
engine.stop()
```

See [examples/README.md](../../examples/README.md) for the current multi-extension SDK showcase
that demonstrates capability invocation, service exchange, and composite workflow orchestration.
