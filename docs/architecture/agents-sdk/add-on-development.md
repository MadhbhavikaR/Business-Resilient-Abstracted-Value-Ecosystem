# Build a harness add-on

This guide explains how to connect an external assistant to BRAVE through a harness extension.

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
