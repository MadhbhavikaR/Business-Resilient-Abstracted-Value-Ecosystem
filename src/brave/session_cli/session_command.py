"""``brave session`` command: list, create, switch, rename, and delete sessions."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from typing import Any

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_record import SessionRecord
from brave.core.session.session_service import SessionService
from brave.session_cli.session_secret_unlocker import SessionSecretUnlocker
from brave.session_cli.session_table_formatter import SessionTableFormatter

_REDACTED = "***"
_EXIT_ERROR = 1
_EXIT_USAGE = 2


def _redact_slice(slice_state: dict[str, Any]) -> dict[str, Any]:
    """Hide environment values. Names stay visible so the output shows what was saved."""
    redacted = dict(slice_state)
    env = redacted.get("env")
    if isinstance(env, dict):
        redacted["env"] = {name: _REDACTED for name in env}
    return redacted


def _describe(value: Any) -> str:
    if isinstance(value, dict):
        return f"{len(value)} entr{'y' if len(value) == 1 else 'ies'}"
    if isinstance(value, list):
        return f"{len(value)} item(s)"
    return str(value)


class SessionCommand:
    """Parse ``brave session`` arguments and run the matching session action."""

    def main(self, argv: list[str]) -> int:
        """Run one ``brave session`` action.

        Args:
            argv: Arguments after ``brave session``.

        Returns:
            Process exit code: 0 on success, 1 on a session error, 2 on bad usage.

        """
        parser = self._build_parser()
        args = parser.parse_args(argv)
        if not getattr(args, "command", None):
            parser.print_help()
            return _EXIT_USAGE
        try:
            secrets = SessionSecretStore(allow_managed_key=False)
            service = SessionService.open(secrets)
            return self._dispatch(args, service, secrets)
        except SessionError as exc:
            print(f"brave session: {exc}", file=sys.stderr)
            return _EXIT_ERROR

    def _dispatch(
        self,
        args: argparse.Namespace,
        service: SessionService,
        secrets: SessionSecretStore,
    ) -> int:
        if args.command == "list":
            return self._list(args, service)
        if args.command == "new":
            return self._new(args, service)
        if args.command == "current":
            return self._current(args, service)
        if args.command == "use":
            return self._use(args, service)
        if args.command == "rename":
            return self._rename(args, service)
        if args.command == "show":
            return self._show(args, service, secrets)
        if args.command == "delete":
            return self._delete(args, service, secrets)
        raise SessionError(f"unknown session command: {args.command}")

    def _list(self, args: argparse.Namespace, service: SessionService) -> int:
        records = service.list()
        active = service.current()
        active_id = active.session_id if active else None
        if args.json:
            self._emit_json([self._record_dict(r, active_id) for r in records])
        else:
            print(SessionTableFormatter().format(records, active_id))
        return 0

    def _new(self, args: argparse.Namespace, service: SessionService) -> int:
        record = service.create(name=args.name, cwd=args.cwd)
        service.use(record.session_id)
        if args.json:
            self._emit_json(self._record_dict(record, record.session_id))
        else:
            print(f"created and activated session {record.session_id} ({record.name})")
        return 0

    def _current(self, args: argparse.Namespace, service: SessionService) -> int:
        record = service.current()
        if record is None:
            if args.json:
                self._emit_json(None)
            else:
                print("no active session. fix: run 'brave session use <name>'", file=sys.stderr)
            return _EXIT_ERROR
        if args.json:
            self._emit_json(self._record_dict(record, record.session_id))
        else:
            print(f"{record.session_id} ({record.name})")
        return 0

    def _use(self, args: argparse.Namespace, service: SessionService) -> int:
        record = service.use(args.ref)
        if args.json:
            self._emit_json(self._record_dict(record, record.session_id))
        else:
            print(f"active session is now {record.session_id} ({record.name})")
        return 0

    def _rename(self, args: argparse.Namespace, service: SessionService) -> int:
        record = service.rename(args.ref, args.new_name)
        if args.json:
            self._emit_json(self._record_dict(record, service.current_id()))
        else:
            print(f"renamed session {record.session_id} to {record.name}")
        return 0

    def _show(
        self,
        args: argparse.Namespace,
        service: SessionService,
        secrets: SessionSecretStore,
    ) -> int:
        record = service.resolve(args.ref)
        active_id = service.current_id()
        detail: dict[str, Any] = self._record_dict(record, active_id)
        if args.payload:
            SessionSecretUnlocker().unlock(secrets, "show session payload")
            payload = service.load_payload(record.session_id)
            detail["payload"] = self._payload_dict(payload)
        if args.json:
            self._emit_json(detail)
        else:
            self._print_detail(detail)
        return 0

    def _delete(
        self,
        args: argparse.Namespace,
        service: SessionService,
        secrets: SessionSecretStore,
    ) -> int:
        if not args.yes:
            raise SessionError(f"deleting '{args.ref}' needs confirmation. fix: add --yes to delete it")
        SessionSecretUnlocker().unlock(secrets, "delete session")
        record = service.delete(args.ref)
        if args.json:
            self._emit_json({"deleted": record.session_id, "name": record.name})
        else:
            print(f"deleted session {record.session_id} ({record.name})")
        return 0

    @staticmethod
    def _record_dict(record: SessionRecord | None, active_id: str | None) -> dict[str, Any]:
        if record is None:
            return {}
        data = dataclasses.asdict(record)
        data["active"] = record.session_id == active_id
        return data

    @staticmethod
    def _payload_dict(payload: SessionPayload) -> dict[str, Any]:
        return {
            "state": {key: _redact_slice(value) for key, value in payload.state.items()},
        }

    @staticmethod
    def _print_detail(detail: dict[str, Any]) -> None:
        for key, value in detail.items():
            if key == "payload":
                continue
            print(f"{key}: {value}")
        payload = detail.get("payload")
        if payload is None:
            return
        state = payload["state"]
        if not state:
            print("state: (empty)")
            return
        for key, slice_state in state.items():
            print(f"state {key}:")
            for field_name, value in slice_state.items():
                print(f"  {field_name}: {_describe(value)}")

    @staticmethod
    def _emit_json(value: Any) -> None:
        print(json.dumps(value, indent=2, sort_keys=True))

    @staticmethod
    def _build_parser() -> argparse.ArgumentParser:
        json_flag = argparse.ArgumentParser(add_help=False)
        json_flag.add_argument("--json", action="store_true", help="print machine-readable JSON")

        parser = argparse.ArgumentParser(
            prog="brave session",
            description=(
                "Manage sessions. A session keeps its transcript, command history, and shell "
                "state. Metadata is plain; payloads are encrypted in the secret store."
            ),
            epilog=(
                "Payload access needs the master key. Set BRAVE_MASTER_KEY, or run in a "
                "terminal to be prompted. Example: brave session new work --cwd ~/project"
            ),
        )
        sub = parser.add_subparsers(dest="command", metavar="COMMAND")

        sub.add_parser("list", parents=[json_flag], help="list sessions", description="List all sessions.")

        new = sub.add_parser(
            "new",
            parents=[json_flag],
            help="create a session and make it active",
            description="Create a session and make it the active session.",
        )
        new.add_argument("name", nargs="?", default=None, help="session name (optional)")
        new.add_argument("--cwd", default=None, help="working directory (default: current)")

        sub.add_parser(
            "current",
            parents=[json_flag],
            help="show the active session",
            description="Show the active session.",
        )

        use = sub.add_parser(
            "use",
            parents=[json_flag],
            help="make a session active",
            description="Make a session active. REF is an id, a name, or a unique id prefix.",
        )
        use.add_argument("ref", help="session id, name, or unique id prefix")

        rename = sub.add_parser(
            "rename",
            parents=[json_flag],
            help="rename a session",
            description="Rename a session. REF is an id, a name, or a unique id prefix.",
        )
        rename.add_argument("ref", help="session id, name, or unique id prefix")
        rename.add_argument("new_name", help="new session name")

        show = sub.add_parser(
            "show",
            parents=[json_flag],
            help="show one session",
            description=(
                "Show one session. --payload also lists the saved state of each provider. "
                "Environment values inside saved state are always redacted."
            ),
        )
        show.add_argument("ref", help="session id, name, or unique id prefix")
        show.add_argument("--payload", action="store_true", help="include the encrypted payload")

        delete = sub.add_parser(
            "delete",
            parents=[json_flag],
            help="delete a session and its payload",
            description="Delete a session and its encrypted payload. Requires --yes.",
        )
        delete.add_argument("ref", help="session id, name, or unique id prefix")
        delete.add_argument("--yes", action="store_true", help="confirm deletion")

        return parser
