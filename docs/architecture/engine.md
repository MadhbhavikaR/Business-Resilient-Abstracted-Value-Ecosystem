# Engine

Scope: this page explains how the engine loads, starts, runs, and stops extensions. Source: `src/brave/engine/engine.py`.

## Summary

- The engine starts extensions in dependency order.
- The engine calls the `run` hook in a separate step after start.
- The engine stops active extensions in reverse start order.
- A failed start rolls back the work of that start attempt.

## Start sequence

The engine runs these steps for each extension, in dependency order:

| Step | What the engine does |
| --- | --- |
| 1 | Load the extension from its manifest. |
| 2 | Check the CLI contract. The engine skips this check for `tui` and `brave_tui`. |
| 3 | Call `on_initialize(config)` with the section `extensions.<name>`. |
| 4 | Call `on_activate()`. |
| 5 | Call `provide_services(context)`. Register each returned service. |

Before step 4, every name in `required_capabilities` must already exist in the service registry.

The engine checks every manifest dependency before it loads an extension. An unknown extension stops the start. A dependency cycle also stops the start.

## Run sequence

Call `run()` on the engine after start. The engine calls `run(context)` once for each active extension. Each returned `Output` is published on the channel `results`. The engine returns the list of published outputs. See [core-bus.md](./core-bus.md).

The engine raises `TypeError` when an extension returns a value that is not an `Output`.

## Stop sequence

Call `stop()` on the engine. The engine calls `on_stop()` for each extension in the `active` state, in reverse start order.

## Dependency order

The engine reads the `dependencies` list of each manifest. Each extension starts after its dependencies.

A dependency cycle raises `ValueError`.

## Failure and rollback

When any step of `start()` raises an error, the engine:

1. Removes the services that the attempt added. It removes them in reverse order.
2. Calls `on_stop()` for each started extension in reverse order. It calls the hook only when the extension is `active` or `initialized`.
3. Removes the failed extensions from the engine.

The engine logs the error and raises it again.

## Context

The engine passes an `EngineContext` to each hook that receives a context:

| Field | Meaning |
| --- | --- |
| `name` | The name of the extension. |
| `config` | The complete configuration. See [core-config.md](./core-config.md). |
| `bus` | The message bus. |
| `services` | The service registry, bound to the extension. |
| `logger` | A logger named `brave.extensions.<name>`. |
| `registry` | The extension registry. It is set during `start()` only. |

## Services

A service is an object that one extension makes available to other extensions. A service name is a capability name, for example `http.request`. The engine registers services after it activates their provider extension.

The registry also supports owner-scoped services. It creates one instance for each extension that requests the service. An extension reads services through its own `context.services` view. The root registry cannot read an owner-scoped service.

| Method | Purpose |
| --- | --- |
| `add(name, service)` | Add a service. |
| `get(name)` | Return a service. It raises `KeyError` for an unknown name. |
| `remove(name)` | Remove a service. |
| `names` | Property. The names of all services, in registration order. |

A service name must be a non-empty string. The engine raises `ValueError` for a duplicate name.

The engine registers two core services in `__init__`: `blocking.gate` and `cli.catalog`. The first manages blocking events. The second lists the headless commands of the started extensions. See [brave-core-sdk-reference.md](./brave-core-sdk-reference.md#command-catalog).
