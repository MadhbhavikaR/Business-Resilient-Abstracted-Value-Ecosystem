# Core interaction

Scope: how an extension asks a person a question. It covers the question types, the request and answer formats, the service, and the renderers.

This page explains how an extension asks a person a question.

## Summary

- An extension sends a question as a dictionary. This is the request payload.
- The interaction service shows the question through a renderer.
- The service returns the answer as a dictionary.
- The `brave-workflows` extension provides the capability `interaction.request`.

## Question types

The type is an `InteractionKind` value.

| Value | Question | Answer |
| --- | --- | --- |
| `text` | Free text | A string. |
| `confirm` | Yes or no | `true` or `false`. |
| `single_choice` | Pick one choice | One choice from the list. |
| `multi_choice` | Pick many choices | A list of choices. |
| `secret` | Free text that is hidden on screen | A string. |
| `file` | A file path | A string. |
| `approve_deny` | Approve or deny | `approve` or `deny`. The request needs no `choices`. |

## Request format

The request is a dictionary with these keys:

| Key | Required | Meaning |
| --- | --- | --- |
| `kind` | Yes | One of the type values above. |
| `prompt` | Yes | The question text. Must be a non-empty string. |
| `choices` | For `single_choice` and `multi_choice` | A non-empty list of text values. |
| `default` | No | The answer used when the person gives no answer. |
| `required` | No | `true` by default. When `true`, an empty answer is not accepted unless `default` is set. |

Example request for a yes or no question:

```python
request = {"kind": "confirm", "prompt": "Send the greeting?", "default": True}
```

## Answer format

The service returns a dictionary:

| Key | Meaning |
| --- | --- |
| `value` | The answer. Its type depends on the question type. `None` when the person cancelled. |
| `cancelled` | `true` when the person closed the prompt without answering. |

## Calling the service

Create an `InteractionService` with a function that returns the active renderer. Then call `invoke` with the request:

```python
from brave_core_sdk.interaction.interaction_service import InteractionService
from brave_core_sdk.interaction.stdin_interaction_renderer import StdinInteractionRenderer

service = InteractionService(resolve_renderer=lambda: StdinInteractionRenderer())
answer = service.invoke(request)
if answer["cancelled"]:
    return
print(answer["value"])
```

The package `brave_core_sdk.interaction` has no exported names in its `__init__` file. Import each name from its module path, as shown above.

`invoke` raises `ValueError` when the request is not valid. The message names the key and the fix.

## Renderers

A renderer shows the question and reads the answer. A renderer implements `render(request)`. It returns an `InteractionResponse`.

| Renderer | Use |
| --- | --- |
| `StdinInteractionRenderer` | Reads the answer from the terminal. Its constructor takes optional `read`, `write`, and `read_secret` callables. The defaults are `input`, `print`, and `getpass.getpass`. |
| Your renderer | Any screen or device that you write. Implement `render`. |

The answer parser `InteractionAnswerParser` turns typed text into a value for each question type.

- An empty answer uses the `default`. A required question with no `default` rejects the empty answer.
- A `confirm` question accepts a yes or no word and returns `true` or `false`.
- A `single_choice` or `approve_deny` question accepts a choice text or the number of the choice.
- A `multi_choice` question accepts several choices separated by commas.
