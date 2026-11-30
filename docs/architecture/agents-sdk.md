# Agents SDK

This page describes the `brave_agents_sdk` package. It defines how BRAVE runs prompts in an AI harness, such as the GitHub Copilot CLI or the pi RPC server.

The SDK does not run a harness by itself. Each harness is an add-on extension. Each add-on supplies one adapter. The SDK runs that adapter.

For the reasons for this split, read [ADR-0022](../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md).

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

## Build a harness add-on

The examples in this section use one harness named `example`.

### Step 1: Write the adapter

Subclass `SubprocessHarnessAdapter` when the harness runs as a child process and exchanges JSON lines through stdin and stdout. Subclass `HarnessAdapter` directly for any other transport.

`SubprocessHarnessAdapter` takes these arguments:

| Argument | Meaning |
| --- | --- |
| `executable` | The command name or path of the harness. |
| `resolver` | A `CommandResolver`. Create it with `CommandResolver()`. |
| `cancel_grace_seconds` | Optional. The seconds the process gets to stop after a stop request. The default is `2.0`. |

The base class calls these hook methods. Override only the hooks that your harness needs.

| Hook | Required | Default | Purpose |
| --- | --- | --- | --- |
| `build_argv(request)` | Yes. Abstract. | None | Return the arguments that follow the executable. |
| `start_messages(request)` | No | `[]` | Return JSON objects to write to the process before it reads. |
| `cancel_message()` | No | `None` | Return a JSON object that asks the process to stop. |
| `map_record(record)` | No | `None` | Turn one native record into a `HarnessEvent`. Return `None` to skip it. |
| `answer_message(record, answer)` | No | `None` | Return a JSON object that sends the answer to a `QUESTION` record. |
| `final_text(record)` | No | `None` | Return the final answer text when the record carries it. |
| `terminal_outcome(record, text)` | No | `None` | Return a `HarnessOutcome` when the record ends the run. |
| `outcome_on_exit(returncode, text, stderr_text)` | No | See below | Return the outcome when stdout ends without a terminal record. |

The default `outcome_on_exit` works like this:

- Exit code `0`: return `COMPLETED` with the collected text.
- Any other exit code: return `FAILED`. The message is `harness exited with code <code>`. When stderr has text, the message adds `: <stderr>`.

The base class runs the loop. On each record, it checks the cancel signal and the deadline first:

- When the cancel signal is set, it stops the process and returns `CANCELLED`.
- When the deadline passes, it stops the process and returns `TIMED_OUT`.
- When `map_record` returns a `QUESTION` event, it calls `on_event`, then `on_question`. It writes the reply from `answer_message`.
- When `final_text` returns a value, that value replaces the text from the deltas.
- When `terminal_outcome` returns an outcome, the loop ends with that outcome.

Example adapter. The record names `delta`, `done`, and `error` are placeholders. Replace them with the record names of your harness.

```python
from typing import Any

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.subprocess_harness_adapter import SubprocessHarnessAdapter


class ExampleCliAdapter(SubprocessHarnessAdapter):
    @property
    def name(self) -> str:
        return "example"

    @property
    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(streaming=True)

    def build_argv(self, request: HarnessRequest) -> list[str]:
        argv = ["--prompt", request.prompt, "--json"]
        if request.model:
            argv += ["--model", request.model]
        return argv

    def map_record(self, record: dict[str, Any]) -> HarnessEvent | None:
        if record.get("type") != "delta":
            return None
        return HarnessEvent(kind=HarnessEventKind.TEXT_DELTA, text=str(record.get("text", "")), raw=record)

    def terminal_outcome(self, record: dict[str, Any], text: str) -> HarnessOutcome | None:
        if record.get("type") == "done":
            return HarnessOutcome(status=HarnessStatus.COMPLETED, text=text)
        if record.get("type") == "error":
            return HarnessOutcome(status=HarnessStatus.FAILED, error_message=str(record.get("message", "")))
        return None
```

`CommandResolver` finds the executable on PATH. When the executable is missing, it raises `HarnessUnavailableError` with the text `harness executable not found: <name>`.

### Step 2: Write the add-on extension

Subclass `HarnessExtension`. Pass the harness name and the executable name to `super().__init__`. Implement `create_adapter`.

```python
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_extension import HarnessExtension


class ExampleHarnessExtension(HarnessExtension):
    def __init__(self) -> None:
        super().__init__(harness_name="example", executable="example")

    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        return ExampleCliAdapter(executable=self.executable, resolver=resolver)
```

The base class sets these values:

| Attribute | Value for `harness_name="example"` |
| --- | --- |
| `name` | `brave-harness-example` |
| `service_name` | `agents.invoke.example` |

The base class uses these hooks:

- `on_initialize(config)` reads the shared agents settings. It then creates the adapter, the `HarnessService`, the check command, and the ask controller.
- `provide_services(context)` returns the service under the name `agents.invoke.example`.
- `cli_commands(config)` returns the check command.
- `on_activate()` registers the `/example` slash command when a TUI runs.

The check command is named `example:check`. It prints the path of the executable. When the executable is missing, it exits with code `1`. Run the check from the repository root:

```bash
./bin/brave-cli.sh exec --extension extensions/brave-harness-example example:check
```

### Step 3: Write the extension manifest

Create an `extension.yaml` file that names the extension. Use `extensions/brave-harness-copilot/extension.yaml` as the model. The manifest must list `agents.invoke.<harness>` in its capabilities.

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

For details, see [the Copilot harness docs](../../extensions/brave-harness-copilot/docs/README.md).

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

- [ADR-0022: split harness support](../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md): why the SDK and the add-ons are separate.
- [Agent coding framework](agent-coding-framework.md): the rules for code changes in this repository.
- [TUI SDK reference](tui-sdk-reference.md): the TUI SDK, which is a separate package.
