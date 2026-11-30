"""Controller wiring for HTTP client screen assets."""

from pathlib import Path


class HttpViewController:
    """Controller owning the HTTP screen view contract."""

    def bsml_path(self) -> Path:
        return Path(__file__).resolve().parent / "brave_http_client_http.bsml"

    def tcss_path(self) -> Path:
        return Path(__file__).resolve().parent / "brave_http_client_http.tcss"
