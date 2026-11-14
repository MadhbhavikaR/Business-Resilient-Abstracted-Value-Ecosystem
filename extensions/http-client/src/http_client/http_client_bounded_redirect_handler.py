"""HTTP redirect handler with bounded redirection count."""

from __future__ import annotations

import urllib.request


class _BoundedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Apply a caller-provided redirection upper bound."""

    max_repeats = 4

    def __init__(self, max_redirects: int) -> None:
        super().__init__()
        self.max_redirections = max(0, int(max_redirects))
