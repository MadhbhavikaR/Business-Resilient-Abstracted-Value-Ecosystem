# Agents SDK

The agents SDK is the Python package `brave_agents_sdk`.
It defines how BRAVE talks to an AI harness.
A harness is an external program that runs prompts, such as the GitHub Copilot CLI or the pi RPC server.

The SDK does not run a harness by itself.
Each harness is an add-on extension.
Each add-on implements one adapter, and the SDK runs that adapter.

For the reasons behind this split, read [ADR-0022](../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md).

## Import path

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
    SubprocessHarnessAdapter,
)
```

## Parts of the SDK

| Name | Kind | Purpose |
| --- | --- | --- |
| `HarnessAdapter` | abstract class | The contract that each harness adapter implements. |
| `SubprocessHarnessAdapter` | abstract class | A base for harnesses that run as a child process and send JSON lines. |
| `HarnessExtension` | abstract class | The base for an add-on. It exports the harness service and the check command. |
| `HarnessService` | class | Runs prompts for other extensions. It returns only plain Python types. |
| `HarnessRequest` | frozen dataclass | One prompt and its limits. |
| `HarnessOutcome` | frozen dataclass | The final result of one prompt. |
| `HarnessEvent` | frozen dataclass | One streamed event. |
| `HarnessEventKind` | enum | The event kinds. The only kind is `TEXT_DELTA`. |
| `HarnessStatus` | enum | The final states: `COMPLETED`, `FAILED`, `CANCELLED`, and `TIMED_OUT`. |
| `HarnessCapabilities` | frozen dataclass | The feature flags that one adapter declares. |
| `HarnessCheckCommand` | class | Builds the `<harness>:check` CLI command. |
| `CancelSignal` | protocol | A read-only object with an `is_cancelled` property. |
| `NeverCancelSignal` | class | A cancel signal that always returns `False`. |
| `EventCallback` | type alias | `Callable[[HarnessEvent], None]`. |
| `HarnessError` | exception | The base class for harness errors. It is a `RuntimeError`. |

`HarnessError` has two subclasses in the SDK.
They are not exported from the package root.
Import them from their modules when you must catch them:

| Error | Import path | Raised when |
| --- | --- | --- |
| `HarnessUnavailableError` | `brave_agents_sdk.harness_unavailable_error` | The executable is not on PATH, or the process cannot start. |
| `HarnessProtocolError` | `brave_agents_sdk.harness_protocol_error` | A line from the harness is not a JSON object. |

## The harness contract

Each harness adapter must implement this contract.
It is the class `HarnessAdapter`.

| Member | Kind | Must do |
| --- | --- | --- |
| `name` | property | Return the harness ID, such as `copilot`. |
| `capabilities` | property | Return a `HarnessCapabilities` object. |
| `invoke(request, cancel_signal, on_event)` | method | Run one prompt. Return a `HarnessOutcome`. |

### The `invoke` method

```python
def invoke(
    self,
    request: HarnessRequest,
    cancel_signal: CancelSignal,
    on_event: EventCallback,
) -> HarnessOutcome:
```

- `request` holds the prompt and the limits.
- `cancel_signal.is_cancelled` returns `True` when the caller asks to stop.
- `on_event` receives each event in order. Call it with a `HarnessEvent`.
- Return a `HarnessOutcome` for every prompt that fails.
  The method must not raise an error for a failed prompt.
- Raise `HarnessUnavailableError` when the harness cannot start.
- Raise `HarnessProtocolError` when the harness sends an invalid record.

### The request

`HarnessRequest` is a frozen dataclass.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `prompt` | `str` | required | The full prompt text. |
| `timeout_seconds` | `float` | required | The wall-clock time limit for the run. |
| `model` | `str \| None` | `None` | The model name. `None` uses the harness default. |
| `output_schema` | `dict[str, Any] \| None` | `None` | A JSON Schema that the final answer must match. |
| `working_directory` | `Path \| None` | `None` | The directory where the harness runs. |
| `options` | `dict[str, Any] \| None` | `None` | Harness-specific options. Only the matching adapter reads them. |

The SDK does not enforce `output_schema`.
The adapter must enforce it, or the caller must check the answer.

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
| `kind` | `HarnessEventKind` | required | `TEXT_DELTA`. |
| `text` | `str` | `""` | A text fragment for `TEXT_DELTA`. |
| `raw` | `dict[str, Any] \| None` | `None` | The native record. It is for diagnostics only. |


### Capability flags

`HarnessCapabilities` declares the features of one adapter.

| Flag | Default | Meaning |
| --- | --- | --- |
| `streaming` | `False` | The harness sends text deltas before the final answer. |
| `cancel` | `False` | The harness stops a running prompt when asked. |
| `structured_output` | `False` | The harness enforces `output_schema` itself. |
| `tool_calls` | `False` | The harness reports tool calls as events. |
| `resume` | `False` | The harness continues an earlier session. |

The SDK stores these flags.
The SDK does not read them to change its behavior.
The workflow runtime does not read them either.
Each adapter must set the flags that match its real behavior.

Not verified on a live host: whether a host or workflow reads these flags.

## Build a harness add-on

Follow these steps to add a harness.
The examples in this section use one harness named `example`.

### Step 1: Write the adapter

Subclass `SubprocessHarnessAdapter` when the harness runs as a child process and writes JSON lines to stdout.
Subclass `HarnessAdapter` directly for any other transport.

`SubprocessHarnessAdapter` takes three arguments:

| Argument | Meaning |
| --- | --- |
| `executable` | The command name or path of the harness. |
| `resolver` | A `CommandResolver`. Use `brave_agents_sdk.command_resolver.CommandResolver()`. |
| `cancel_grace_seconds` | Optional. The seconds that the process gets to stop. The default is `2.0`. |

The base class calls these hook methods.
Override only the hooks that your harness needs.

| Hook | Required | Default | Purpose |
| --- | --- | --- | --- |
| `build_argv(request)` | Yes. Abstract. | None | Return the list of arguments after the executable. |
| `start_messages(request)` | No | `[]` | Return JSON objects to write to stdin before reading stdout. |
| `cancel_message()` | No | `None` | Return a JSON object that asks the process to stop. |
| `map_record(record)` | No | `None` | Turn one native record into a `HarnessEvent`, or return `None`. |
| `final_text(record)` | No | `None` | Return the final answer text when the record carries it. |
| `terminal_outcome(record, text)` | No | `None` | Return a `HarnessOutcome` when the record ends the run. |
| `outcome_on_exit(returncode, text, stderr_text)` | No | See below | Return the outcome when stdout ends with no terminal record. |

The default `outcome_on_exit` works like this:

- Exit code `0`: return `COMPLETED` with the collected text.
- Any other exit code: return `FAILED`.
  The message is `harness exited with code <code>`, followed by `: <stderr>` when stderr has text.

The base class also controls the run.
It handles these cases for you:

- It writes the `start_messages` and closes stdin when there are none.
- It reads stdout on a background thread.
- It checks `cancel_signal` and the deadline before each read.
  On cancel, it writes `cancel_message()`, closes stdin, waits for `cancel_grace_seconds`, and kills the process when it still runs.
  On timeout, it does the same and returns `TIMED_OUT`.
  The cancel message is optional. An adapter that returns `None` from `cancel_message()` is only killed.
  The Copilot adapter returns `None`. The pi adapter sends a cancel message.
- It collects text. If `final_text` returns a value, that value replaces the text from the deltas.
- It stops when `terminal_outcome` returns an outcome.
  For `COMPLETED`, it waits for the grace period. For other statuses, it kills the process.
- It kills the process when it closes the session.

Example adapter:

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

This example uses invented record names (`delta`, `done`, `error`) and invented flags.
Replace them with the real names of your harness.

`SubprocessHarnessAdapter` takes `CommandResolver` as a constructor argument.
Pass the same resolver to the add-on that builds the adapter.
The `CommandResolver` class finds the executable on PATH.
When the executable is missing, it raises `HarnessUnavailableError` with the text `harness executable not found: <name>`.

### Step 2: Write the add-on extension

Subclass `HarnessExtension`.
Pass the harness name and the executable name to `super().__init__`.
Implement `create_adapter`.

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
| `name` | `agents-harness-example` |
| `version` | `1.0.0` |
| `service_name` | `agents.invoke.example` |
| `capabilities` | `frozenset({"agents.invoke.example"})` |

When the host starts the extension, the base class does three things:

- It calls `create_adapter` and wraps the adapter in a `HarnessService`.
- It creates a `HarnessCheckCommand`.
- It exports the service under the name `agents.invoke.example`.

The host calls `provide_services` to read the service.
The host calls `cli_commands` to read the check command.

The base class declares the CLI check command as `example:check`.
The command prints the path of the executable, or it fails with exit code `1`.
Run the check from the repository root:

```bash
./bin/brave-cli.sh exec --extension extensions/agents-harness-example example:check
```

Not verified on a live host.
This command shows the expected form.
This page does not show a run with a real harness.

### Step 3: Write the extension manifest

Create an `extension.yaml` file that lists the extension entry point.
Use `extensions/agents-harness-copilot/extension.yaml` as the model.
The manifest must list `agents.invoke.<harness>` in its capabilities.

Not verified on a live host.
This page does not check the manifest format against a running host.

## Call a harness from another extension

Another extension calls the service by its capability name.
The service name is `agents.invoke.<harness>`.

`HarnessService.invoke` has these arguments:

| Argument | Type | Default |
| --- | --- | --- |
| `prompt` | `str` | required |
| `timeout_seconds` | `float` | required |
| `model` | `str \| None` | `None` |
| `output_schema` | `dict[str, Any] \| None` | `None` |
| `working_directory` | `str \| None` | `None` |
| `options` | `dict[str, Any] \| None` | `None` |
| `on_event` | `Callable[[dict[str, Any]], None] \| None` | `None` |
| `cancel_signal` | `CancelSignal \| None` | `None` |

The method returns a plain `dict`:

```python
{
    "status": "completed",   # completed, failed, cancelled, or timed_out
    "text": "final answer",
    "error_message": "",
}
```

Each event that `on_event` receives is a plain `dict`:

```python
{"kind": "text_delta", "text": "partial answer"}
```

The workflow runtime calls the capability `agents.invoke.<harness>:invoke`.
It passes these keys: `prompt`, `timeout_seconds`, `model`, `output_schema`, `working_directory`, `options`, `on_event`, and `cancel_signal`.
When the status is `completed`, the workflow step uses `text` as the step output.
For the other statuses, the workflow step raises an error:

- `cancelled`: a workflow cancelled error.
- `timed_out`: a workflow timeout error.
- `failed`: a workflow step error that contains `error_message`.

Not verified on a live host.
The SDK does not define how the host maps the `:invoke` suffix to `HarnessService.invoke`.
This page does not show a live workflow run.

## Shipped add-ons

This repository ships two harness add-ons.
Both use the SDK.

| Add-on | Harness name | Executable | Transport | Declared capabilities |
| --- | --- | --- | --- | --- |
| `extensions/agents-harness-copilot` | `copilot` | `copilot` | Child process. It runs `copilot -p` with JSON output. | `streaming` |
| `extensions/agents-harness-pi` | `pi` | `pi` | Child process. It uses the pi RPC mode. | `streaming`, `cancel` |

The Copilot adapter sends a text event for each `assistant.message_delta` record.
It takes the final answer from each `assistant.message` record.
Its record shapes are not verified against a live Copilot CLI run.
The source file says so.

Not verified on a live host: a real prompt run through either add-on.

## Errors and failure handling

| Situation | Result |
| --- | --- |
| The executable is not on PATH. | `HarnessUnavailableError` is raised from `invoke`. |
| A line of stdout is not a JSON object. | `HarnessProtocolError` is raised from `invoke`. The process is killed. |
| The process exits with a non-zero code and no terminal record. | `HarnessOutcome` with `FAILED`. |
| The deadline passes. | `HarnessOutcome` with `TIMED_OUT`. The process is stopped. |
| `cancel_signal.is_cancelled` is `True`. | `HarnessOutcome` with `CANCELLED`. The process is stopped. |

Stdout is read as UTF-8.
Only the LF byte (`\n`) ends a record.
Blank lines are skipped.

Not verified on a live host: behavior when the harness writes large output or a stream that does not end.

## Known limits

- The SDK does not check `timeout_seconds`. Pass a positive number.
- The SDK does not enforce `capabilities`.
- `HarnessService` converts the outcome to a `dict`. It does not return the `HarnessOutcome` object.
- The `cli_contract` method in `HarnessExtension` writes the path `extensions/<extension name>` into its example command.
  The path must match the real location of your add-on.

## Related pages

- [ADR-0022: split harness support](../adr/adr-0022-split-harness-support-into-agents-sdk-and-add-ons.md): why the SDK and the add-ons are separate.
- [Agent coding framework](agent-coding-framework.md): how agent harnesses fit into the wider system.
- [TUI SDK reference](tui-sdk-reference.md): the TUI SDK, which is a separate package.
