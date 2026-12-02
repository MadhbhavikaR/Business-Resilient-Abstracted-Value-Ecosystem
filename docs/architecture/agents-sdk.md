# Agents SDK

The `brave_agents_sdk` package connects BRAVE extensions to external coding assistants. The SDK defines a shared service contract. Each assistant integration is a separate extension.

## Choose a topic

- [SDK reference](./agents-sdk/reference.md): public types, requests, results, and adapter methods.
- [Build a harness add-on](./agents-sdk/add-on-development.md): implement an adapter and package it as an extension.
- [Call a harness](./agents-sdk/calling-harness.md): invoke a harness from another extension.
- [Runtime behavior and errors](./agents-sdk/runtime-and-errors.md): shipped add-ons, failure behavior, and limits.

See [ADR-0022](../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md) for the design decision.
