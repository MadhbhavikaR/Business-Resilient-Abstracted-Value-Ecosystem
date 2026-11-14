"""Shared setup for Copilot add-on tests.

The add-on ``src/`` root and the repo ``src/`` root (for ``brave_agents_sdk``
and ``brave_core_sdk``) are added to ``sys.path``.
"""

import sys
from pathlib import Path

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _EXTENSION_ROOT.parents[1]

for _entry in (_EXTENSION_ROOT / "src", _REPO_ROOT / "src"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))
