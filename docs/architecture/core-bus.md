# Core Bus

The Core-managed output bus transfers strongly typed results between components (extensions, engine) without creating direct dependencies. All bus code lives in `src/brave/core/bus/` with tests mirrored under `tests/core/bus/`.

## Components

| Module | Class | Responsibility |
| --- | --- | --- |
| `output.py` | `Output` | Immutable result envelope: dotted `type_name`, `payload`, `producer`, `attributes`, `created_at`, generated `id` |
| `channel.py` | `Channel` | Named FIFO of outputs with typed `receive`/`peek` |
| `subscription.py` | `Subscription` | Typed pull handle bound to a channel |
| `bus.py` | `Bus` | Channel registry: create/get/publish/subscribe |
| `serialization.py` | `OutputSerializer` | JSON envelope round-trip for cross-process transfer |

Core errors live in `src/brave/core/exceptions/`: `BraveError` (base), `BusError`, `ChannelNotFoundError`, `SerializationError`.

## Contracts

- **Explicit channels**: `Bus.create_channel(name)` is idempotent; `publish` and `subscribe` on an unknown name raise `ChannelNotFoundError` — channels are never created implicitly.
- **Pull semantics**: consumers pull via `Subscription.receive()` (pop) or `peek()` (inspect); non-matching outputs stay queued for other subscribers.
- **Type patterns**: a subscription filter is `None` (all), an exact type name, or a family prefix ending in `.*` (e.g. `lineage.*`).
- **Strong typing**: every output carries a stable dotted `type_name`; producers and consumers agree on it, the bus only transports.
- **Serialization**: JSON object with keys `id`, `type_name`, `producer`, `attributes`, `created_at` (ISO-8601), `payload`. Payloads must be natively JSON-serializable; malformed documents raise `SerializationError`.

## Usage

```python
from brave.bootstrap import BootstrapCompositionRoot
from brave.core.bus import Output

bus = BootstrapCompositionRoot.create_bus()
bus.create_channel("results")
sub = bus.subscribe("results", "lineage.*")
bus.publish(
    "results",
    Output(type_name="lineage.graph", payload={"nodes": 2}, producer="catalog-ext"),
)
output = sub.receive()
```
