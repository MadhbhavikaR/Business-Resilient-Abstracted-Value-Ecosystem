# Engine

This page explains the engine. The engine loads the extensions, starts them in order, runs them, and stops them.

## Summary

- The engine starts the extensions in dependency order.
- Each extension goes through a fixed set of hooks.
- The engine stops the extensions in reverse order.
- When a start fails, the engine rolls back the extensions that started.

## Start sequence

The engine does these steps for each extension, in dependency order:

| Step | Hook | What the engine does |
| --- | --- | --- |
| 1 | Load | Read `extension.yaml` and import the entry point. |
| 2 | Check | Check the command contract of the extension. The engine skips this step for the TUI. |
| 3 | Initialize | Call `on_initialize(config)` with the settings `extensions.<name>`. |
| 4 | Activate | Call `on_activate()`. |
| 5 | Provide services | Call `provide_services(context)`. Add each returned service to the service registry. |

When every extension starts, the engine runs the `run` hook.

## Run sequence

The engine calls `run(context)` once for each active extension. The engine publishes each returned message on the channel `results`. See [core-bus.md](./core-bus.md).

## Stop sequence

The engine calls `on_stop()` for each extension in reverse start order.

## Dependency order

The engine reads the `dependencies` list of each `extension.yaml`. An extension starts after each of its dependencies.

If two extensions do not depend on each other, their order is not fixed. Do not depend on that order.

## Failure and rollback

When a hook raises an error during start, the engine stops the extensions that already started.

## Context

Each hook that the engine calls for an extension receives an `EngineContext`:

| Field | Meaning |
| --- | --- |
| `name` | The name of your extension. |
| `config` | The complete configuration. |
| `bus` | The message bus. |
| `services` | The services of the extensions that already started. |
| `logger` | A logger named `brave.extensions.<name>`. |

## Services

A service is an object that one extension shares with the others. The service name is a capability name, for example `http.request`.

| Method | Purpose |
| --- | --- |
| `add(name, service)` | Add a service. |
| `get(name)` | Return a service. |
| `names` | Property. The names of all services. |
| `remove(name)` | Remove a service. |

Each service name must be unique. The engine rejects a second service with the same name.

## Not verified on a live host

- The rollback order with a failing extension. This was read in code only. The stop hooks run during rollback.
- The start order of a large set of extensions.
