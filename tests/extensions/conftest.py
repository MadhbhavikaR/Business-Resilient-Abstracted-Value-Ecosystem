"""Shared setup for top-level extension tests.

The http-client, auth, and tui extension ``src/`` roots are added to
``sys.path`` once so test modules can import extension modules directly,
matching runtime loader behavior. A function-scoped fake Auth token endpoint is
shared by the auth tests; each test gets its own server instance and grant log.
"""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest


def _add_plugin_dirs() -> None:
    root = Path(__file__).resolve().parents[2] / "extensions"
    for name in ("http-client", "terminal", "auth", "brave_tui"):
        entry = str(root / name / "src")
        if entry not in sys.path:
            sys.path.insert(0, entry)


_add_plugin_dirs()


@pytest.fixture()
def auth_server():
    """Fake Auth server: POST /token (client_credentials + refresh), GET echo."""

    grants: list[dict[str, str]] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # silence test noise
            pass

        def _read_form(self) -> dict[str, str]:
            length = int(self.headers.get("Content-Length", 0)) or 0
            raw = self.rfile.read(length) if length else b""
            return {k: v[0] for k, v in parse_qs(raw.decode("utf-8")).items()}

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # token endpoint
            form = self._read_form()
            if urlparse(self.path).path != "/token":
                self._send_json(404, {"error": "not found"})
                return
            grants.append(form)
            client_ok = (form.get("client_id"), form.get("client_secret")) == ("id-a", "secret-a")
            if not client_ok:
                self._send_json(401, {"error": "invalid_client"})
                return
            is_refresh = form.get("grant_type") == "refresh_token"
            if is_refresh and form.get("refresh_token") != "good-rf":
                self._send_json(400, {"error": "invalid_grant"})
                return
            payload: dict[str, object] = {
                "access_token": f"{'rf-' if is_refresh else 'cc-'}{len(grants)}",
                "expires_in": 3600,
            }
            if is_refresh:
                payload["refresh_token"] = "next-rf"
            self._send_json(200, payload)

        def do_GET(self):  # resource echo for request() delegation checks
            parsed = urlparse(self.path)
            self._send_json(
                200,
                {
                    "path": parsed.path,
                    "auth": self.headers.get("Authorization"),
                    "query": parse_qs(parsed.query),
                },
            )

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield {"url": f"http://127.0.0.1:{httpd.server_address[1]}", "grants": grants}
    httpd.shutdown()
