"""Loading of the environment configuration layer."""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping

log = logging.getLogger(__name__)


def env_layer(prefix: str = "BRAVE", environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Build the flat dotted-key mapping from environment variables.

    Variables are read from ``environ`` (or os.environ when omitted). A
    variable named ``<PREFIX>_<REST>`` maps to a lowercased key built by
    splitting ``<REST>`` on double underscores and converting single
    underscores inside each part into dots, so both ``BRAVE_DB__HOST``
    and ``BRAVE_DB_HOST`` map to ``db.host``. Variables without the
    prefix are ignored; values stay as raw strings. Keys appear in
    environment-variable name order for determinism.
    """
    source = os.environ if environ is None else environ
    needle = prefix.upper() + "_"
    flat: dict[str, str] = {}
    for name in sorted(source):
        if not name.startswith(needle):
            continue
        remainder = name[len(needle) :]
        parts: list[str] = []
        for chunk in remainder.split("__"):
            parts.extend(part for part in chunk.replace("_", ".").split(".") if part)
        key = ".".join(part.lower() for part in parts)
        if key:
            flat[key] = source[name]
    log.debug("env layer (prefix %s) contributed %d keys", prefix.upper(), len(flat))
    return flat
