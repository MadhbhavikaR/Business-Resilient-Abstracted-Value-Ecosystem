# Agents SDK reference

This page documents the public types and adapter contract in `brave_agents_sdk`.

## Import path

Import the public names from the package root:

```python
from brave_agents_sdk import (
    CancelSignal,
    EventCallback,
    HarnessAdapter,
    HarnessCapabilities,
    HarnessCheckCommand,
    HarnessError,
    HarnessEvent,
    HarnessEventKind,
    HarnessExtension,
    HarnessOutcome,
    HarnessRequest,
    HarnessService,
    HarnessStatus,
    NeverCancelSignal,
    QuestionCallback,
    SubprocessHarnessAdapter,
)
```

## Parts of the SDK

| Name | Kind | Purpose |
| --- | --- | --- |
| `HarnessAdapter` | abstract class | The contract that each harness adapter implements. |
| `SubprocessHarnessAdapter` | class | A base for harnesses that run as a child process and exchange JSON lines. |
| `HarnessExtension` | abstract class | The base for an add-on. It exports the harness service and the check command. |
| `HarnessService` | class | Runs prompts for other extensions. It returns plain Python types. |
| `HarnessRequest` | frozen dataclass | One prompt and its limits. |
| `HarnessOutcome` | frozen dataclass | The final result of one prompt. |
| `HarnessEvent` | frozen dataclass | One streamed event. |
| `HarnessEventKind` | enum | The event kinds: `TEXT_DELTA`, `THINKING`, `TOOL`, `QUESTION`, and `PERMISSION`. |
| `HarnessStatus` | enum | The final states: `COMPLETED`, `FAILED`, `CANCELLED`, and `TIMED_OUT`. |
| `HarnessCapabilities` | frozen dataclass | The feature flags that one adapter declares. |
| `HarnessCheckCommand` | class | Builds the `<harness>:check` CLI command. |
| `CancelSignal` | protocol | An object with an `is_cancelled` property. |
| `NeverCancelSignal` | class | A cancel signal that never reports a cancel. |
| `EventCallback` | type alias | The callback type for `HarnessEvent` values. |
| `QuestionCallback` | type alias | The callback type that answers `QUESTION` and `PERMISSION` events. |
| `HarnessError` | exception | The base class for harness errors. It is a `RuntimeError`. |

Two error classes are not exported from the package root. Import them from their modules:

| Error | Import path | Raised when |
| --- | --- | --- |
| `HarnessUnavailableError` | `brave_agents_sdk.harness_unavailable_error` | The harness executable is not found on PATH. |
| `HarnessProtocolError` | `brave_agents_sdk.harness_protocol_error` | A line from the harness is not a JSON object. |

## The harness contract

Each adapter implements the class `HarnessAdapter`.

| Member | Kind | Must do |
| --- | --- | --- |
| `name` | property | Return the harness name, such as `copilot`. |
| `capabilities` | property | Return a `HarnessCapabilities` object. |
| `invoke(request, cancel_signal, on_event, on_question=None)` | method | Run one prompt. Return a `HarnessOutcome`. |
| `list_models()` | method | Return the model cards that the harness offers. The default returns an empty tuple. |
| `set_model(model)` | method | Apply a model name to the harness session. The default raises `HarnessError`. |
| `list_efforts()` | method | Return the reasoning-effort values for the current model. The default returns an empty tuple. |
| `set_effort(effort)` | method | Apply a reasoning-effort value. |

### The `invoke` method

```python
def invoke(
    self,
    request: HarnessRequest,
    cancel_signal: CancelSignal,
    on_event: EventCallback,
    on_question: QuestionCallback | None = None,
) -> HarnessOutcome:
```

- `request` holds the prompt and the limits.
- `cancel_signal.is_cancelled` returns `True` when the caller requests a stop.
- `on_event` receives each event in order.
- `on_question` answers each `QUESTION` and `PERMISSION` event. It receives the event and returns the answer text. A `PERMISSION` answer of `approve` allows the tool. Any other answer denies it.
- A `QUESTION` or `PERMISSION` event without a callback fails the run.
- Return a `HarnessOutcome` for a failed prompt. Do not raise an error for it.
- Raise `HarnessUnavailableError` when the harness cannot start.
- Raise `HarnessProtocolError` when the harness sends an invalid record.

### The request

`HarnessRequest` is a frozen dataclass.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `prompt` | `str` | required | The full prompt text. |
| `timeout_seconds` | `float` | required | The wall-clock time limit for the run. |
| `model` | `str \| None` | `None` | The model name. `None` uses the harness default. |
| `working_directory` | `Path \| None` | `None` | The directory where the harness runs. |
| `options` | `dict[str, Any] \| None` | `None` | Harness-specific options. Only the matching adapter reads them. |

The request has no output schema field. The caller adds the required format to the prompt and checks the answer.

The `allow_all_tools` property returns `True` only when `options` contains `"allow_all_tools": True`. Set this option to let the harness run its tools.

### The outcome

`HarnessOutcome` is a frozen dataclass.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `status` | `HarnessStatus` | required | The final state. |
| `text` | `str` | `""` | The final answer. It is empty when the run did not complete. |
| `error_message` | `str` | `""` | The reason for a status other than `COMPLETED`. |

`HarnessStatus` has these values:

| Value | Meaning |
| --- | --- |
| `COMPLETED` | The harness returned a final answer. |
| `FAILED` | The harness reported an error, or it exited with an error. |
| `CANCELLED` | The caller set `cancel_signal.is_cancelled`. |
| `TIMED_OUT` | The run passed `timeout_seconds`. |

### Events

`HarnessEvent` is a frozen dataclass.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `kind` | `HarnessEventKind` | required | The event kind. |
| `text` | `str` | `""` | The text for the event. |
| `raw` | `dict[str, Any] \| None` | `None` | The native record. It is for diagnostics. |

`HarnessEventKind` has these values:

| Value | Meaning |
| --- | --- |
| `TEXT_DELTA` | A text fragment of the answer. |
| `THINKING` | A text fragment of the reasoning. |
| `TOOL` | A status line for a tool call. |
| `QUESTION` | The harness asks the caller a question. The caller must answer it. |
| `PERMISSION` | The harness asks the caller to approve a tool action. |

### Capability flags

`HarnessCapabilities` declares the features of one adapter.

| Flag | Default | Meaning |
| --- | --- | --- |
| `streaming` | `False` | The harness sends text deltas before the final answer. |
| `cancel` | `False` | The harness stops a running prompt when asked. |
| `structured_output` | `False` | The harness enforces an output schema. |
| `tool_calls` | `False` | The harness reports tool calls as events. |
| `resume` | `False` | The harness continues an earlier session. |

The SDK stores these flags. No code in `src/` or in the workflow extension reads them. Each adapter sets the flags that match its behavior.
