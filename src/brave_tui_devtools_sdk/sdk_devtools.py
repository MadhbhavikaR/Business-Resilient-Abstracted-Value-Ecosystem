"""SDK namespace for abstracted TUI devtools features."""

from __future__ import annotations


class TuiSdkDevtools:
    """Devtools helper methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter."""
        self._runtime = runtime

    def contract(self) -> dict[str, object]:
        """Return runtime devtools contract metadata."""
        getter = getattr(self._runtime, "devtools_contract", None)
        if not callable(getter):
            return {}
        return dict(getter())

    def log(
        self,
        source: str,
        message: str,
        level: str = "INFO",
        *,
        notify: bool = False,
        action_command: str | None = None,
    ) -> str:
        """Publish one structured devtools entry through runtime abstractions."""
        publish = getattr(self._runtime, "publish_devtools_log", None)
        if not callable(publish):
            return ""
        return str(
            publish(
                source=source,
                message=message,
                level=level,
                notify=notify,
                action_command=action_command,
            )
        )

    def snapshot(
        self,
        *,
        log_limit: int = 200,
        notification_limit: int = 200,
    ) -> dict[str, object]:
        """Return bounded runtime snapshot data for diagnostics."""
        getter = getattr(self._runtime, "devtools_snapshot", None)
        if not callable(getter):
            return {}
        return dict(
            getter(
                log_limit=log_limit,
                notification_limit=notification_limit,
            )
        )
