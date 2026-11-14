# brave-core-sdk reference

This page lists the public symbols of the `brave_core_sdk` package. Import every symbol from `brave_core_sdk` unless the table says otherwise.

```python
from brave_core_sdk import ExtensionContract, CliCommand, CliParameter, CliResult, Output
```

The package has two subpackages that have their own imports:

- `brave_core_sdk.interaction`: the question and answer contract. See [core-interaction.md](./core-interaction.md).
- `brave_core_sdk.extension_cli`: the command line tool. See [extension-cli.md](./extension-cli.md).

## Version

| Symbol | Purpose |
| --- | --- |
| `SDK_VERSION` | The version text of the SDK. The current value is `"0.1.2"`. Use it to check the `sdk` range in `extension.yaml`. |

```python
from brave_core_sdk import SDK_VERSION
print(SDK_VERSION)  # 0.1.2
```

## Extension base class

| Symbol | Purpose |
| --- | --- |
| `ExtensionContract` | The base class of every extension. Subclass it and override the hooks. |

`ExtensionContract.__init__` takes these arguments:

| Argument | Default | Meaning |
| --- | --- | --- |
| `name` | none | The extension name. It must equal `name` in `extension.yaml`. |
| `version` | `"0.1.0"` | The extension version. |
| `capabilities` | `()` | Names of services that the extension provides. |
| `input_types` | `()` | Message types that the extension accepts. |
| `output_types` | `()` | Message types that the extension publishes. |
| `prerequisites` | `()` | Names of extensions that must start first. |

The hooks that the host calls, in order:

| Hook | Signature | Purpose |
| --- | --- | --- |
| `on_initialize` | `on_initialize(self, config: object \| None = None) -> None` | Read the settings. Runs first. |
| `on_activate` | `on_activate(self) -> None` | Start work that needs the settings. |
| `provide_services` | `provide_services(self, context: object) -> dict[str, object]` | Return the services to publish. The keys are capability names. |
| `run` | `run(self, context: object) -> list[Output]` | Return messages to publish on the results channel. Runs only for active extensions. |
| `on_stop` | `on_stop(self) -> None` | Release resources. Runs in reverse start order. |
| `cli_commands` | `cli_commands(self) -> tuple[CliCommand, ...]` | Return the commands for `brave exec`. |
| `cli_contract` | `cli_contract(self) -> CliExtensionContract` | Return the command contract. The default builds it from `cli_commands`. |

Example:

```python
from brave_core_sdk import ExtensionContract


class GreeterExtension(ExtensionContract):
    def __init__(self) -> None:
        super().__init__(name="greeter", version="1.0.0", capabilities=("greeter.service",))

    def on_initialize(self, config=None) -> None:
        self._greeting = (config or {}).get("greeting", "Hello")
```

See [engine.md](./engine.md) for the full order of the hooks.

## Commands

A command runs through `brave exec` and through workflows.

| Symbol | Purpose |
| --- | --- |
| `CliCommand` | One command. Fields: `name`, `summary`, `handler`, `parameters`. |
| `CliParameter` | One option of a command. Fields: `name`, `description`, `required`, `default`, `positional`, `choices`. |
| `CliResult` | The return value of a handler. Fields: `text`, `data`, `exit_code`. |
| `CliInvocation` | One command in a contract. Fields: `command`, `summary`. |
| `CliExtensionContract` | The list of commands of one extension. Fields: `extension_name`, `strategy` (`"cli-first"` or `"interactive"`), `invocations`. |

Rules for `CliCommand`:

- `name` must not be empty. It must not contain a space or `/`.
- `summary` must not be empty.
- Each parameter name must be unique in the command.

Rules for `CliParameter`:

- `name` uses letters, digits, and `_` only.
- `description` must not be empty.
- When `choices` is set, it must not be empty. A `default` must be one of the `choices`.

The handler receives one argument. It is a dictionary of the text values. Each key is a parameter name. It returns a `CliResult`.

```python
from brave_core_sdk import CliCommand, CliParameter, CliResult


def _greet(inputs: dict[str, str]) -> CliResult:
    text = f"Hello, {inputs['who']}!"
    return CliResult(text=text, data={"greeting": text})


GREET = CliCommand(
    name="greet",
    summary="Print a greeting.",
    handler=_greet,
    parameters=(CliParameter(name="who", description="Who to greet.", default="world"),),
)
```

Set `exit_code` to `1` to report a failed command. The default is `0`.

## Messages (bus)

| Symbol | Purpose |
| --- | --- |
| `Output` | One message. Fields: `type_name`, `payload`, `producer`, `attributes`, `created_at`, `id`. Only `type_name` is required. |

```python
from brave_core_sdk import Output

message = Output(type_name="greeter.greeting", payload={"text": "Hello, Ada!"})
```

Read [core-bus.md](./core-bus.md) before you publish messages.

## Blocking

| Symbol | Purpose |
| --- | --- |
| `BlockingEvent` | One open block. Fields: `event_id`, `kind`, `reason`. |
| `BlockingGate` | Opens and closes blocks. A block stops work that waits for it. |

`BlockingGate` methods:

| Method | Purpose |
| --- | --- |
| `block(kind, reason)` | Open a block and return the `BlockingEvent`. |
| `resolve(event_id)` | Close one block. Return `True` when it was open. |
| `resolve_kind(kind)` | Close every block of one kind. Return the count. |
| `is_blocked(kind=None)` | Return `True` when a block is open. |
| `first_open(kind=None)` | Return the oldest open block, or `None`. |

The module also defines these constants:

| Constant | Value |
| --- | --- |
| `BLOCKING_REQUESTED` | `"blocking.requested"` |
| `BLOCKING_RESOLVED` | `"blocking.resolved"` |
| `BLOCKING_CHANNEL` | `"blocking.events"` |
| `BLOCKING_GATE_SERVICE` | `"blocking.gate"` |
| `SECRETS_LOCKED_KIND` | `"secrets.locked"` |

These constants are exported from `brave_core_sdk.blocking_gate`. They are not in the top-level `__all__`.

## Completion (command line input)

Completion providers suggest values when a user types a command. They return `CompletionItem` values.

| Symbol | Purpose |
| --- | --- |
| `CompletionItem` | One suggestion. Fields: `value`, `description`. |
| `CompletionProvider` | Protocol. A method `complete(command_token, suffix_text)` returns a tuple of `CompletionItem`. |
| `CliCompletionProvider` | Suggests the names of the commands of an extension. Fields: `commands`. |
| `ValueCompletionProvider` | Suggests values from a function. Fields: `command_token`, `values` (a function that returns the values), `description`. |
| `LiteralArgumentCompletionProvider` | Suggests fixed words at one position. Fields: `command_token`, `position`, `literals`, `description`. |
| `LocalPathCompletionProvider` | Suggests local file paths. Fields: `command_token`, `scheme` (default `"local"`). |

```python
from brave_core_sdk import LiteralArgumentCompletionProvider

provider = LiteralArgumentCompletionProvider(
    command_token="greet",
    position=0,
    literals=("hello", "hi"),
    description="Greeting word",
)
```

## Session state

Session state is data that a session keeps between runs.

| Symbol | Purpose |
| --- | --- |
| `SessionStateProvider` | Protocol. Your provider has a `key` and the methods `capture()`, `working_directory()`, and `restore(state, fallback_cwd)`. |
| `SessionStateRegistry` | Holds providers. Methods: `register(provider)`, `keys()`, `capture()`, `working_directory()`, `restore(state, fallback_cwd)`. |
| `default_session_state_registry()` | Returns the shared registry. |

Use `default_session_state_registry().register(provider)` to add a provider. The `key` of each provider must be unique.

## Workflows

| Symbol | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Loads workflow files from a folder. Methods: `load_from_directory(directory)`, `get(workflow_id)`, `ids()`. |
| `ServerlessWorkflowDefinition` | One loaded workflow. Fields: `workflow_id`, `workflow`, `source_path`. Properties: `default_inputs`, `input_schema`. |
| `WorkflowInputResolver` | Builds the input values of one run. |
| `WorkflowInputPrompter` | Protocol. A method `ask(name, spec)` returns the text answer for one input. |
| `TerminalWorkflowInputPrompter` | Asks for inputs in a terminal. |
| `WorkflowInputError` | Error for a bad input. It is a subclass of `ValueError`. |

`WorkflowInputResolver.resolve(schema, supplied=None, stdin_text=None, prompter=None, saved=None)` returns a dictionary of inputs. It uses this order. An earlier source wins:

1. `supplied`: text values.
2. `saved`: values from an earlier run.
3. `stdin_text`: a JSON object.
4. The schema `default`.
5. `prompter`: asked only for required inputs that are still missing.

The resolver accepts a schema `default`. The `workflows` extension also applies it at run time. The order is: the schema `default`, then `brave.inputs`, then the caller's values. See [core-workflow.md](./core-workflow.md).

## Interaction subpackage

Import these symbols from the `brave_core_sdk.interaction` package. The package `__init__` does not re-export them. Use the import shown in [core-interaction.md](./core-interaction.md).

| Symbol | Purpose |
| --- | --- |
| `InteractionKind` | The kinds of question. Values: `text`, `confirm`, `single_choice`, `multi_choice`, `secret`, `file`, `approve_deny`. |
| `InteractionRequest` | One question. `from_payload(payload)` builds it from a dictionary. |
| `InteractionResponse` | One answer. Field: `value`, `cancelled`. Method: `to_payload()`. |
| `InteractionService` | Asks one question through the active renderer. Method: `invoke(payload)`. |
| `InteractionRenderer` | Protocol. A method `render(request)` returns an `InteractionResponse`. |
| `StdinInteractionRenderer` | A renderer that reads from the terminal. |
| `InteractionAnswerParser` | Turns the typed text into a value for one request. |

## Extension command line subpackage

| Symbol | Purpose |
| --- | --- |
| `ExtensionCommandRouter` | The parser of the `brave-core-sdk extension` command. Method: `main(argv=None) -> int`. Create it with `ExtensionCommandRouter()`. |

See [extension-cli.md](./extension-cli.md).

## Not in the public surface

These modules exist in the package but are not exported. Do not import them from your extension:

- `DefaultCliContractPolicy` builds a contract from the commands of an extension.
- `ExtensionMetadata` holds the metadata of an extension.

## Not verified on a live host

- Every method of `CliExtensionContract` and `ServerlessWorkflowCatalog` was read in code, not run in a host.
- The `brave_core_sdk.interaction` import paths were read in code. The package does not re-export the names, so the import path can change in a later release.
