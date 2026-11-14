"""Owner and file name rules for shared files, including the versioned file name."""

from __future__ import annotations

import re

SHARED_FILE_SUFFIX = ".bsf"

_OWNER_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
_VERSIONED_PATTERN = re.compile(r"^(?P<name>.+)\.(?P<epoch>\d+)\.bsf$")


class SharedFileName:
    """Validate owners and names, and build or parse ``<name>.<epoch>.bsf``."""

    @staticmethod
    def validate_owner(owner: str) -> str:
        """Return ``owner`` when it is a valid extension folder name."""
        if not isinstance(owner, str) or not _OWNER_PATTERN.match(owner):
            raise ValueError(
                f"invalid shared-file owner '{owner}': use lowercase letters, digits, '-' or '_'"
            )
        return owner

    @staticmethod
    def validate_name(name: str) -> str:
        """Return ``name`` when it is a plain file name with extension and no path parts."""
        if not isinstance(name, str) or not _NAME_PATTERN.match(name):
            raise ValueError(f"invalid shared-file name '{name}': use a plain file name, no path separators")
        return name

    @staticmethod
    def versioned(name: str, epoch: int) -> str:
        """Build the stored file name for ``name`` written at ``epoch`` (seconds)."""
        return f"{name}.{epoch}{SHARED_FILE_SUFFIX}"

    @staticmethod
    def parse(file_name: str) -> tuple[str, int] | None:
        """Return ``(name, epoch)`` for a versioned file name, or ``None``."""
        match = _VERSIONED_PATTERN.match(file_name)
        if match is None:
            return None
        return match.group("name"), int(match.group("epoch"))
