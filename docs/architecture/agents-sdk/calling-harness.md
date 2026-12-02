# Call a harness from another extension

This page explains how an extension invokes a harness through the shared service.

## Call a harness from another extension

Call the service by its capability name, `agents.invoke.<harness>`.

`HarnessService.invoke` has these arguments:

| Argument | Type | Default |
| --- | --- | --- |
| `prompt` | `str` | required |
| `timeout_seconds` | `float` | required |
| `model` | `str \| None` | `None` |
| `working_directory` | `str \| None` | `None` |
| `options` | `dict[str, Any] \| None` | `None` |
| `mcp_servers` | `list[dict[str, Any]] \| None` | `None` |
| `on_event` | `Callable[[dict[str, Any]], None] \| None` | `None` |
| `cancel_signal` | `CancelSignal \| None` | `None` |
| `on_question` | `Callable[[dict[str, Any]], str] \| None` | `None` |

`mcp_servers` lists the MCP servers that the harness starts for the run. Each entry is a plain `dict`:

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | yes | Unique server name in the list. |
| `command` | `str` | yes | Executable that starts the server. |
| `args` | `list[str]` | no | Arguments for the executable. |
| `env` | `dict[str, str]` | no | Plain environment values for the server. |
| `secret_refs` | `dict[str, str]` | no | Maps an environment name to a reference such as `auth:sar`. The SDK resolves the reference through the host `auth` service before the harness runs. The harness receives only the resolved value. |

The SDK raises `ValueError` for these entry errors:

- A missing `name` or `command`.
- An unknown key.
- A duplicate `name`.
- One env name in both `env` and `secret_refs`.

A harness that does not declare the `mcp_servers` capability raises `HarnessError` with a `fix:` line.
A `secret_refs` entry raises `HarnessError` when the `auth` service is not available.
An empty or missing list skips all checks.

The method returns a plain `dict`:

```python
{
    "status": "completed",   # completed, failed, cancelled, or timed_out
    "text": "final answer",
    "error_message": "",
}
```

Each event that `on_event` receives is a plain `dict` with the keys `kind` and `text`:

```python
{"kind": "text_delta", "text": "partial answer"}
```

`on_question` receives a `dict` with the keys `kind`, `text`, and `choices`. For `PERMISSION`, the `text` names the action. It must return a `str`. Any other return type raises `TypeError`. Omit `on_question` when the caller cannot answer. Without it, a question fails the invocation.

```python
def answer(question: dict[str, Any]) -> str:
    return input(question["text"])

service.invoke(prompt="p", timeout_seconds=60, on_question=answer)
```

The workflow harness step calls `agents.invoke.<harness>:invoke`. It passes the step arguments, `on_event`, and `cancel_signal`. It does not pass `on_question`, so a question fails the step. The step returns the `text` when the status is `completed`. For other statuses, it raises an error:

- `cancelled`: a workflow cancelled error.
- `timed_out`: a workflow timeout error.
- Other statuses: a workflow step error that contains `error_message`.
