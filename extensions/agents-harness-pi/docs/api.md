# agents-harness-pi API

## Service

| Name | Type | Provided by |
|------|------|-------------|
| `agents.invoke.pi` | `HarnessService` | this extension |

`HarnessService.invoke` takes these keys:

| Key | Type | Required | Default | Meaning |
|-----|------|----------|---------|---------|
| `prompt` | str | yes | none | Full prompt text. |
| `timeout_seconds` | float | yes | none | Wall-clock limit. |
| `model` | str or None | no | None | Model name. None uses the pi default. |
| `output_schema` | dict or None | no | None | JSON Schema for the answer. |
| `working_directory` | str or None | no | None | Directory the run uses. |
| `options` | dict or None | no | None | Accepted but not read. This adapter reads no options. |
| `on_event` | callable or None | no | None | Receives `{"kind": str, "text": str}` per event. |
| `cancel_signal` | object or None | no | None | Stops the run when `is_cancelled()` returns True. |

It returns a dict with these keys:

| Key | Type | Meaning |
|-----|------|---------|
| `status` | str | `completed`, `failed`, `cancelled`, or `timed_out`. |
| `text` | str | Final answer. Empty when the run did not complete. |
| `error_message` | str | Reason for a non-completed status. Empty otherwise. |

## Commands

| Command | Inputs | Output |
|---------|--------|--------|
| `pi:check` | none | Exit 0 with the path, or exit 1 with a `fix:` line. |

## Errors

| Case | Result |
|------|--------|
| `pi` not on PATH | `invoke` raises `HarnessUnavailableError`. It does not return a status. The workflow step adds a `fix:` line. |
| Run exceeds `timeout_seconds` | `status` is `timed_out`. |
| Cancel signal set | `status` is `cancelled`. |
| Failed prompt response from pi | `status` is `failed`. `error_message` holds the reason. |

## Status

Unverified live. The pi RPC protocol shapes are not checked against a live run. A live trace is an open item. See [known gaps](../../../docs/architecture/known-gaps.md).

Cancel is graceful. The harness receives a cancel message, then the process gets `cancel_grace_seconds` to exit. The process is killed when it still runs.
