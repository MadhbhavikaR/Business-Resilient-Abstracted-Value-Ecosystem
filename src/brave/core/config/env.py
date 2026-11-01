"""Loading of the environment configuration layer."""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping

log = logging.getLogger(__name__)


class EnvironmentLayer:
    """Build the flat dotted-key mapping from environment variables."""

    def __call__(
        self,
        prefix: str = "BRAVE",
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, str]:
        source = os.environ if environ is None else environ
        needle = prefix.upper() + "_"
        flat: dict[str, str] = {}
        for name in sorted(source):
            if not name.startswith(needle):
                continue
            key = self._build_key(name[len(needle) :])
            if key:
                flat[key] = source[name]
        log.debug("env layer (prefix %s) contributed %d keys", prefix.upper(), len(flat))
        return flat

    def _build_key(self, remainder: str) -> str:
        parts: list[str] = []
        for chunk in remainder.split("__"):
            parts.extend(part for part in chunk.replace("_", ".").split(".") if part)
        return ".".join(part.lower() for part in parts)


env_layer = EnvironmentLayer()
