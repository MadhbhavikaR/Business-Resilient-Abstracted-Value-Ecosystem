"""Web server for ``brave serve`` that prints the BRAVE banner."""

from __future__ import annotations

from aiohttp import web
from textual_serve.server import Server

from brave.startup_banner import load_banner


class BraveServeServer(Server):
    """Serve a BRAVE command in a browser with the BRAVE banner."""

    async def on_startup(self, app: web.Application) -> None:
        """Print the BRAVE banner and the serving status lines.

        Args:
            app: Web application that is starting.
        """
        self.console.print("\n".join(load_banner()), highlight=False, markup=False)
        self.console.print(f"Serving {self.command!r} on {self.public_url}")
        self.console.print("\n[cyan]Press Ctrl+C to quit")
