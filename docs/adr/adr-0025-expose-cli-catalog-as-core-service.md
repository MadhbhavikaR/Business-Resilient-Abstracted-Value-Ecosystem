---
title: "ADR-0025: Expose the CLI command catalog as a core service"
status: "Accepted"
date: "2026-11-18"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "sdk", "cli", "mcp"]
supersedes: ""
superseded_by: ""
---

# ADR-0025: Expose the CLI command catalog as a core service

## Status

**Accepted**
## Context

The `brave-mcp` extension offers every headless command to MCP clients. It must read the list of commands from the started extensions. Today only `brave exec` builds that list. The builder lives in `brave.exec_cli`. Extensions cannot import `brave` internals (rule 11, `InternalImportChecker`). The public extension context offers only services that other extensions share.

## Decision

1. Add the public SDK type `CliCatalogEntry` in `brave_core_sdk`. It pairs an extension name with a `CliCommand`.
2. Add the public SDK class `CliCatalogService` in `brave_core_sdk`. It holds a provider callable. Its `entries()` method returns the provider result.
3. Add the constant `CLI_CATALOG_SERVICE = "cli.catalog"` in `brave_core_sdk.cli_catalog_service`.
4. The engine registers `cli.catalog` in `Engine.__init__`. The provider builds the list from the extensions that have started. It uses the same `CommandCatalog.build` logic that `brave exec` uses.
5. Extensions read the list with `context.services.get("cli.catalog").entries()`. An extension declares `cli.catalog` in `required_capabilities`.

## Consequences

- POS-001: Any extension can list the headless commands. The `brave-mcp` extension needs no internal import.
- POS-002: `brave exec` and the new service use one builder. Duplicate command names fail the same way in both paths.
- NEG-001: The SDK surface grows by two public types and one constant. The SDK version floor stays at `>=0.1,<0.2`.
- NEG-002: Each call to `entries()` rebuilds the catalog. Callers should read it once and keep the result.
- NEG-003: Every extension that reads the catalog sees every command. The catalog exposes no permission model.

## Alternatives Considered

- ALT-001: Let the extension import `brave.exec_cli.CommandCatalog`. Rejected. It breaks rule 11 and couples extensions to core internals.
- ALT-002: Add a new CLI flag that prints the catalog as JSON, and let the extension call `brave exec`. Rejected for the in-process design. It adds a subprocess per call and a second parse path.
- ALT-003: Let the engine store a fixed list at start. Not chosen. Commands can change while the engine runs. A provider returns the current state.

## Implementation Notes

- The engine imports `CommandCatalog` inside `_cli_catalog_entries`. A top-level import creates a cycle through `brave.exec_cli.exec_command`.
- The service constant and the class live in one module each. Tests cover the engine wiring in `tests/engine/test_engine.py`.
- Update [engine.md](../architecture/engine.md) and [brave-core-sdk-reference.md](../architecture/brave-core-sdk-reference.md) in the same change.

## References

- [ADR-0016](./adr-0016-enforce-unique-service-names-and-capability-gated-activation.md): service names and required-capability checks.
- [ADR-0017](./adr-0017-keep-brave-core-sdk-as-canonical-contract-surface.md): public SDK contract ownership.
- [brave-mcp extension](../../extensions/brave-mcp/docs/README.md): the first consumer of this service.
