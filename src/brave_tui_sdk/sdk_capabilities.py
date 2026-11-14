"""SDK namespace for capability registration and invocation."""

from __future__ import annotations

from collections.abc import Callable

CapabilityHandler = Callable[[dict[str, object]], dict[str, object]]


class TuiSdkCapabilities:
    """Capability methods used by cooperating extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def register(self, extension_id: str, capability: str, handler: CapabilityHandler) -> None:
        """Expose a named capability from one extension.

        Args:
            extension_id: Owner extension name.
            capability: Capability key, for example ``"auth.token"``.
            handler: Function that receives a payload and returns a payload.

        """
        self._runtime.register_capability(extension_id, capability, handler)

    def invoke(self, capability: str, payload: dict[str, object]) -> dict[str, object]:
        """Call a previously registered capability.

        Args:
            capability: Capability key to invoke.
            payload: Request data passed to the target handler.

        Returns:
            dict[str, object]: Handler response payload.

        """
        return self._runtime.invoke_capability(capability, payload)
