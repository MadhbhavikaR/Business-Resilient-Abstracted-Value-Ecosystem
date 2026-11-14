# Core message bus

This page explains the message bus. The bus moves messages between extensions. It explains the message type, the channels, and the rules for publishing and reading.

## Summary

- A message is an `Output`. Each message has a type name and a payload.
- A channel is a named queue. Messages wait in the queue until a reader takes them.
- A reader takes the oldest message that matches its type filter.
- Extensions write messages with `publish`. Extensions read messages with `subscribe`.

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

| Field | Required | Meaning |
| --- | --- | --- |
| `type_name` | Yes | The name of the message type. Use your extension name as a prefix. |
| `payload` | No | The data. Use a value that the JSON format can store. |
| `producer` | No | The name of the extension that made the message. |
| `attributes` | No | Text values with extra facts about the message. |
| `created_at` | No | The time of creation. |
| `id` | No | A unique identifier. |

## Channels

| Action | Method | Result |
| --- | --- | --- |
| Create a channel | `create_channel(name)` | Make a new channel. When the channel exists, return the existing channel. |
| Find a channel | `get_channel(name)` | Return the channel. It raises `ChannelNotFoundError` when the name is unknown. |
| Check a channel | `has_channel(name)` | Return `True` when the channel exists. |
| List channels | `channel_names()` | Return all channel names. |
| Send a message | `publish(name, output)` | Add the message to the end of the channel. |
| Read messages | `subscribe(name, type_name=None)` | Return a subscription for one channel and one type filter. |

The engine creates the channel `results`. The engine collects the messages that `run` returns. The engine puts them on this channel.

## Reading rules

- `receive()` removes the oldest message that matches the filter. It returns `None` when no message matches.
- `peek()` returns the oldest matching message. It does not remove the message.
- A subscription reads from the front of the queue. The newest message is read last.

## Type filters

A type filter is optional. It has two forms:

| Filter | Matches |
| --- | --- |
| `greeter.greeting` | Only the type `greeter.greeting`. |
| `greeter.*` | Every type that starts with `greeter.`. |

No filter matches every type.

## Blocking messages

The engine uses a set of constants for blocks. A block tells the other extensions to stop work until the block ends.

| Constant | Value | Use |
| --- | --- | --- |
| `BLOCKING_CHANNEL` | `blocking.events` | The channel for block events. |
| `BLOCKING_REQUESTED` | `blocking.requested` | A block started. |
| `BLOCKING_RESOLVED` | `blocking.resolved` | A block ended. |
| `BLOCKING_GATE_SERVICE` | `blocking.gate` | The service name of the gate. |
| `SECRETS_LOCKED_KIND` | `secrets.locked` | The block kind for a locked secret store. |

Use the class `BlockingGate` to open and close a block. The class has these methods: `block(kind, reason)`, `resolve(event_id)`, `resolve_kind(kind)`, `is_blocked(kind=None)`, and `first_open(kind=None)`.

## Rules for extensions

1. Publish only messages that your extension owns. Use your extension name as the prefix of `type_name`.
2. Read only the channels that your extension needs.
3. Use `peek` to look at a message without removing it. Use `receive` only when your extension must take the message.
4. Do not depend on the order of messages from different producers.

## Not verified on a live host

- The order of messages across two publishers. This was read in code only.
- The fields of `Output` that the JSON format stores. This was read in code only.
