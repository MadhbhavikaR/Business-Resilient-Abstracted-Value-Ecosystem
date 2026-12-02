# Harness runtime behavior and errors

This page describes the shipped add-ons, failure handling, and current runtime limits.

## Shipped add-ons

This repository ships one harness add-on. It uses the SDK. The pi add-on (`harness-pi`) uses the same SDK. It is installed from the BRAVE-Extensions repository.

| Add-on | Harness name | Executable | Transport | Declared capabilities |
| --- | --- | --- | --- | --- |
| `extensions/brave-harness-copilot` | `copilot` | `copilot` | ACP over stdio. It runs `copilot --acp`. | `streaming`, `cancel`, `tool_calls` |

The Copilot adapter maps these ACP updates to events:

- `agent_message_chunk` becomes a `TEXT_DELTA` event.
- `agent_thought_chunk` becomes a `THINKING` event.
- A `tool_call` update, and a `tool_call_update` with status `completed` or `failed`, become `TOOL` events.
- `session/request_permission` becomes a `PERMISSION` event.

For details, see [the Copilot harness docs](../../../extensions/brave-harness-copilot/docs/README.md).

## Errors and failure handling

The rows that name stdout, JSON, or the process apply to subprocess adapters. The Copilot adapter uses ACP.

| Situation | Result |
| --- | --- |
| The executable is not on PATH. | `HarnessUnavailableError` is raised. |
| A line of stdout is not a JSON object. | `HarnessProtocolError` is raised. |
| The process exits with a non-zero code and no terminal record. | `HarnessOutcome` with `FAILED`. |
| The deadline passes. | `HarnessOutcome` with `TIMED_OUT`. |
| `cancel_signal.is_cancelled` is `True`. | `HarnessOutcome` with `CANCELLED`. |
| The harness asks a question and `on_question` is `None`. | `HarnessOutcome` with `FAILED`. The message is `fix: pass on_question to invoke.` |
| `on_question` returns a value that is not a `str`. | `TypeError` is raised from `HarnessService.invoke`. |

The SDK reads stdout as UTF-8. Each line ends at a LF byte (`\n`). Blank lines are skipped.

## Known limits

- The SDK does not validate `timeout_seconds`. Pass a positive number.
- The SDK does not read the capability flags.
- The loop checks the cancel signal and the deadline before each record. A slow `on_question` call delays both checks.
- `HarnessService` converts the outcome to a `dict`. It does not return the `HarnessOutcome` object.
- The `cli_contract` property of `HarnessExtension` writes `extensions/<extension name>` into its example command. Change the path to match your add-on.

## Related pages

- [ADR-0022: split harness support](../../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md): why the SDK and the add-ons are separate.
- [Agent coding framework](../agent-coding-framework.md): the rules for code changes in this repository.
- [TUI SDK reference](../tui-sdk-reference.md): the TUI SDK, which is a separate package.
