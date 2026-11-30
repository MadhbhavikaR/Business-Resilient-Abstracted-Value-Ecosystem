from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


class EchoHandler(BaseHTTPRequestHandler):
    """Returns JSON describing the request; special paths for error cases."""

    def log_message(self, *args) -> None:  # silence test noise
        pass

    def _respond(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/fail":
            body = b'{"error": "not found"}'
            self.send_response(404)
        elif parsed.path == "/slow":
            import time

            time.sleep(1.0)
            body = json.dumps({"path": parsed.path}).encode("utf-8")
            self.send_response(200)
        else:
            length = int(self.headers.get("Content-Length", 0)) or 0
            raw = self.rfile.read(length) if length else b""
            body = json.dumps(
                {
                    "method": self.command,
                    "path": parsed.path,
                    "query": parse_qs(parsed.query),
                    "content_type": self.headers.get("Content-Type"),
                    "body": raw.decode("utf-8") or None,
                }
            ).encode("utf-8")
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    do_GET = _respond  # type: ignore[assignment]
    do_POST = _respond  # type: ignore[assignment]
    do_PUT = _respond  # type: ignore[assignment]
