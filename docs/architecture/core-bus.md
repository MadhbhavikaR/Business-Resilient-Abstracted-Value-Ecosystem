# Core message bus

Scope: this page explains the message bus. The bus moves `Output` messages between extensions through named channels. Source: `src/brave/core/bus/`, `src/brave_core_sdk/output.py`, and `src/brave_core_sdk/blocking_gate.py`.

## Summary

- A message is an `Output`. Each message has a type name and a payload.
- A channel is a named queue. A message waits in the queue until a reader takes it.
- A reader takes the oldest message that matches its type filter.
- Publish with `publish(name, output)`. Read with `subscribe(name, type_name)`.

## Diagram

```text
  Extension A                 Bus                       Extension B
  -----------                 ---                       -----------
  publish(channel, msg) --> [ channel: "results" ]
                            [ msg1 | msg2 | msg3 ] --> subscribe(channel, type)
                                                        receive() -> oldest match
                                                        peek()    -> oldest match, not removed
```

## The message type: Output

Build a message with the `Output` class from `brave_core_sdk`:

```python
from brave_core_sdk import Output

message = Output(type_name="greeter.greeting", payload={"text": "Hello, Ada!"})
```

| Field | Required | Default | Meaning |
| --- | --- | --- | --- |
| `type_name` | Yes | None | The name of the message type. It must be a non-empty string. |
| `payload` | No | `None` | The data. It must be JSON-serializable when the output is serialized. |
| `producer` | No | `""` | The name of the extension that made the message. |
| `attributes` | No | `{}` | Text values with extra facts about the message. |
| `created_at` | No | Current UTC time | The time of creation. |
| `id` | No | A new UUID hex string | A unique identifier. |

`Output` is a frozen dataclass. The serializer in `brave/core/bus/serialization.py` stores the fields `id`, `type_name`, `producer`, `attributes`, `created_at`, and `payload` as JSON.

## Channels

| Action | Method | Result |
| --- | --- | --- |
| Create a channel | `create_channel(name)` | Return the existing channel when the name exists. Otherwise create it. |
| Find a channel | `get_channel(name)` | Return the channel. Raise `ChannelNotFoundError` when the name is unknown. |
| Check a channel | `has_channel(name)` | Return `True` when the channel exists. |
| List channels | `channel_names()` | Return all channel names. |
| Send a message | `publish(name, output)` | Append the message to the end of the channel. Raise `ChannelNotFoundError` when the channel does not exist. |
| Read messages | `subscribe(name, type_name=None)` | Return a subscription for one channel and one type filter. |

`publish` does not create a channel. Create the channel first.

The engine creates the channels `results` and `blocking.events`. See [engine.md](./engine.md).

## Reading rules

- `receive()` removes and returns the oldest message that matches the filter. It returns `None` when no message matches.
- `peek()` returns the oldest matching message. It does not remove the message.
- Messages are read in the order that they were published.

## Type filters

A type filter is optional. It has two forms:

| Filter | Matches |
| --- | --- |
| `greeter.greeting` | Only the type `greeter.greeting`. |
| `greeter.*` | Every type that starts with `greeter.`. |

No filter matches every type.

## Blocking messages

The module `brave_core_sdk/blocking_gate.py` defines these constants:

| Constant | Value | Use |
| --- | --- | --- |
| `BLOCKING_CHANNEL` | `blocking.events` | The channel for block events. The engine creates it. |
| `BLOCKING_REQUESTED` | `blocking.requested` | The type of an output that opens a block. |
| `BLOCKING_RESOLVED` | `blocking.resolved` | The type of an output that closes a block. |
| `BLOCKING_GATE_SERVICE` | `blocking.gate` | The service name of the gate. |
| `SECRETS_LOCKED_KIND` | `secrets.locked` | The block kind for a locked secret store. |

The class `BlockingGate` opens and closes blocks. It takes one argument, `publish`, which is a callable that takes an `Output`. The class has these methods:

| Method | Result |
| --- | --- |
| `block(kind, reason)` | Open an event and publish a `blocking.requested` output. Return the `BlockingEvent`. |
| `resolve(event_id)` | Close one event and publish a `blocking.resolved` output. Return `False` when the event is not open. |
| `resolve_kind(kind)` | Close every open event of one kind. Return the number of closed events. |
| `is_blocked(kind=None)` | Return `True` when an event is open. |
| `first_open(kind=None)` | Return the oldest open event, or `None`. |

## Rules for extensions

1. Publish outputs to a channel that exists.
2. Read only the channels that your extension needs.
3. Use `peek` to read a message without removing it. Use `receive` only when your extension must take the message.
