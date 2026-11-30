# brave-agents-sdk

Public BRAVE agents SDK for harness add-ons.

The wheel contains only the `brave_agents_sdk` package. It does not contain BRAVE core, and it does not contain any harness.

## What the wheel provides

- The harness contract: `HarnessAdapter`, `HarnessRequest`, `HarnessOutcome`, `HarnessEvent`, and `HarnessStatus`.
- The invoke facade: `HarnessService`. It exposes the `agents.invoke.<harness>:invoke` capability.
- The base extension: `HarnessExtension`. A harness add-on subclasses it and implements `create_adapter`.
- The `<harness>:check` command builder: `HarnessCheckCommand`.
- A generic subprocess adapter: `SubprocessHarnessAdapter`.

## Who uses it

Harness add-ons import this package. The Copilot add-on is `brave-harness-copilot`. The pi add-on (`harness-pi`) lives in the BRAVE-Extensions repository. Other extensions do not import it. They call the `agents.invoke.<harness>` capability through the workflow runtime.

## Dependencies

The wheel requires `brave-core-sdk` from the same release line.

See [agents-sdk.md](../../docs/architecture/agents-sdk.md) for the architecture and [adr-0022](../../docs/adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md) for the decision record.
