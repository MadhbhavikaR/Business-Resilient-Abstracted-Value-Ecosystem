"""Adds the extension src and tests directories to sys.path.

The tests directory lets helper modules under fakes/ import by package name.
"""

import sys
from pathlib import Path

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]

for _entry in (_EXTENSION_ROOT / "src", _EXTENSION_ROOT / "tests"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))
