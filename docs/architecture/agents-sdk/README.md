# Agents SDK

The `brave_agents_sdk` package connects BRAVE extensions to external coding assistants, such as the GitHub Copilot CLI. The SDK defines a common service contract. A separate extension connects each supported assistant.

## Choose a topic

- [SDK reference](./reference.md): public types, requests, results, and adapter methods.
- [Build a harness add-on](./add-on-development.md): implement an adapter and package it as an extension.
- [Call a harness](./calling-harness.md): invoke a harness from another extension.
- [Runtime behavior and errors](./runtime-and-errors.md): shipped add-ons, failure behavior, and limits.

## Design decision

The SDK and each assistant integration are separate packages. This keeps assistant-specific process and protocol handling out of the shared SDK.

See [ADR-0022](../../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md).
