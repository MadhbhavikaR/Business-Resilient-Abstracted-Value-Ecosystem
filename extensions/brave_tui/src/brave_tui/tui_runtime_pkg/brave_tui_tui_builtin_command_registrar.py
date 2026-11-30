"""Builtin slash-command registration for the TUI runtime."""

from __future__ import annotations

from typing import Any, Callable


class TuiBuiltinCommandRegistrar:
    """Registers the built-in TUI commands while delegating handlers to runtime."""

    def __init__(
        self,
        command_registry: Any,
        help_loader: Callable[[str], str],
    ) -> None:
        self._commands = command_registry
        self._help_loader = help_loader

    def register_all(self, runtime: Any) -> None:
        for command, description, handler, man_page in self._runtime_command_specs(runtime):
            self._register(
                command=command,
                description=description,
                handler=handler,
                man_page=man_page,
            )

    @staticmethod
    def _runtime_handler(
        runtime: Any,
        method_name: str,
    ) -> Callable[[object, list[str]], str]:
        def _handler(app: object, args: list[str]) -> str:
            method = getattr(runtime, method_name)
            return method(app, args)

        return _handler

    @staticmethod
    def _runtime_handler_without_args(
        runtime: Any,
        method_name: str,
    ) -> Callable[[object, list[str]], str]:
        def _handler(app: object, args: list[str]) -> str:
            if args:
                return f"This command takes no arguments. Remove: {' '.join(args)}"
            method = getattr(runtime, method_name)
            return method(app)

        return _handler

    @staticmethod
    def _constant_handler(response: str) -> Callable[[object, list[str]], str]:
        def _handler(_app: object, _args: list[str]) -> str:
            return response

        return _handler

    @staticmethod
    def _callable_handler(
        handler: Callable[[object, list[str]], str],
    ) -> Callable[[object, list[str]], str]:
        return handler

    @classmethod
    def _runtime_command_specs(
        cls,
        runtime: Any,
    ) -> tuple[tuple[str, str, Callable[[object, list[str]], str], str], ...]:
        return (
            (
                "/status",
                "Show runtime status",
                lambda _app, _args: runtime._status(),
                "status.md",
            ),
            (
                "/tui:status",
                "Show runtime status",
                lambda _app, _args: runtime._status(),
                "status.md",
            ),
            (
                "/status:threads",
                "Show worker and OS thread status table",
                lambda _app, _args: runtime._show_status_threads(),
                "status-threads.md",
            ),
            (
                "/logs",
                "Open workflow logs view",
                cls._runtime_handler_without_args(runtime, "_logs"),
                "logs.md",
            ),
            (
                "/tui:logs",
                "Open workflow logs view",
                cls._runtime_handler_without_args(runtime, "_logs"),
                "logs.md",
            ),
            (
                "/help",
                "Show command help",
                cls._runtime_handler_without_args(runtime, "_help"),
                "help.md",
            ),
            (
                "/tui:help",
                "Show command help",
                cls._runtime_handler_without_args(runtime, "_help"),
                "help.md",
            ),
            (
                "/quit",
                "Exit the TUI",
                cls._runtime_handler_without_args(runtime, "_quit"),
                "quit.md",
            ),
            (
                "/tui:quit",
                "Exit the TUI",
                cls._runtime_handler_without_args(runtime, "_quit"),
                "quit.md",
            ),
            (
                "/login",
                "Login with configured auth provider, '/login <provider key>'",
                cls._runtime_handler(runtime, "_login"),
                "login.md",
            ),
            (
                "/session:cancel",
                "Cancel the workflow of the active session, or clear its saved workflow",
                cls._runtime_handler_without_args(runtime, "_session_cancel"),
                "session-cancel.md",
            ),
            (
                "/session:retry",
                "Re-run the saved workflow command of the active session",
                cls._runtime_handler_without_args(runtime, "_session_retry"),
                "session-retry.md",
            ),
            (
                "/session:list",
                "Open the session list (table with search and rename)",
                cls._callable_handler(runtime.session_commands.list_sessions),
                "session-list.md",
            ),
            (
                "/session:current",
                "Show the active session",
                cls._callable_handler(runtime.session_commands.current),
                "session-current.md",
            ),
            (
                "/session:new",
                "Start a new session, '/session:new [name]'",
                cls._callable_handler(runtime.session_commands.new),
                "session-new.md",
            ),
            (
                "/session:switch",
                "Switch to another session, '/session:switch <id or name>'",
                cls._callable_handler(runtime.session_commands.switch),
                "session-switch.md",
            ),
            (
                "/session:rename",
                "Rename a session, '/session:rename <id or name> <new name>'",
                cls._callable_handler(runtime.session_commands.rename),
                "session-rename.md",
            ),
            (
                "/session:delete",
                "Delete a session, '/session:delete <id or name> confirm'",
                cls._callable_handler(runtime.session_commands.delete),
                "session-delete.md",
            ),
            (
                "/notifications",
                "Open notification center",
                cls._runtime_handler_without_args(runtime, "_notifications"),
                "notifications.md",
            ),
            (
                "/tui:notifications",
                "Open notification center",
                cls._runtime_handler_without_args(runtime, "_notifications"),
                "notifications.md",
            ),
            (
                "/reload",
                "Reload recorded extension sources, '/reload confirm'",
                cls._runtime_handler(runtime, "_reload"),
                "reload.md",
            ),
            (
                "/extensions:list",
                "List installed extensions",
                cls._runtime_handler_without_args(runtime, "_extensions_list"),
                "extensions-list.md",
            ),
            (
                "/extension:settings",
                (
                    "Open extension settings editor for one installed extension, "
                    "'/extension:settings <extension name>'"
                ),
                cls._runtime_handler(runtime, "_extensions_settings"),
                "extensions-settings.md",
            ),
            (
                "/extension:disable",
                "Disable extension by name, '/extension:disable <extension name>'",
                lambda _app, args: runtime._extensions_disable(args),
                "extensions-disable.md",
            ),
            (
                "/extension:enable",
                "Enable extension by name, '/extension:enable <extension name>'",
                lambda _app, args: runtime._extensions_enable(args),
                "extensions-enable.md",
            ),
            (
                "/extension:remove",
                ("Remove extension source, /extension:remove <extension name> <purge | keep-settings>"),
                lambda _app, args: runtime._extensions_remove(args),
                "extensions-remove.md",
            ),
            (
                "/extension:set",
                ("Persist one extension setting override, '/extension:set <extension name> <key> <value>'"),
                lambda _app, args: runtime._extensions_set(args),
                "extensions-set.md",
            ),
            (
                "/extension:reset",
                ("Reset one extension setting override, '/extension:reset <extension name> <key>'"),
                lambda _app, args: runtime._extensions_reset(args),
                "extensions-reset.md",
            ),
            (
                "/extension:install",
                "Record extension source for installation, <local:path|git:url|pypi:package>",
                lambda _app, args: runtime._extensions_install(args),
                "extensions-install.md",
            ),
            (
                "/updates:install",
                (
                    "Install CLI or extension update from notification action, "
                    "'/updates:install <cli|extension> ...'"
                ),
                lambda _app, args: runtime._updates_install(args),
                "updates-install.md",
            ),
        )

    def _register(
        self,
        command: str,
        description: str,
        handler: Callable[[object, list[str]], str],
        man_page: str | None = None,
    ) -> None:
        self._commands.register(
            command=command,
            description=description,
            handler=handler,
            allow_when_locked=True,
            man_page=self._help_loader(man_page) if man_page else None,
        )
