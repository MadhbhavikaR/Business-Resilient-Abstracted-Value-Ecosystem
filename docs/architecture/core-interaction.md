# Core interaction

This page explains how an extension asks a person a question. It explains the question types, the request format, the answer format, and the renderer.

## Summary

- An extension sends a question as a dictionary. This is the request payload.
- The interaction service shows the question through a renderer.
- The service returns the answer as a dictionary.
- The `workflows` extension provides the capability `interaction.request`.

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
| `approve_deny` | Approve or deny | `approve` or `deny`. |

## Request format

The request is a dictionary with these keys:

| Key | Required | Meaning |
| --- | --- | --- |
| `kind` | Yes | One of the type values above. |
| `prompt` | Yes | The question text. |
| `choices` | For `single_choice` and `multi_choice` | A list of text values. |
| `default` | No | The answer used when the person gives no answer. |
| `required` | No | `true` by default. When `true`, an empty answer is not accepted. |

Example request for a yes or no question:

```python
request = {"kind": "confirm", "prompt": "Send the greeting?", "default": True}
```

## Answer format

The service returns a dictionary:

| Key | Meaning |
| --- | --- |
| `value` | The answer. Its type depends on the question type. |
| `cancelled` | `true` when the person cancelled the question. |

## Calling the service

Create an `InteractionService` with a function that returns the active renderer. Then call `invoke` with the request:

```python
from brave_core_sdk.interaction.interaction_service import InteractionService

answer = service.invoke(request)
if answer["cancelled"]:
    return
print(answer["value"])
```

The package `brave_core_sdk.interaction` does not export its names in the `__init__` file. Import each name from its module path, as shown above. The module path can change in a later release. Check the import after you update the SDK.

`invoke` raises `ValueError` when the request or the answer is not valid. The error message names the bad value.

## Renderers

A renderer shows the question and reads the answer. A renderer has one method: `render(request)`. It returns an `InteractionResponse`.

| Renderer | Use |
| --- | --- |
| `StdinInteractionRenderer` | Reads the answer from the terminal. |
| Your renderer | Any screen or device that you write. Implement `render`. |

The answer parser `InteractionAnswerParser` turns typed text into a value for each question type.

- An empty answer uses the `default`. A required question with no `default` rejects the empty answer.
- A `confirm` question accepts a yes or no word and returns `true` or `false`.
- A `single_choice` or `approve_deny` question accepts a choice text or the number of the choice.
- A `multi_choice` question accepts several choices separated by commas.

## Not verified on a live host

- The parser rules for each type. These were read in code only.
- The terminal prompt layout. This page was not checked with a live terminal.
